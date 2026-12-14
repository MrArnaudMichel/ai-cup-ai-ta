"""Guided AI CUP 2026 tutor: Ollama (Qwen) + TF-IDF RAG + tiered hints + output check + tamper-evident log.

Conversations are grouped in projects (like Claude projects): each project has its own instructions
and chat list; every chat keeps its own AI CUP stage, hint tier and history, saved under data/.
"""
import uuid
from pathlib import Path

import requests
import streamlit as st

from tutor import llm, logbook, prompts
from tutor.pipeline import run_turn
from tutor.rag import KnowledgeIndex
from tutor.store import Store, chat_title

ROOT = Path(__file__).parent
KNOWLEDGE_DIR = ROOT / "knowledge"
LOG_DIR = ROOT / "logs"
PREFERRED_MODEL = "qwen3.5:9b"
TIER_NAMES = {1: "Direction", 2: "Specific hint", 3: "Short example"}


# ---------------------------------------------------------------- cached resources
@st.cache_resource
def get_store() -> Store:
    return Store(ROOT / "data")


@st.cache_resource(show_spinner="Indexing AI CUP documents…")
def load_index(signature: tuple) -> KnowledgeIndex:
    return KnowledgeIndex.from_folder(KNOWLEDGE_DIR)


def knowledge_signature() -> tuple:
    # Rebuild the index whenever a knowledge file is added, removed or edited.
    return tuple((p.name, p.stat().st_mtime_ns) for p in sorted(KNOWLEDGE_DIR.glob("*.*")))


@st.cache_data(ttl=60, show_spinner=False)
def available_models() -> list[str]:
    return llm.list_models()


@st.cache_data(show_spinner=False)
def model_thinks(model: str) -> bool:
    return llm.supports_thinking(model)


store = get_store()
ss = st.session_state


def log_path(chat: dict) -> Path:
    return LOG_DIR / chat["project_id"] / f"chat_{chat['id']}.jsonl"


def chat_log(chat: dict) -> logbook.Logbook:
    return logbook.Logbook(LOG_DIR / chat["project_id"], chat["id"])


# ---------------------------------------------------------------- navigation callbacks
def open_latest_chat(project_id: str, stage: str = prompts.AICUP_STAGES[0]):
    chats = store.list_chats(project_id)
    ss.chat = chats[0] if chats else store.new_chat(project_id, stage)


def open_chat(chat_id: str):
    ss.chat = store.load_chat(ss.project_id, chat_id)


def start_new_chat():
    if ss.chat["messages"]:  # an empty chat simply stays open
        ss.chat = store.new_chat(ss.project_id, ss.chat["stage"])


def switch_project(widget_key: str):
    ss.project_id = ss[widget_key]
    open_latest_chat(ss.project_id)


def set_stage(widget_key: str):
    if ss.get(widget_key):
        ss.chat["stage"] = ss[widget_key]
        if ss.chat["messages"]:
            store.save_chat(ss.chat)


def init_state():
    if "project_id" not in ss:
        ss.project_id = store.list_projects()[0]["id"]
        open_latest_chat(ss.project_id)
    if ss.pop("clear_idea", False):
        ss.idea = ""


# ---------------------------------------------------------------- dialogs
@st.dialog("New project")
def new_project_dialog():
    name = st.text_input("Project name", placeholder="e.g. Team crack detector")
    instructions = st.text_area(
        "Project instructions (optional)", height=140,
        placeholder="Context the tutor should know in every chat of this project, e.g. "
                    "our team uses YOLO11-seg on one RTX 3060, we work in PyTorch, focus on EO cracks.")
    if st.button("Create project", type="primary", disabled=not name.strip()):
        project = store.create_project(name, instructions)
        ss.project_id = project["id"]
        ss.chat = store.new_chat(project["id"], prompts.AICUP_STAGES[0])
        st.rerun()


