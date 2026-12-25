"""Paths and service URLs, overridable with environment variables (tests point them at temp folders)."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = ROOT / "templates"
DEFAULT_MODEL = "qwen3.5:9b"


def data_dir() -> Path:
    """Projects, chats and their knowledge files."""
    return Path(os.environ.get("TUTOR_DATA_DIR", ROOT / "data"))


def log_dir() -> Path:
    """Append-only conversation logs (the graded record)."""
    return Path(os.environ.get("TUTOR_LOG_DIR", ROOT / "logs"))


def debug_default() -> bool:
    """Debug mode on by default while the AI TA is being tested; TUTOR_DEBUG=0 starts it off (one tier at a time)."""
    return os.environ.get("TUTOR_DEBUG", "1") != "0"


def ollama_url() -> str:
    return os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
