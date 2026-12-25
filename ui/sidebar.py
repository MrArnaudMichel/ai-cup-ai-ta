"""Sidebar, like Claude: new chat, then Projects and Chats as collapsible lists, then the model settings."""

import requests
import streamlit as st

from tutor import config

from . import state

# The two lists scroll inside their section, and together the sidebar fits the window (100vh).
# Native heights are fixed pixels only, so this targets our own keyed containers (.st-key-<key>), as requested.
SIDEBAR_RESERVED = "340px"  # title, New chat, the two section headers and the Model section
LISTS_CSS = f"""<style>
.st-key-sidebar_projects_list, .st-key-sidebar_chats_list {{
  max-height: calc((100vh - {SIDEBAR_RESERVED}) / 2);
  overflow-y: auto;
}}
</style>"""


def _item(label: str, key: str, active: bool, help: str) -> bool:
    return st.button(f"**{label}**" if active else label, type="tertiary", wrap=False, key=key, help=help)


def render():
    store = state.store()
    ss = st.session_state
    projects = store.list_projects()
    names = {p["id"]: p["name"] for p in projects}
    chats = store.list_all_chats()
    with st.sidebar:
        st.html(LISTS_CSS)
        st.markdown("**:material/school: Guided AI tutor**")
        if st.button("New chat", icon=":material/edit_square:", width="stretch", key="sidebar_new_chat"):
            state.new_chat(None)  # like Claude: a new chat has no project; a project's page starts chats in it
            st.switch_page(state.CHAT_PAGE)

        with st.expander(
            f"Projects ({len(projects)})", icon=":material/folder:", expanded=True, key="sidebar_projects"
        ):
            st.page_link(state.PROJECTS_PAGE, label="All projects", icon=":material/grid_view:", width="stretch")
            with st.container(gap=None, key="sidebar_projects_list"):
                for project in projects:
                    active = ss.get("project_id") == project["id"]  # project of the open chat
                    if _item(project["name"], f"side_project_{project['id']}", active, "Open the project"):
                        state.go_to_project(project["id"])

        with st.expander(f"Chats ({len(chats)})", icon=":material/forum:", expanded=True, key="sidebar_chats"):
            st.page_link(state.CHATS_PAGE, label="All chats", icon=":material/list:", width="stretch")
            with st.container(gap=None, key="sidebar_chats_list"):
                for chat in chats:
                    project = names.get(chat["project_id"], "No project")
                    if _item(
                        chat["title"] or "Untitled",
                        f"recent_{chat['id']}",
                        chat["id"] == ss.chat["id"],
                        f"{project} · {state.when(chat['updated'])}",
                    ):
                        state.go_to_chat(chat)

        with st.expander("Model", icon=":material/memory:"):
            try:
                models = state.available_models()
            except requests.exceptions.RequestException:
                models = []
                st.error("Ollama is not reachable.", icon=":material/cloud_off:")
            options = models or [config.DEFAULT_MODEL]
            if ss.get("model") not in options:
                ss.model = config.DEFAULT_MODEL if config.DEFAULT_MODEL in options else options[0]
            st.selectbox("Ollama model", options, key="model")
            st.toggle("Search project documents (RAG)", value=True, key="rag_on")
            st.slider("Passages per question (top-k)", 1, 8, 4, key="top_k")
            st.slider("Temperature", 0.0, 1.0, 0.2, 0.1, key="temperature")
            st.toggle(
                "Debug mode",
                value=config.debug_default(),
                key="debug_mode",
                help="On: pick any hint tier directly, to test the tutor. Off: hints go one tier at a time, "
                "only with More hints (1 → 2 → 3). The log records the mode of every turn.",
            )