@st.dialog("Project settings")
def project_settings_dialog(project: dict):
    name = st.text_input("Project name", value=project["name"])
    instructions = st.text_area("Project instructions", value=project["instructions"], height=160,
                                help="Added to the tutor's prompt in every chat of this project.")
    if st.button("Save", type="primary", disabled=not name.strip()):
        store.update_project(project["id"], name=name.strip(), instructions=instructions.strip())
        st.rerun()
    st.divider()
    confirm = st.checkbox("I want to delete this project and its chats",
                          help="Conversation logs in logs/ are kept: they are the graded record.")
    if st.button("Delete project", icon=":material/delete:", disabled=not confirm):
        store.delete_project(project["id"])
        ss.project_id = store.list_projects()[0]["id"]
        open_latest_chat(ss.project_id)
        st.rerun()


@st.dialog("Rename chat")
def rename_chat_dialog():
    title = st.text_input("Chat title", value=ss.chat["title"])
    if st.button("Save", type="primary", disabled=not title.strip()):
        ss.chat["title"] = title.strip()
        store.save_chat(ss.chat)
        st.rerun()


@st.dialog("Delete chat")
def delete_chat_dialog():
    st.markdown(f"Delete **{ss.chat['title']}** from this project?")
    st.caption("Its log file stays in logs/ (append-only record).")
    if st.button("Delete", type="primary", icon=":material/delete:"):
        store.delete_chat(ss.project_id, ss.chat["id"])
        open_latest_chat(ss.project_id, ss.chat["stage"])
        st.rerun()


# ---------------------------------------------------------------- chat rendering
def render_meta(meta: dict):
    redo = len(meta["attempts"]) - 1
    check = "redacted" if meta["redacted"] else ("passed" if redo == 0 else f"passed after {redo} redo")
    st.caption(f"Tier {meta['tier']} · {TIER_NAMES[meta['tier']]} · {meta['model']} · "
               f"{meta['latency_s']:.1f} s · output check: {check}")
    if meta["sources"]:
        with st.expander(f"Retrieved AI CUP passages ({len(meta['sources'])})"):
            for s in meta["sources"]:
                st.markdown(f"**[{s['id']}]** {s['title']} · score {s['score']:.3f}")
                st.text(s["text"][:600])


def render_chat(chat: dict):
    for msg in chat["messages"]:
        if msg["role"] == "divider":
            st.divider()
            st.caption(msg["content"])
            continue
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("meta"):
                render_meta(msg["meta"])


def reset_problem(chat: dict, project: dict):
    chat_log(chat).append("new_question", project=project["name"], chat=chat["title"], stage=chat["stage"],
                          previous_problem=chat["problem"], last_tier=chat["tier"])
    chat.update(tier=1, history=[], problem="", problem_sources=[])
    chat["messages"].append({"id": uuid.uuid4().hex, "role": "divider",
                             "content": "New question: hint tier reset to 1"})
    store.save_chat(chat)


