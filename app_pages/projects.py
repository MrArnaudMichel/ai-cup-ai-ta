"""Projects page: a searchable grid of project cards, like Claude's projects."""

import streamlit as st

from tutor import knowledge
from ui import dialogs, state

store = state.store()

with st.container(horizontal=True, vertical_alignment="center"):
    st.title("Projects")
    st.space("stretch")
    if st.button("New project", icon=":material/add:", type="primary"):
        dialogs.new_project()

query = (
    st.text_input(
        "Search projects",
        placeholder="Search projects…",
        label_visibility="collapsed",
        icon=":material/search:",
        live=True,
    )
    or ""
).strip()
all_projects = store.list_projects()
projects = [p for p in all_projects if query.lower() in (p["name"] + p["instructions"]).lower()]
projects.sort(key=lambda p: max([c["updated"] for c in store.list_chats(p["id"])] or [p["created"]]), reverse=True)

if not all_projects:
    st.caption(
        "No project yet. A project groups chats with shared instructions and documents; chats can also live "
        "without a project."
    )
elif not projects:
    st.caption("No project matches your search.")

columns = st.columns(2)
for i, project in enumerate(projects):
    chats = store.list_chats(project["id"])
    docs = knowledge.list_files(store.knowledge_dir(project["id"]))
    with columns[i % 2], st.container(border=True, height="stretch"):
        with st.container(horizontal=True, vertical_alignment="center"):
            if st.button(f"**{project['name']}**", type="tertiary", key=f"open_{project['id']}", wrap=False):
                state.go_to_project(project["id"])
            st.space("stretch")
            action = st.menu_button(
                "",
                ["Open", "Delete project"],
                icon=":material/more_horiz:",
                type="tertiary",
                key=f"card_menu_{project['id']}",
                help=f"Actions for {project['name']}",
            )
        if action == "Open":
            state.go_to_project(project["id"])
        elif action == "Delete project":
            dialogs.delete_project(project)
        st.caption(state.project_summary(project))
        updated = state.when(chats[0]["updated"]) if chats else state.when(project["created"])
        st.caption(
            f":material/forum: {len(chats)} chat(s) · :material/description: {len(docs)} document(s) · {updated}"
        )
