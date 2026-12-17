"""Chats page: every conversation of every project, newest first, with search."""

import streamlit as st

from ui import state

store = state.store()
projects = {p["id"]: p for p in store.list_projects()}

with st.container(horizontal=True, vertical_alignment="center"):
    st.title("Chats")
    st.space("stretch")
    if st.button("New chat", icon=":material/add:", type="primary", key="chats_new_chat"):
        state.new_chat(None)
        st.switch_page(state.CHAT_PAGE)

query = (
    (
        st.text_input(
            "Search chats",
            placeholder="Search your chats…",
            label_visibility="collapsed",
            icon=":material/search:",
            live=True,
        )
        or ""
    )
    .strip()
    .lower()
)
chats = [c for c in store.list_all_chats() if query in (c["title"] + " " + state.project_name(c, projects)).lower()]
st.caption(f"{len(chats)} chat(s)")

with st.container(gap=None):
    for chat in chats:
        project = state.project_name(chat, projects)
        with st.container(horizontal=True, vertical_alignment="center"):
            if st.button(chat["title"] or "Untitled", type="tertiary", wrap=False, key=f"open_{chat['id']}"):
                state.go_to_chat(chat)
            st.space("stretch")
            st.caption(
                f":material/folder: {project} · {state.when(chat['updated'])}"
                if project
                else state.when(chat["updated"])
            )
