"""Sidebar, like Claude: new chat, Chats, Projects, recent chats, then the model settings."""

import requests
import streamlit as st

from tutor import config

from . import state

RECENTS = 12


def render():
    store = state.store()
    projects = {p["id"]: p for p in store.list_projects()}
    with st.sidebar:
        st.markdown("**:material/school: Guided AI tutor**")
        if st.button("New chat", icon=":material/edit_square:", width="stretch", key="sidebar_new_chat"):
            state.new_chat(None)  # like Claude: a new chat has no project until you pick one
            st.switch_page(state.CHAT_PAGE)
        st.page_link(state.CHATS_PAGE, label="Chats", icon=":material/forum:", width="stretch")
        st.page_link(state.PROJECTS_PAGE, label="Projects", icon=":material/folder:", width="stretch")

        recents = store.list_all_chats()[:RECENTS]
        if recents:
            st.caption("Recents")
            open_id = st.session_state.chat["id"]
            with st.container(gap=None):
                for chat in recents:
                    label = chat["title"] or "Untitled"
                    project = state.project_name(chat, projects) or "No project"
                    if st.button(
                        f"**{label}**" if chat["id"] == open_id else label,
                        type="tertiary",
                        wrap=False,
                        key=f"recent_{chat['id']}",
                        help=f"{project} · {state.when(chat['updated'])}",
                    ):
                        state.go_to_chat(chat)

        st.divider()
        with st.expander("Model", icon=":material/memory:"):
            try:
                models = state.available_models()
            except requests.exceptions.RequestException:
                models = []
                st.error("Ollama is not reachable.", icon=":material/cloud_off:")
            options = models or [config.DEFAULT_MODEL]
            if st.session_state.get("model") not in options:
                st.session_state.model = config.DEFAULT_MODEL if config.DEFAULT_MODEL in options else options[0]
            st.selectbox("Ollama model", options, key="model")
            st.toggle("Search project documents (RAG)", value=True, key="rag_on")
            st.slider("Passages per question (top-k)", 1, 8, 4, key="top_k")
            st.slider("Temperature", 0.0, 1.0, 0.2, 0.1, key="temperature")
