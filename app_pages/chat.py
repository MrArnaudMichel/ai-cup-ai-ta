"""Chat page: one conversation with the tutor, inside a project."""

import streamlit as st

from tutor import knowledge, logbook, prompts
from ui import chat as chat_ui
from ui import dialogs, state

ss = st.session_state
store = state.store()
projects = {p["id"]: p for p in store.list_projects()}
chat = ss.chat
project = projects[chat["project_id"]]
stages = state.stages_of(project)
if chat["stage"] not in stages:  # the project's stages were edited
    chat["stage"] = stages[0]


def change_project(widget_key: str):
    state.new_chat(ss[widget_key])


# ---------------------------------------------------------------- header: Project / Chat title, log, options
with st.container(horizontal=True, vertical_alignment="center"):
    if st.button(project["name"], icon=":material/folder:", type="tertiary", help="Open the project"):
        state.go_to_project(project["id"])
    if chat["messages"]:
        st.markdown(f"/ **{chat['title']}**")
        st.space("stretch")
        with st.popover("Log", icon=":material/receipt_long:", help="This chat's append-only log"):
            path = state.log_path(chat)
            ok, msg = logbook.verify(path)
            (st.success if ok else st.error)(msg)
            st.caption(f"`logs/{path.parent.name}/{path.name}`")
            st.download_button(
                "Download log",
                path.read_bytes(),
                file_name=path.name,
                mime="application/jsonl",
                icon=":material/download:",
                width="stretch",
            )
        action = st.menu_button(
            "Options",
            ["Rename", "Delete"],
            icon=":material/more_horiz:",
            type="tertiary",
            key=f"chat_menu_{chat['id']}",
        )
        if action == "Rename":
            dialogs.rename_chat()
        elif action == "Delete":
            dialogs.delete_chat()

dialogs.show_upload_errors()

# ---------------------------------------------------------------- empty chat: choose project and stage
if not chat["messages"]:
    st.space("medium")
    st.markdown("## What are you working on?")
    project_key = f"new_chat_project_{chat['id']}"
    st.selectbox(
        "Project",
        list(projects),
        index=list(projects).index(project["id"]),
        format_func=lambda pid: projects[pid]["name"],
        key=project_key,
        on_change=change_project,
        args=(project_key,),
    )
    doc_count = len(knowledge.list_files(store.knowledge_dir(project["id"])))
    st.caption(
        f"{doc_count} document(s) in this project. Pick your stage, write your own idea, then ask: the tutor "
        "guides you one hint at a time (direction, then a specific hint, then a short example)."
    )

stage_key = f"stage_{chat['id']}"


def save_stage():
    chat["stage"] = ss[stage_key]
    if chat["messages"]:
        store.save_chat(chat)


st.segmented_control(
    "Stage",
    stages,
    default=chat["stage"],
    key=stage_key,
    required=True,
    on_change=save_stage,
    help="The stage you are working on. Saved in every log record and used to keep hints relevant.",
)
if goal := state.stage_goal(project, chat["stage"]):
    st.caption(f":material/flag: {goal}")

# ---------------------------------------------------------------- conversation
chat_ui.render(chat)

# ---------------------------------------------------------------- bottom bar: hint tier, idea, input
# The student states their own idea before every request, "More hints" included (graded, and logged).
idea = (ss.get("idea") or "").strip()
with st.bottom:
    with st.container(horizontal=True, vertical_alignment="center"):
        st.caption(f"Hint tier {chat['tier']}/3 · {prompts.TIER_NAMES[chat['tier']]}")
        st.space("stretch")
        more = st.button(
            "More hints",
            icon=":material/lightbulb:",
            type="tertiary",
            disabled=chat["tier"] >= 3 or not chat["problem"] or not idea,
            help="Still stuck? Say what you tried with the last hint, then move up one tier on the same problem.",
        )
        new = st.button(
            "New question",
            icon=":material/restart_alt:",
            type="tertiary",
            disabled=not chat["problem"],
            help="Start a different problem in this chat: the hint tier goes back to 1.",
        )
    st.text_input(
        "Your idea first",
        key="idea",
        label_visibility="collapsed",
        live=True,
        placeholder="What did you try with the last hint, and what do you think now?"
        if chat["problem"]
        else "Your idea first: what do you think, and what have you already tried?",
    )
question = st.chat_input(
    f"Ask about {project['name']}…" if idea else "Write your idea above first…",
    submit_mode="disable",
    disabled=not idea,
)
pending = ss.pop("pending", None)  # (question, idea) typed on the project page
if pending and not question:
    question, idea = pending

settings = state.model_settings()
index = state.project_index(project["id"]) if ss.get("rag_on", True) else None
if new:
    chat_ui.reset_problem(chat, project)
    st.rerun()
elif more:
    chat["tier"] += 1
    chat_ui.handle_turn(prompts.MORE_HINT_MESSAGE, "more_hints", chat, project, settings, index, idea)
elif question:
    kind = "follow_up" if chat["problem"] else "question"
    chat_ui.handle_turn(question, kind, chat, project, settings, index, idea)