def handle_turn(text: str, kind: str, chat: dict, project: dict, cfg: dict):
    if not chat["problem"]:
        chat["problem"] = text
    idea = ss.get("idea", "") if kind != "more_hints" else ""
    shown = text if not idea.strip() else f"{text}\n\n*My idea:* {idea}"
    chat["messages"].append({"id": uuid.uuid4().hex, "role": "user", "content": shown})
    with st.chat_message("user"):
        st.markdown(shown)

    with st.chat_message("assistant"):
        status = st.empty()
        counter = {"n": 0}

        def on_token(_):
            counter["n"] += 1
            if counter["n"] % 15 == 0:
                status.caption(f"Writing a tier-{chat['tier']} hint… {counter['n']} tokens (checked before display)")

        status.caption("Searching AI CUP documents and thinking…")
        try:
            res = run_turn(model=cfg["model"], question=text, idea=idea, tier=chat["tier"], stage=chat["stage"],
                           history=chat["history"], index=cfg["index"], top_k=cfg["top_k"],
                           temperature=cfg["temperature"], think=cfg["think"],
                           rag_query=f"{chat['problem']}\n{text}" if chat["problem"] != text else text,
                           known_ids=chat["problem_sources"], project_context=project["instructions"],
                           on_token=on_token)
        except (requests.exceptions.RequestException, RuntimeError) as exc:
            if isinstance(exc, requests.exceptions.ConnectionError):
                status.error("Cannot reach Ollama at localhost:11434. Start it with `ollama serve`.")
            else:
                status.error(f"Ollama error: {exc}")
            # Undo the turn so a failed call neither costs a hint tier nor anchors a problem.
            chat["messages"].pop()
            if kind == "more_hints":
                chat["tier"] -= 1
            if not chat["history"]:
                chat["problem"] = ""
            return
        status.empty()

    sources = [{"id": c.id, "title": c.section, "score": round(s, 4), "text": c.text} for c, s in res.hits]
    meta = {"tier": res.tier, "model": cfg["model"], "latency_s": res.latency_s,
            "attempts": res.attempts, "redacted": res.redacted, "sources": sources}
    chat["messages"].append({"id": uuid.uuid4().hex, "role": "assistant", "content": res.reply, "meta": meta})
    chat["problem_sources"] += [s["id"] for s in sources if s["id"] not in chat["problem_sources"]]
    user_for_model = text if not idea.strip() else f"{text}\n(My idea: {idea})"
    chat["history"] += [{"role": "user", "content": user_for_model}, {"role": "assistant", "content": res.reply}]
    if not chat["title"]:
        chat["title"] = chat_title(text)
    store.save_chat(chat)
    chat_log(chat).append(
        "turn", project=project["name"], chat=chat["title"], stage=chat["stage"], kind=kind, tier=res.tier,
        problem=chat["problem"], student_idea=idea, question=text, reply=res.reply, model=cfg["model"],
        temperature=cfg["temperature"], top_k=cfg["top_k"], rag=cfg["index"] is not None,
        sources=[{"id": s["id"], "score": s["score"]} for s in sources],
        output_check={"attempts": res.attempts, "redacted": res.redacted},
        latency_s=round(res.latency_s, 2),
    )
    ss.clear_idea = True
    st.rerun()


# ---------------------------------------------------------------- page
st.set_page_config(page_title="AI CUP guided tutor", page_icon=":material/solar_power:", layout="centered")
init_state()

projects = {p["id"]: p for p in store.list_projects()}
if ss.project_id not in projects:  # project deleted from disk meanwhile
    ss.project_id = next(iter(projects))
    open_latest_chat(ss.project_id)
project = projects[ss.project_id]
chat = ss.chat

with st.sidebar:
    project_key = f"project_select_{ss.project_id}"  # new key per project, so the widget follows ss.project_id
    st.selectbox("Project", list(projects), index=list(projects).index(ss.project_id),
                 format_func=lambda pid: projects[pid]["name"], key=project_key,
                 on_change=switch_project, args=(project_key,))
    with st.container(horizontal=True):
        if st.button("New project", icon=":material/create_new_folder:", width="stretch"):
            new_project_dialog()
        if st.button("Settings", icon=":material/tune:", width="stretch", help="Rename, edit instructions, delete"):
            project_settings_dialog(project)

    st.button("New chat", icon=":material/edit_square:", type="primary", width="stretch", on_click=start_new_chat)
    st.caption("Chats in this project")
    chats = store.list_chats(ss.project_id)
    if not chats:
        st.caption("No chats yet.")
    with st.container(gap=None):
        for c in chats:
            label = c["title"] or "Untitled"
            st.button(f"**{label}**" if c["id"] == chat["id"] else label, type="tertiary", wrap=False,
                      key=f"chat_{c['id']}", help=f"{c['stage']} · updated {c['updated'][:16].replace('T', ' ')}",
                      on_click=open_chat, args=(c["id"],))

    st.divider()
    with st.expander("Model settings", icon=":material/settings:"):
        try:
            models = available_models()
        except requests.exceptions.RequestException:
            models = []
            st.error("Ollama is not reachable at localhost:11434.")
        model = st.selectbox("Ollama model", models or [PREFERRED_MODEL],
                             index=(models.index(PREFERRED_MODEL) if PREFERRED_MODEL in models else 0))
        rag_on = st.toggle("RAG on AI CUP documents", value=True)
        top_k = st.slider("Retriever top-k", 1, 8, 4)
        temperature = st.slider("Temperature", 0.0, 1.0, 0.2, 0.1)

    with st.expander("Conversation log", icon=":material/receipt_long:"):
        path = log_path(chat)
        if path.exists():
            ok, msg = logbook.verify(path)
            (st.success if ok else st.error)(msg)
            st.caption(f"`{path.relative_to(ROOT)}` · append-only")
            st.download_button("Download log (.jsonl)", path.read_bytes(), file_name=path.name,
                               mime="application/jsonl", icon=":material/download:", width="stretch")
        else:
            st.caption("The log starts with the first message of this chat.")

