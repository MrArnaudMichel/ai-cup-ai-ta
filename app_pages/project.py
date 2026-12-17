"""Project page: start a chat, the project's chats, and its instructions, documents and stages."""

import streamlit as st

from tutor import knowledge
from ui import dialogs, state

ss = st.session_state
store = state.store()
if not ss.get("view_project"):  # no project left
    st.switch_page(state.PROJECTS_PAGE)
project = store.get_project(ss.view_project)
chats = store.list_chats(project["id"])
docs = knowledge.list_files(store.knowledge_dir(project["id"]))

st.page_link(state.PROJECTS_PAGE, label="All projects", icon=":material/arrow_back:")
dialogs.show_upload_errors()

main, side = st.columns([2, 1], gap="large")

with main:
    with st.container(horizontal=True, vertical_alignment="center"):
        st.title(project["name"])
        st.space("stretch")
        if st.button(
            "New chat", icon=":material/edit_square:", key="project_new_chat", help="A new chat in this project"
        ):
            state.new_chat(project["id"])
            st.switch_page(state.CHAT_PAGE)
    st.caption(state.project_summary(project, limit=240))
    st.space("small")
    st.subheader("Chats")
    if not chats:
        st.caption("No chats yet: ask your first question below.")
    with st.container(gap=None):
        for chat in chats:
            with st.container(horizontal=True, vertical_alignment="center"):
                if st.button(chat["title"] or "Untitled", type="tertiary", wrap=False, key=f"open_{chat['id']}"):
                    state.go_to_chat(chat)
                st.space("stretch")
                st.caption(state.when(chat["updated"]))

with side, st.container(border=True):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown("**Project settings**")
        st.space("stretch")
        action = st.menu_button(
            "Project actions",
            ["Settings", "Delete project"],
            icon=":material/more_horiz:",
            type="tertiary",
            key=f"project_menu_{project['id']}",
            help="Instructions, stages, documents, examples, or delete the project",
        )
        if action == "Settings":
            dialogs.project_settings(project)
        elif action == "Delete project":
            dialogs.delete_project(project)
    st.markdown(":material/description: **Instructions**")
    st.caption(project["instructions"] or "None: the tutor helps with general programming and machine learning.")
    st.markdown(f":material/library_books: **Documents** ({len(docs)})")
    st.caption("\n".join(f"- `{d.name}`" for d in docs) or "None yet: add course notes, rules or specifications.")
    st.markdown(":material/flag: **Stages**")
    st.caption(" · ".join(state.stages_of(project)))
    st.markdown(":material/forum: **Example dialogues**")
    st.caption("Custom" if project.get("examples") else "Built-in generic examples")

question = st.chat_input(f"Start a chat in {project['name']}…")
if question:
    state.new_chat(project["id"])
    ss.pending = question  # answered by the chat page, with the idea field and hint tiers
    st.switch_page(state.CHAT_PAGE)
