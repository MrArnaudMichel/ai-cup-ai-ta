"""Shared resources, session state and navigation callbacks of the Streamlit app."""

from pathlib import Path

import streamlit as st

from tutor import config, knowledge, llm, logbook
from tutor.rag import KnowledgeIndex
from tutor.store import Store


@st.cache_resource
def _store(data_dir: str) -> Store:
    return Store(Path(data_dir))


def store() -> Store:
    return _store(str(config.data_dir()))


@st.cache_resource(max_entries=16, show_spinner="Indexing project documents…")
def _index(folder: str, signature: tuple) -> KnowledgeIndex | None:
    return KnowledgeIndex.from_folder(Path(folder))


def project_index(project_id: str) -> KnowledgeIndex | None:
    folder = store().knowledge_dir(project_id)
    return _index(str(folder), knowledge.signature(folder))


@st.cache_data(ttl=60, show_spinner=False)
def available_models() -> list[str]:
    return llm.list_models()


@st.cache_data(show_spinner=False)
def model_thinks(model: str) -> bool:
    return llm.supports_thinking(model)


def log_path(chat: dict) -> Path:
    return config.log_dir() / chat["project_id"] / f"chat_{chat['id']}.jsonl"


def chat_log(chat: dict) -> logbook.Logbook:
    return logbook.Logbook(config.log_dir() / chat["project_id"], chat["id"])


def stages_of(project: dict) -> list[str]:
    return project.get("stages") or ["General"]


# ---------------------------------------------------------------- navigation (used as on_click callbacks)
def open_latest_chat(project_id: str):
    chats = store().list_chats(project_id)
    if chats:
        st.session_state.chat = chats[0]
    else:
        st.session_state.chat = store().new_chat(project_id, stages_of(store().get_project(project_id))[0])


def open_project(project_id: str):
    st.session_state.project_id = project_id
    open_latest_chat(project_id)


def open_chat(chat_id: str):
    st.session_state.chat = store().load_chat(st.session_state.project_id, chat_id)


def start_new_chat():
    chat = st.session_state.chat
    if chat["messages"]:  # an empty chat simply stays open
        st.session_state.chat = store().new_chat(st.session_state.project_id, chat["stage"])


def switch_project(widget_key: str):
    open_project(st.session_state[widget_key])


def set_stage(widget_key: str):
    chat = st.session_state.chat
    chat["stage"] = st.session_state[widget_key]
    if chat["messages"]:
        store().save_chat(chat)


def init():
    ss = st.session_state
    projects = {p["id"]: p for p in store().list_projects()}
    if ss.get("project_id") not in projects:  # first visit, or the project was deleted meanwhile
        open_project(next(iter(projects)))
    if ss.pop("clear_idea", False):
        ss.idea = ""
