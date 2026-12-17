"""Shared resources, session state and navigation of the Streamlit app.

Session state:
    project_id     project of the open chat (and of the next new chat)
    chat           the open chat (a dict, saved by the store after each turn)
    view_project   project shown on the project page
    pending        (question, idea) typed on a project page, answered when the chat page opens
"""

from pathlib import Path

import streamlit as st

from tutor import config, knowledge, llm, logbook, progress
from tutor.pipeline import ModelSettings
from tutor.rag import KnowledgeIndex
from tutor.store import Store

CHAT_PAGE = "app_pages/chat.py"
CHATS_PAGE = "app_pages/chats.py"
PROJECTS_PAGE = "app_pages/projects.py"
PROJECT_PAGE = "app_pages/project.py"


# ---------------------------------------------------------------- cached resources
# Cached objects outlive code reloads. Each cache key includes id() of the class, which changes when its module
# is reloaded, so a running server never keeps an instance of an outdated class.
@st.cache_resource
def _store(data_dir: str, class_id: int) -> Store:
    return Store(Path(data_dir))


def store() -> Store:
    return _store(str(config.data_dir()), id(Store))


@st.cache_resource(max_entries=16, show_spinner="Indexing project documents…")
def _index(folder: str, signature: tuple, class_id: int) -> KnowledgeIndex | None:
    return KnowledgeIndex.from_folder(Path(folder))


def project_index(project_id: str) -> KnowledgeIndex | None:
    folder = store().knowledge_dir(project_id)
    return _index(str(folder), knowledge.signature(folder), id(KnowledgeIndex))


@st.cache_data(ttl=60, show_spinner=False)
def available_models() -> list[str]:
    return llm.list_models()


@st.cache_data(show_spinner=False)
def model_thinks(model: str) -> bool:
    return llm.supports_thinking(model)


def model_settings() -> ModelSettings:
    """Settings chosen in the sidebar's Model section (widget keys model, top_k, temperature)."""
    ss = st.session_state
    model = ss.get("model") or config.DEFAULT_MODEL
    try:
        think = False if model_thinks(model) else None
    except Exception:  # Ollama unreachable: the turn itself will report it
        think = None
    return ModelSettings(model=model, temperature=ss.get("temperature", 0.2), top_k=ss.get("top_k", 4), think=think)


# ---------------------------------------------------------------- small helpers
def log_path(chat: dict) -> Path:
    return config.log_dir() / chat["project_id"] / f"chat_{chat['id']}.jsonl"


def chat_log(chat: dict) -> logbook.Logbook:
    return logbook.Logbook(config.log_dir() / chat["project_id"], chat["id"])


def stages_of(project: dict) -> list[str]:
    return project.get("stages") or ["General"]


def stage_goal(project: dict, stage: str) -> str:
    return Store.stage_goals(project).get(stage, "")


def project_progress(project: dict) -> progress.Progress:
    return progress.project_progress(config.log_dir() / project["id"], stages_of(project))


def project_summary(project: dict, limit: int = 140) -> str:
    """First line of the instructions, for project cards."""
    first = next((line.strip() for line in project["instructions"].splitlines() if line.strip()), "")
    if not first:
        return "No instructions yet."
    return first if len(first) <= limit else first[: limit - 1].rstrip() + "…"


def when(timestamp: str) -> str:
    return timestamp[:16].replace("T", " ")


# ---------------------------------------------------------------- navigation
def new_chat(project_id: str | None = None):
    """Open an empty chat (saved on its first message) in the given or current project."""
    project_id = project_id or st.session_state.project_id
    st.session_state.project_id = project_id
    st.session_state.chat = store().new_chat(project_id, stages_of(store().get_project(project_id))[0])


def open_chat(chat: dict):
    st.session_state.project_id = chat["project_id"]
    st.session_state.chat = store().load_chat(chat["project_id"], chat["id"])


def go_to_chat(chat: dict):
    open_chat(chat)
    st.switch_page(CHAT_PAGE)


def go_to_project(project_id: str):
    st.session_state.view_project = project_id
    st.switch_page(PROJECT_PAGE)


def init():
    ss = st.session_state
    projects = [p["id"] for p in store().list_projects()]
    if ss.get("project_id") not in projects:  # first visit, or the project was deleted meanwhile
        recent = store().list_all_chats()
        if recent:
            open_chat(recent[0])
        else:
            new_chat(projects[0])
    if ss.get("view_project") not in projects:
        ss.view_project = ss.project_id
    if ss.pop("clear_idea", False):
        ss.idea = ""