try:
    index = load_index(knowledge_signature()) if rag_on else None
except FileNotFoundError as exc:
    st.error(str(exc))
    index = None
try:
    think = False if (models and model_thinks(model)) else None
except requests.exceptions.RequestException:
    think = None
cfg = {"model": model, "index": index, "top_k": top_k, "temperature": temperature, "think": think}

# Header: project, chat title and chat actions
with st.container(horizontal=True, vertical_alignment="center"):
    st.caption(f":material/folder: {project['name']}")
    if chat["messages"]:
        action = st.menu_button("", ["Rename", "Delete"], icon=":material/more_horiz:", type="tertiary",
                                key=f"chat_menu_{chat['id']}", help="Chat actions")
        if action == "Rename":
            rename_chat_dialog()
        elif action == "Delete":
            delete_chat_dialog()
st.subheader(chat["title"] or "New chat")

st.segmented_control("AI CUP stage", prompts.AICUP_STAGES, default=chat["stage"], key=f"stage_{chat['id']}", required=True,
                     on_change=set_stage, args=(f"stage_{chat['id']}",),
                     help="Logged with every turn of this chat.")

with st.container(horizontal=True, vertical_alignment="center"):
    with st.container():
        st.markdown(f"**Hint tier {chat['tier']}/3: {TIER_NAMES[chat['tier']]}**")
        st.progress(chat["tier"] / 3)
    more = st.button("More hints", icon=":material/lightbulb:", disabled=chat["tier"] >= 3 or not chat["problem"],
                     help="Still stuck? Move up one hint tier on the same problem.")
    new = st.button("New question", icon=":material/restart_alt:", disabled=not chat["problem"],
                    help="Start a different problem in this chat: the hint tier goes back to 1.")

if not chat["messages"]:
    with st.container(border=True):
        st.markdown("**How this tutor works**")
        st.markdown("1. Pick the AI CUP stage you are working on.\n"
                    "2. Write your own idea first, then ask your question.\n"
                    "3. Still stuck? Press **More hints**: direction, then a specific hint, then a short example.")
        if project["instructions"]:
            st.caption(f"Project instructions: {project['instructions']}")

render_chat(chat)

st.text_area("Your idea first: what do you think, and what have you already tried?", key="idea", height=80,
             placeholder="e.g. I think the crack class is too rare, I already tried training longer…")
question = st.chat_input("Ask about the AI CUP task, data, model, submission…", submit_mode="disable")

if new:
    reset_problem(chat, project)
    st.rerun()
elif more:
    chat["tier"] += 1
    handle_turn(prompts.MORE_HINT_MESSAGE, "more_hints", chat, project, cfg)
elif question:
    if not ss.get("idea", "").strip():
        st.toast("Tip: state your own idea before asking; the tutor will ask for it anyway.")
    handle_turn(question, "follow_up" if chat["problem"] else "question", chat, project, cfg)
