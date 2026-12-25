"""Shared resources, session state and navigation of the Streamlit app.

Session state:
    project_id     project of the open chat, None for a chat without a project
    chat           the open chat (a dict, saved by the store after each turn)
    view_project   project shown on the project page
    pending        first question typed on a project page, answered when the chat page opens
"""

from pathlib import Path

import streamlit as st

from tutor import config, knowledge, llm, logbook, prompts
from tutor.pipeline import ModelSettings
from tutor.rag import KnowledgeIndex
from tutor.store import Store

CHAT_PAGE = "app_pages/chat.py"
CHATS_PAGE = "app_pages/chats.py"
PROJECTS_PAGE = "app_pages/projects.py"
PROJECT_PAGE = "app_pages/project.py"

# What a chat without a project uses: no instructions, no documents, the generic examples and stages.
NO_PROJECT = {"id": None, "name": "No project", "instructions": "", "examples": "", "stages": prompts.DEFAULT_STAGES}
NO_PROJECT_LOGS = "no_project"  # logs/<this>/chat_<id>.jsonl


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


def debug_mode() -> bool:
    """Debug mode: the hint tier can be picked directly. Off: only "More hints" moves it, one tier at a time."""
    return st.session_state.get("debug_mode", config.debug_default())


# ---------------------------------------------------------------- small helpers
def _log_folder(chat: dict) -> Path:
    return config.log_dir() / (chat["project_id"] or NO_PROJECT_LOGS)


def log_path(chat: dict) -> Path:
    return _log_folder(chat) / f"chat_{chat['id']}.jsonl"


def chat_log(chat: dict) -> logbook.Logbook:
    return logbook.Logbook(_log_folder(chat), chat["id"])


def project_of(chat: dict, projects: dict[str, dict]) -> dict:
    return projects.get(chat["project_id"]) or NO_PROJECT


def project_name(chat: dict, projects: dict[str, dict]) -> str:
    """Name of the chat's project, or "" for a chat without one."""
    return projects.get(chat["project_id"], {}).get("name", "")


def stages_of(project: dict) -> list[str]:
    return project.get("stages") or ["General"]


def project_summary(project: dict, limit: int = 140) -> str:
    """First line of the instructions, for project cards."""
    first = next((line.strip() for line in project["instructions"].splitlines() if line.strip()), "")
    if not first:
        return "No instructions yet."
    return first if len(first) <= limit else first[: limit - 1].rstrip() + "…"


def when(timestamp: str) -> str:
    return timestamp[:16].replace("T", " ")


# ---------------------------------------------------------------- navigation
def new_chat(project_id: str | None):
    """Open an empty chat (saved on its first message), in a project or without one (None)."""
    project = store().get_project(project_id) if project_id else NO_PROJECT
    st.session_state.project_id = project_id
    st.session_state.chat = store().new_chat(project_id, stages_of(project)[0])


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
    pid = ss.get("project_id")
    if "chat" not in ss or (pid is not None and pid not in projects):  # first visit, or its project was deleted
        recent = store().list_all_chats()
        if recent:
            open_chat(recent[0])
        else:
            new_chat(None)
    if ss.get("view_project") not in projects:
        ss.view_project = ss.project_id if ss.project_id in projects else (projects[0] if projects else None)
    if ss.pop("clear_idea", False):
        ss.idea = ""
