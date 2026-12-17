"""Project templates: a blank generic tutor, plus one folder per subject under templates/.

templates/<id>/template.json   name, description, instructions, stages, stage_goals
templates/<id>/examples.md     example dialogues for the system prompt (optional)
templates/<id>/knowledge/      documents copied into each new project (optional)
templates/<id>/benchmark.json  benchmark questions for benchmark.py (optional)
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

from . import config, prompts


@dataclass(frozen=True)
class Template:
    id: str
    name: str
    description: str
    instructions: str
    stages: tuple[str, ...]
    stage_goals: dict[str, str] = field(default_factory=dict)
    examples: str = ""
    folder: Path | None = None

    @property
    def knowledge_dir(self) -> Path | None:
        return self.folder / "knowledge" if self.folder else None

    @property
    def benchmark_file(self) -> Path | None:
        return self.folder / "benchmark.json" if self.folder else None


BLANK = Template(
    id="blank",
    name="Blank",
    description="A generic guided tutor: describe your course or project and add your own documents.",
    instructions="",
    stages=tuple(prompts.DEFAULT_STAGES),
    stage_goals=dict(prompts.DEFAULT_STAGE_GOALS),
)


def _load(folder: Path) -> Template:
    meta = json.loads((folder / "template.json").read_text(encoding="utf-8"))
    examples = folder / "examples.md"
    return Template(
        id=folder.name,
        name=meta["name"],
        description=meta.get("description", ""),
        instructions=meta.get("instructions", ""),
        stages=tuple(meta.get("stages") or prompts.DEFAULT_STAGES),
        stage_goals=meta.get("stage_goals") or ({} if meta.get("stages") else dict(prompts.DEFAULT_STAGE_GOALS)),
        examples=examples.read_text(encoding="utf-8") if examples.exists() else "",
        folder=folder,
    )


def list_templates() -> list[Template]:
    folders = sorted(p.parent for p in config.TEMPLATES_DIR.glob("*/template.json"))
    return [BLANK, *(_load(f) for f in folders)]


def get_template(template_id: str) -> Template:
    for template in list_templates():
        if template.id == template_id:
            return template
    raise KeyError(f"Unknown template: {template_id}")
