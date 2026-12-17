"""Dialogs: create a project, project settings (general, documents, examples), rename and delete a chat."""

import streamlit as st

from tutor import knowledge, prompts, templates

from . import state

UPLOAD_HELP = "Course notes, rules, specifications… PDFs are converted to text once, at upload."


def _add_uploads(project_id: str, files):
    """Add uploaded files to a project's documents; rejected files are reported by show_upload_errors()."""
    errors = []
    for f in files or []:
        try:
            knowledge.add_file(state.store().knowledge_dir(project_id), f.name, f.getvalue())
        except ValueError as exc:
            errors.append(f"{f.name}: {exc}")
    st.session_state.upload_errors = errors


def show_upload_errors():
    """On-page alerts (not toasts): a rejected document must not go unnoticed."""
    for error in st.session_state.pop("upload_errors", []):
        st.error(error, title="Document not added", icon=":material/error:")


def _parse_stages(text: str) -> tuple[list[str], dict[str, str]]:
    """One stage per line, "Name: goal" (the goal is optional)."""
    names, goals = [], {}
    for line in text.splitlines():
        name, _, goal = line.partition(":")
        if name.strip():
            names.append(name.strip())
            if goal.strip():
                goals[name.strip()] = goal.strip()
    return names, goals


def _format_stages(project: dict) -> str:
    goals = state.store().stage_goals(project)
    return "\n".join(f"{s}: {goals[s]}" if goals.get(s) else s for s in state.stages_of(project))


@st.dialog("New project", width="medium")
def new_project():
    options = {t.id: t for t in templates.list_templates()}
    template_id = st.segmented_control(
        "Start from", list(options), format_func=lambda tid: options[tid].name, default="blank", required=True
    )
    template = options[template_id]
    st.caption(template.description)

    name = st.text_input("Project name", placeholder="e.g. Computer vision course, Team crack detector")
    instructions = st.text_area(
        "Project instructions",
        value=template.instructions,
        height=150,
        key=f"new_instructions_{template.id}",  # refilled when the template changes
        placeholder="What should the tutor know in every chat? The course or project, the tools you use, "
        "rules it must respect…",
    )
    files = st.file_uploader(
        "Documents (optional)", type=knowledge.ACCEPTED_TYPES, accept_multiple_files=True, help=UPLOAD_HELP
    )
    if template.knowledge_dir:
        count = len(knowledge.list_files(template.knowledge_dir))
        st.caption(f"The {template.name} template also adds its {count} documents.")

    if st.button("Create project", type="primary", disabled=not name.strip()):
        project = state.store().create_project(name, template, instructions)
        _add_uploads(project["id"], files)
        state.go_to_project(project["id"])


@st.dialog("Project settings", width="large")
def project_settings(project: dict):
    store = state.store()
    general, documents, examples, danger = st.tabs(["General", "Documents", "Example dialogues", "Delete"])

    with general:
        name = st.text_input("Project name", value=project["name"])
        instructions = st.text_area(
            "Project instructions",
            value=project["instructions"],
            height=180,
            help="Added to the tutor's prompt in every chat of this project.",
        )
        stages = st.text_area(
            "Work stages (one per line: name, then its goal after a colon)",
            value=_format_stages(project),
            height=180,
            help="Each chat is tagged with one stage, saved in every log record. The goal of the current stage "
            "is added to the tutor's prompt so its hints stay relevant.",
        )
        names, goals = _parse_stages(stages)
        if st.button("Save", type="primary", disabled=not (name.strip() and names), key="save_general"):
            store.update_project(
                project["id"], name=name.strip(), instructions=instructions.strip(), stages=names, stage_goals=goals
            )
            st.rerun()

    with documents:
        folder = store.knowledge_dir(project["id"])
        files = knowledge.list_files(folder)
        st.caption(f"{len(files)} document(s). The tutor searches them (RAG) and cites them by section.")
        with st.container(gap=None):
            for path in files:
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.markdown(f":material/description: `{path.name}`")
                    st.caption(f"{path.stat().st_size / 1024:.0f} KB")
                    if st.button(
                        "", icon=":material/delete:", type="tertiary", key=f"rm_{path.name}", help=f"Remove {path.name}"
                    ):
                        knowledge.remove_file(folder, path.name)
                        st.rerun(scope="fragment")
        show_upload_errors()
        upload_key = f"upload_{st.session_state.get('upload_round', 0)}"
        uploads = st.file_uploader(
            "Add documents",
            type=knowledge.ACCEPTED_TYPES,
            accept_multiple_files=True,
            key=upload_key,
            help=UPLOAD_HELP,
        )
        if st.button("Add to project", icon=":material/upload:", disabled=not uploads):
            _add_uploads(project["id"], uploads)
            st.session_state.upload_round = st.session_state.get("upload_round", 0) + 1  # empties the uploader
            st.rerun(scope="fragment")

    with examples:
        st.caption(
            "Example dialogues show the tutor how to guide in this subject (one per hint tier works well). "
            "Leave empty to use the built-in generic examples."
        )
        text = st.text_area(
            "Example dialogues",
            value=project.get("examples", ""),
            height=320,
            placeholder=prompts.DEFAULT_EXAMPLES[:400] + "…",
            label_visibility="collapsed",
        )
        if st.button("Save", type="primary", key="save_examples"):
            store.update_project(project["id"], examples=text.strip())
            st.rerun()

    with danger:
        st.markdown("Deleting a project removes its chats and documents.")
        st.caption("Conversation logs in logs/ are kept: they are the graded record.")
        confirm = st.checkbox(f"I want to delete {project['name']}")
        if st.button("Delete project", icon=":material/delete:", disabled=not confirm):
            store.delete_project(project["id"])
            st.session_state.pop("project_id", None)  # state.init() opens another chat
            st.switch_page(state.PROJECTS_PAGE)


@st.dialog("Rename chat")
def rename_chat():
    chat = st.session_state.chat
    title = st.text_input("Chat title", value=chat["title"])
    if st.button("Save", type="primary", disabled=not title.strip()):
        chat["title"] = title.strip()
        state.store().save_chat(chat)
        st.rerun()


@st.dialog("Delete chat")
def delete_chat():
    chat = st.session_state.chat
    st.markdown(f"Delete **{chat['title']}**?")
    st.caption("Its log file stays in logs/ (append-only record).")
    if st.button("Delete", type="primary", icon=":material/delete:"):
        state.store().delete_chat(chat["project_id"], chat["id"])
        state.new_chat(chat["project_id"])
        st.rerun()
