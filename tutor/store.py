"""Projects and conversations saved as JSON files, so they survive restarts.

data/projects/<project_id>/project.json
data/projects/<project_id>/chats/<chat_id>.json

Chat files hold what the UI needs (messages, hint tier, model history) and may be renamed or deleted.
The graded record is the separate append-only log (tutor/logbook.py), which deleting a chat never touches.
"""
import json
import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path

DEFAULT_PROJECT = "General"


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _write(path: Path, data: dict):
    """Write to a temp file then rename, so a crash never leaves half a JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class Store:
    def __init__(self, root: Path):
        self.root = root / "projects"
        self.root.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------ projects
    def list_projects(self) -> list[dict]:
        projects = [_read(p) for p in self.root.glob("*/project.json")]
        if not projects:
            projects = [self.create_project(DEFAULT_PROJECT, "")]
        return sorted(projects, key=lambda p: p["created"])

    def get_project(self, project_id: str) -> dict:
        return _read(self.root / project_id / "project.json")

    def create_project(self, name: str, instructions: str) -> dict:
        project = {"id": uuid.uuid4().hex[:12], "name": name.strip() or "Untitled project",
                   "instructions": instructions.strip(), "created": _now()}
        _write(self.root / project["id"] / "project.json", project)
        return project

    def update_project(self, project_id: str, **fields) -> dict:
        project = self.get_project(project_id) | fields
        _write(self.root / project_id / "project.json", project)
        return project

    def delete_project(self, project_id: str):
        shutil.rmtree(self.root / project_id)

    # ------------------------------------------------------------ chats
    @staticmethod
    def new_chat(project_id: str, stage: str) -> dict:
        """A chat lives only in memory until its first message is saved."""
        return {"id": uuid.uuid4().hex[:12], "project_id": project_id, "title": "", "stage": stage,
                "created": _now(), "updated": _now(), "tier": 1, "problem": "", "problem_sources": [],
                "history": [], "messages": []}

    def list_chats(self, project_id: str) -> list[dict]:
        """Most recently updated first."""
        chats = [_read(p) for p in (self.root / project_id / "chats").glob("*.json")]
        return sorted(chats, key=lambda c: c["updated"], reverse=True)

    def load_chat(self, project_id: str, chat_id: str) -> dict:
        return _read(self.root / project_id / "chats" / f"{chat_id}.json")

    def save_chat(self, chat: dict):
        chat["updated"] = _now()
        _write(self.root / chat["project_id"] / "chats" / f"{chat['id']}.json", chat)

    def delete_chat(self, project_id: str, chat_id: str):
        (self.root / project_id / "chats" / f"{chat_id}.json").unlink(missing_ok=True)


def chat_title(first_question: str, limit: int = 60) -> str:
    text = " ".join(first_question.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"
