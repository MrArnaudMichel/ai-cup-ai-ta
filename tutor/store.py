"""Projects and chats saved as JSON files, so they survive restarts.

<data>/projects/<project_id>/project.json      name, instructions, stages, example dialogues
<data>/projects/<project_id>/knowledge/        the project's documents (RAG)
<data>/projects/<project_id>/chats/<id>.json   one file per chat of a project
<data>/chats/<id>.json                         chats without a project (project_id is None)

Chat files hold what the UI needs (messages, hint tier, model history) and may be renamed or deleted.
The graded record is the separate append-only log (tutor/logbook.py), which deleting a chat never touches.
"""

import json
import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path

from . import templates

SCHEMA = 2
DEFAULT_TEMPLATE = "aicup2026"  # the first project a new install gets, and what schema-1 projects were


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="microseconds")


def _write(path: Path, data: dict):
    """Write to a temp file then rename, so a crash never leaves half a JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def chat_title(first_question: str, limit: int = 60) -> str:
    text = " ".join(first_question.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


class Store:
    def __init__(self, data_dir: Path):
        self.root = data_dir / "projects"
        self.loose = data_dir / "chats"  # chats without a project
        fresh = not self.root.exists()
        self.root.mkdir(parents=True, exist_ok=True)
        self._migrate()
        if fresh:  # first install only: deleting every project later must not bring it back
            self.create_project("AI CUP 2026", self._default_template())

    # ------------------------------------------------------------ projects
    def list_projects(self) -> list[dict]:
        projects = [_read(p) for p in self.root.glob("*/project.json")]
        return sorted(projects, key=lambda p: p["created"])

    def get_project(self, project_id: str) -> dict:
        return _read(self.root / project_id / "project.json")

    def create_project(self, name: str, template: templates.Template, instructions: str | None = None) -> dict:
        project = {
            "schema": SCHEMA,
            "id": uuid.uuid4().hex[:12],
            "name": name.strip() or "Untitled project",
            "template": template.id,
            "instructions": (template.instructions if instructions is None else instructions).strip(),
            "stages": list(template.stages),
            "examples": template.examples.strip(),
            "created": now(),
        }
        _write(self.root / project["id"] / "project.json", project)
        self._copy_template_knowledge(project["id"], template)
        return project

    def update_project(self, project_id: str, **fields) -> dict:
        project = self.get_project(project_id) | fields
        _write(self.root / project_id / "project.json", project)
        return project

    def delete_project(self, project_id: str):
        shutil.rmtree(self.root / project_id)

    def knowledge_dir(self, project_id: str) -> Path:
        return self.root / project_id / "knowledge"

    # ------------------------------------------------------------ chats
    @staticmethod
    def new_chat(project_id: str | None, stage: str) -> dict:
        """A chat lives only in memory until its first message is saved. project_id None: no project."""
        return {
            "id": uuid.uuid4().hex[:12],
            "project_id": project_id,
            "title": "",
            "stage": stage,
            "created": now(),
            "updated": now(),
            "tier": 1,
            "problem": "",
            "problem_sources": [],
            "history": [],
            "messages": [],
        }

    def _chats_dir(self, project_id: str | None) -> Path:
        return self.loose if project_id is None else self.root / project_id / "chats"

    def list_chats(self, project_id: str | None) -> list[dict]:
        """Most recently updated first. project_id None: the chats without a project."""
        chats = [_read(p) for p in self._chats_dir(project_id).glob("*.json")]
        return sorted(chats, key=lambda c: c["updated"], reverse=True)

    def list_all_chats(self) -> list[dict]:
        """Chats of every project and without a project, most recently updated first."""
        paths = [*self.root.glob("*/chats/*.json"), *self.loose.glob("*.json")]
        return sorted((_read(p) for p in paths), key=lambda c: c["updated"], reverse=True)

    def load_chat(self, project_id: str | None, chat_id: str) -> dict:
        return _read(self._chats_dir(project_id) / f"{chat_id}.json")

    def save_chat(self, chat: dict):
        chat["updated"] = now()
        _write(self._chats_dir(chat["project_id"]) / f"{chat['id']}.json", chat)

    def delete_chat(self, project_id: str | None, chat_id: str):
        (self._chats_dir(project_id) / f"{chat_id}.json").unlink(missing_ok=True)

    # ------------------------------------------------------------ internals
    @staticmethod
    def _default_template() -> templates.Template:
        try:
            return templates.get_template(DEFAULT_TEMPLATE)
        except KeyError:
            return templates.BLANK

    def _copy_template_knowledge(self, project_id: str, template: templates.Template):
        source = template.knowledge_dir
        if source and source.exists():
            shutil.copytree(source, self.knowledge_dir(project_id), dirs_exist_ok=True)

    def _migrate(self):
        """Schema 1 projects come from the AI CUP-only version: give them the AI CUP template's setup."""
        for path in self.root.glob("*/project.json"):
            project = _read(path)
            if project.get("schema", 1) >= SCHEMA:
                continue
            template = self._default_template()
            extra = project.get("instructions", "").strip()
            project |= {
                "schema": SCHEMA,
                "template": template.id,
                "instructions": "\n\n".join(t for t in (template.instructions, extra) if t),
                "stages": list(template.stages),
                "examples": template.examples.strip(),
            }
            _write(path, project)
            self._copy_template_knowledge(project["id"], template)
