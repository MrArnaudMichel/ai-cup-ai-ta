import re
from pathlib import Path

import pytest

AICUP_KNOWLEDGE = Path(__file__).resolve().parent.parent / "templates" / "aicup2026" / "knowledge"


class FakeChat:
    """Stands in for tutor.llm.chat: returns the given replies in order and records every call."""

    def __init__(self, replies: list[str]):
        self.replies = replies
        self.calls: list[list[dict]] = []

    def __call__(self, model, messages, temperature, *, on_token=None, **kwargs):
        self.calls.append(list(messages))
        reply = self.replies[min(len(self.calls), len(self.replies)) - 1]
        for token in re.findall(r"\S+\s*|\s+", reply):  # streamed like Ollama, piece by piece
            if on_token:
                on_token(token)
        return reply


@pytest.fixture
def fake_chat(monkeypatch):
    def install(*replies: str) -> FakeChat:
        fake = FakeChat(list(replies))
        monkeypatch.setattr("tutor.llm.chat", fake)
        return fake

    return install


@pytest.fixture
def isolated_dirs(tmp_path, monkeypatch):
    """Point data and logs at a temp folder."""
    monkeypatch.setenv("TUTOR_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("TUTOR_LOG_DIR", str(tmp_path / "logs"))
    return tmp_path
