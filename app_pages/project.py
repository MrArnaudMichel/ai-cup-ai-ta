"""Project page: its chats, its stage progress (from the logs) with reflections, and its settings."""

import streamlit as st

from tutor import knowledge, progress
from ui import dialogs, state

ss = st.session_state
store = state.store()
project = store.get_project(ss.view_project)
chats = store.list_chats(project["id"])
docs = knowledge.list_files(store.knowledge_dir(project["id"]))
stages = state.stages_of(project)

st.page_link(state.PROJECTS_PAGE, label="All projects", icon=":material/arrow_back:")
dialogs.show_upload_errors()

main, side = st.columns([2, 1], gap="large")


def save_reflection(stage: str, widget_key: str):
    reflections = store.get_project(project["id"]).get("reflections", {}) | {stage: ss[widget_key].strip()}
    store.update_project(project["id"], reflections=reflections)


with main:
    st.title(project["name"])
    st.caption(state.project_summary(project, limit=240))
    chats_tab, progress_tab = st.tabs(["Chats", "Stage progress"])

    with chats_tab:
        if not chats:
            st.caption("No chats yet: pick a stage, write your idea and ask your first question below.")
        with st.container(gap=None):
            for chat in chats:
                with st.container(horizontal=True, vertical_alignment="center"):
                    if st.button(chat["title"] or "Untitled", type="tertiary", wrap=False, key=f"open_{chat['id']}"):
                        state.go_to_chat(chat)
                    st.space("stretch")
                    st.caption(f"{chat['stage']} · {state.when(chat['updated'])}")

    with progress_tab:
        prog = state.project_progress(project)
        reflections = project.get("reflections", {})
        lo, hi = progress.REFLECTION_WORDS
        done = sum(lo <= progress.word_count(reflections.get(s, "")) <= hi for s in stages)
        with st.container(horizontal=True):
            st.metric("Stages covered", f"{prog.covered}/{len(stages)}", border=True)
            st.metric("Own idea stated", f"{prog.with_idea}/{prog.requests}", border=True)
            st.metric("Reflections", f"{done}/{len(stages)}", border=True)
        if prog.broken_logs:
            st.error(", ".join(prog.broken_logs), title="Logs that fail verification", icon=":material/gpp_bad:")
        st.caption(
            f"Counted from this project's logs. Aim for every stage covered, {progress.MIN_QUESTIONS}+ real "
            f"questions per stage, your idea before every request, and a {lo}–{hi} word reflection per stage "
            "on how your thinking changed."
        )

        for i, stage in enumerate(stages):
            stats = prog.stages[stage]
            with st.container(border=True):
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.markdown(f"**{stage}**")
                    st.space("stretch")
                    if stats.covered:
                        st.badge(
                            f"{stats.questions} question(s)",
                            icon=":material/help:",
                            color="green" if stats.enough_questions else "orange",
                        )
                        st.badge(
                            f"idea {stats.with_idea}/{stats.requests}",
                            icon=":material/psychology:",
                            color="green" if stats.with_idea == stats.requests else "orange",
                        )
                    else:
                        st.badge("Not covered yet", icon=":material/radio_button_unchecked:", color="gray")
                if goal := state.stage_goal(project, stage):
                    st.caption(goal)
                key = f"reflection_{project['id']}_{i}"
                text = st.text_area(
                    f"Reflection on {stage}",
                    value=reflections.get(stage, ""),
                    key=key,
                    height=120,
                    placeholder="What did you think before asking, what did the hints change, what did you learn?",
                    on_change=save_reflection,
                    args=(stage, key),
                )
                words = progress.word_count(text)
                color = "green" if lo <= words <= hi else ("gray" if words == 0 else "orange")
                st.markdown(f":{color}[{words} words] · {lo}–{hi} expected")

        st.download_button(
            "Download stage log and reflections",
            progress.export_markdown(project, prog, store.get_project(project["id"]).get("reflections", {})),
            file_name=f"{project['name'].replace(' ', '_')}_stages.md",
            mime="text/markdown",
            icon=":material/download:",
            help="Markdown worksheet for the Stage 2 report: per stage, every logged question, idea and reply.",
        )

with side, st.container(border=True):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown("**Project settings**")
        st.space("stretch")
        if st.button("Edit", icon=":material/edit:", type="tertiary", help="Instructions, stages, documents, examples"):
            dialogs.project_settings(project)
    st.markdown(":material/description: **Instructions**")
    st.caption(project["instructions"] or "None: the tutor helps with general programming and machine learning.")
    st.markdown(f":material/library_books: **Documents** ({len(docs)})")
    st.caption("\n".join(f"- `{d.name}`" for d in docs) or "None yet: add course notes, rules or specifications.")
    st.markdown(":material/flag: **Stages**")
    st.caption(" · ".join(stages))
    st.markdown(":material/forum: **Example dialogues**")
    st.caption("Custom" if project.get("examples") else "Built-in generic examples")

# ---------------------------------------------------------------- start a chat: stage, own idea, question
with st.bottom:
    stage = st.segmented_control("Stage of the new chat", stages, default=stages[0], key="project_stage", required=True)
    idea = (
        st.text_input(
            "Your idea first",
            key="project_idea",
            label_visibility="collapsed",
            live=True,
            placeholder="Your idea first: what do you think, and what have you already tried?",
        )
        or ""
    ).strip()
question = st.chat_input(
    f"Start a chat in {project['name']}…" if idea else "Write your idea above first…", disabled=not idea
)
if question:
    state.new_chat(project["id"])
    ss.chat["stage"] = stage
    ss.pending = (question, idea)  # answered by the chat page, with the hint tiers and the log
    st.switch_page(state.CHAT_PAGE)
