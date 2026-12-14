"""Guided AI tutor: a local teaching assistant that guides students instead of handing over answers.

Run with:  uv run streamlit run app.py
Pipeline:  question -> RAG on the project's documents -> hint tier -> local model -> output check -> log
"""

import requests
import streamlit as st

from tutor import config, knowledge, logbook, prompts
from tutor.pipeline import ModelSettings
from ui import chat as chat_ui
from ui import dialogs, state

st.set_page_config(page_title="Guided AI tutor", page_icon=":material/school:", layout="centered")
state.init()

ss = st.session_state
store = state.store()
projects = {p["id"]: p for p in store.list_projects()}
project = projects[ss.project_id]
chat = ss.chat
stages = state.stages_of(project)
if chat["stage"] not in stages:  # the project's stages were edited
    chat["stage"] = stages[0]

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    project_key = f"project_select_{ss.project_id}"  # one key per project, so the widget follows ss.project_id
    st.selectbox(
        "Project",
        list(projects),
        index=list(projects).index(ss.project_id),
        format_func=lambda pid: projects[pid]["name"],
        key=project_key,
        on_change=state.switch_project,
        args=(project_key,),
    )
    with st.container(horizontal=True):
        if st.button("New project", icon=":material/create_new_folder:", width="stretch"):
            dialogs.new_project()
        if st.button(
            "Settings",
            icon=":material/tune:",
            width="stretch",
            help="Instructions, stages, documents, example dialogues",
        ):
            dialogs.project_settings(project)

    st.button("New chat", icon=":material/edit_square:", type="primary", width="stretch", on_click=state.start_new_chat)
    chats = store.list_chats(ss.project_id)
    st.caption("Chats" if chats else "No chats yet")
    with st.container(gap=None):
        for c in chats:
            label = c["title"] or "Untitled"
            st.button(
                f"**{label}**" if c["id"] == chat["id"] else label,
                type="tertiary",
                wrap=False,
                key=f"chat_{c['id']}",
                help=f"{c['stage']} · {c['updated'][:16].replace('T', ' ')}",
                on_click=state.open_chat,
                args=(c["id"],),
            )

    st.divider()
    with st.expander("Model", icon=":material/memory:"):
        try:
            models = state.available_models()
        except requests.exceptions.RequestException:
            models = []
            st.error("Ollama is not reachable.", icon=":material/cloud_off:")
        default = models.index(config.DEFAULT_MODEL) if config.DEFAULT_MODEL in models else 0
        model = st.selectbox("Ollama model", models or [config.DEFAULT_MODEL], index=default)
        rag_on = st.toggle("Search project documents (RAG)", value=True)
        top_k = st.slider("Passages per question (top-k)", 1, 8, 4)
        temperature = st.slider("Temperature", 0.0, 1.0, 0.2, 0.1)

    with st.expander("Conversation log", icon=":material/receipt_long:"):
        path = state.log_path(chat)
        if path.exists():
            ok, msg = logbook.verify(path)
            (st.success if ok else st.error)(msg)
            st.caption(f"`{path.relative_to(config.log_dir().parent)}` · append-only")
            st.download_button(
                "Download log",
                path.read_bytes(),
                file_name=path.name,
                mime="application/jsonl",
                icon=":material/download:",
                width="stretch",
            )
        else:
            st.caption("The log starts with the first message of this chat.")

try:
    think = False if models and state.model_thinks(model) else None
except requests.exceptions.RequestException:
    think = None
settings = ModelSettings(model=model, temperature=temperature, top_k=top_k, think=think)
index = state.project_index(project["id"]) if rag_on else None
doc_count = len(knowledge.list_files(store.knowledge_dir(project["id"])))

# ---------------------------------------------------------------- header
with st.container(horizontal=True, vertical_alignment="center"):
    st.caption(f":material/folder: {project['name']} · {doc_count} document(s)")
    if chat["messages"]:
        action = st.menu_button(
            "Options",
            ["Rename", "Delete"],
            icon=":material/more_horiz:",
            type="tertiary",
            key=f"chat_menu_{chat['id']}",
            help="Chat actions",
        )
        if action == "Rename":
            dialogs.rename_chat()
        elif action == "Delete":
            dialogs.delete_chat()
st.subheader(chat["title"] or "New chat")
dialogs.show_upload_errors()  # documents rejected while creating a project

stage_key = f"stage_{chat['id']}"
st.segmented_control(
    "Stage",
    stages,
    default=chat["stage"],
    key=stage_key,
    required=True,
    on_change=state.set_stage,
    args=(stage_key,),
    help="Saved with every turn of this chat.",
)

with st.container(horizontal=True, vertical_alignment="center"):
    with st.container():
        st.markdown(f"**Hint tier {chat['tier']}/3: {prompts.TIER_NAMES[chat['tier']]}**")
        st.progress(chat["tier"] / 3)
    more = st.button(
        "More hints",
        icon=":material/lightbulb:",
        disabled=chat["tier"] >= 3 or not chat["problem"],
        help="Still stuck? Move up one hint tier on the same problem.",
    )
    new = st.button(
        "New question",
        icon=":material/restart_alt:",
        disabled=not chat["problem"],
        help="Start a different problem in this chat: the hint tier goes back to 1.",
    )

# ---------------------------------------------------------------- conversation
if not chat["messages"]:
    with st.container(border=True):
        st.markdown("**How this tutor works**")
        st.markdown(
            "1. Pick the stage you are working on.\n"
            "2. Write your own idea first, then ask your question.\n"
            "3. Still stuck? **More hints** goes from a direction, to a specific hint, to a short example."
        )
        if not doc_count:
            st.caption(
                "This project has no documents yet: add course notes or rules in **Settings** to ground the answers."
            )

chat_ui.render(chat)

st.text_area(
    "Your idea first: what do you think, and what have you already tried?",
    key="idea",
    height=80,
    placeholder="e.g. I think the classes are imbalanced, I already tried training longer…",
)
question = st.chat_input("Ask your question…", submit_mode="disable")

if new:
    chat_ui.reset_problem(chat, project)
    st.rerun()
elif more:
    chat["tier"] += 1
    chat_ui.handle_turn(prompts.MORE_HINT_MESSAGE, "more_hints", chat, project, settings, index)
elif question:
    if not ss.get("idea", "").strip():
        st.toast("Tip: state your own idea before asking; the tutor will ask for it anyway.")
    chat_ui.handle_turn(question, "follow_up" if chat["problem"] else "question", chat, project, settings, index)
