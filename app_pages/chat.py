"""Chat page: one conversation with the tutor, in a project or without one."""

import streamlit as st

from tutor import knowledge, logbook, prompts
from ui import chat as chat_ui
from ui import dialogs, state

ss = st.session_state
store = state.store()
projects = {p["id"]: p for p in store.list_projects()}
chat = ss.chat
project = state.project_of(chat, projects)  # state.NO_PROJECT for a chat without a project


# ---------------------------------------------------------------- header: Project / Chat title, log, options
with st.container(horizontal=True, vertical_alignment="center"):
    if project["id"] and st.button(project["name"], icon=":material/folder:", type="tertiary", help="Open the project"):
        state.go_to_project(project["id"])
    if chat["messages"]:
        st.markdown(f"/ **{chat['title']}**" if project["id"] else f"**{chat['title']}**")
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

# ---------------------------------------------------------------- empty chat
# New chat has no project; a project's page starts chats in that project.
if not chat["messages"]:
    st.space("medium")
    st.markdown("## What are you working on?")
    if project["id"]:
        doc_count = len(knowledge.list_files(store.knowledge_dir(project["id"])))
        about = f"{doc_count} document(s) in this project."
    else:
        about = (
            "General programming and machine learning help. "
            "To use a project's instructions and documents, start the chat from its page."
        )
    st.caption(
        f"{about} Write your own idea first, then ask: the tutor guides you "
        "one hint at a time (direction, then a specific hint, then a short example)."
    )

# ---------------------------------------------------------------- work stage (logged with every turn)
stages = state.stages_of(project)
if chat["stage"] not in stages:  # the project's stages were edited
    chat["stage"] = stages[0]
stage_key = f"stage_{chat['id']}"
if ss.get(stage_key) != chat["stage"]:
    ss[stage_key] = chat["stage"]


def change_stage():
    previous, chat["stage"] = chat["stage"], ss[stage_key]
    if chat["messages"]:
        store.save_chat(chat)
        state.chat_log(chat).append(
            "stage_change",
            project=project["name"],
            chat=chat["title"],
            previous_stage=previous,
            stage=chat["stage"],
        )


# ---------------------------------------------------------------- hint tiers (toggle, also moved by the buttons)
tier_key = f"tier_{chat['id']}"
if chat.get("tier") not in prompts.TIER_NAMES:  # repair a chat saved with an invalid tier
    chat["tier"] = 1
if ss.get(tier_key) != chat["tier"]:  # "More hints" and "New question" change the tier in code
    ss[tier_key] = chat["tier"]


def change_tier():
    if ss[tier_key] not in prompts.TIER_NAMES:  # the browser can send no value when the picker is shown again
        ss[tier_key] = chat["tier"]
        return
    previous, chat["tier"] = chat["tier"], ss[tier_key]
    if chat["messages"]:
        store.save_chat(chat)
        state.chat_log(chat).append(
            "tier_change",
            project=project["name"],
            chat=chat["title"],
            stage=chat["stage"],
            previous_tier=previous,
            tier=chat["tier"],
        )


# The tiered-hint system can be switched off (session-wide): no tier instruction, no "More hints".
with st.container(horizontal=True, vertical_alignment="bottom"):
    if project["id"]:
        st.selectbox(
            "Stage",
            stages,
            key=stage_key,
            on_change=change_stage,
            width=170,
            help="The stage of the work you are on. Saved in every log record.",
        )
    if tiers_on := ss.get("tiers_on", True):
        st.segmented_control(
            "Hint tier",
            list(prompts.TIER_NAMES),
            format_func=lambda t: f"{t} · {prompts.TIER_NAMES[t]}",
            key=tier_key,
            required=True,
            on_change=change_tier,
            help="Level of help for the next reply. Saved in every log record.",
        )
    st.space("stretch")
    st.toggle(
        "Tiered hints",
        value=True,
        key="tiers_on",
        help="Off: plain, complete answers, with no guiding rules and no code limit. "
        "Keep it on for graded AI CUP work; the log records the mode of every turn.",
    )
st.caption(prompts.TIER_DESCRIPTIONS[chat["tier"]] if tiers_on else "Tiered hints are off: plain, complete answers.")

# ---------------------------------------------------------------- conversation
chat_ui.render(chat)

# ---------------------------------------------------------------- bottom bar: hint buttons and idea (tiered mode only)
more = new = False
if tiers_on:
    with st.bottom:
        with st.container(horizontal=True, vertical_alignment="center"):
            st.space("stretch")
            more = st.button(
                "More hints",
                icon=":material/lightbulb:",
                type="tertiary",
                disabled=chat["tier"] >= 3 or not chat["problem"],
                help="Still stuck? Move up one hint tier on the same problem (1 → 2 → 3).",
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
            placeholder="Your idea first: what do you think, and what have you already tried?",
        )
question = st.chat_input(f"Ask about {project['name']}…" if project["id"] else "Ask anything…", submit_mode="disable")
question = question or ss.pop("pending", None)  # first question typed on the project page

settings = state.model_settings()
index = state.project_index(project["id"]) if project["id"] and ss.get("rag_on", True) else None
if new:
    chat_ui.reset_problem(chat, project)
    st.rerun()
elif more:
    chat["tier"] += 1
    chat_ui.handle_turn(prompts.MORE_HINT_MESSAGE, "more_hints", chat, project, settings, index)
elif question:
    kind = "follow_up" if chat["problem"] else "question"
    chat_ui.handle_turn(question, kind, chat, project, settings, index, tiers_on=tiers_on)
