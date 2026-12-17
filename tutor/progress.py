"""Stage progress of a project, read from its logs, and a Markdown export for the Stage 2 report.

The homework grades Stage 2 on: the tutor used in all five stages with complete logs, the student's own idea
before every request, one 150-200 word reflection per stage, and 2+ real questions per stage.
These numbers come from the hash-chained logs, so they show what the logs prove, not what the chats claim.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import logbook

MIN_QUESTIONS = 2  # per stage, for the question set
REFLECTION_WORDS = (150, 200)
_WORD_RE = re.compile(r"[㐀-鿿豈-﫿]|[^\s㐀-鿿豈-﫿]+")


def word_count(text: str) -> int:
    """Words for Latin text, one per character for Chinese text."""
    return len(_WORD_RE.findall(text))


@dataclass
class StageStats:
    stage: str
    questions: int = 0  # new problems asked (kind "question")
    requests: int = 0  # every turn: questions, follow-ups and "More hints"
    with_idea: int = 0  # turns where the student stated their own idea
    max_tier: int = 0
    chats: set[str] = field(default_factory=set)
    turns: list[dict] = field(default_factory=list)

    @property
    def covered(self) -> bool:
        return self.requests > 0

    @property
    def enough_questions(self) -> bool:
        return self.questions >= MIN_QUESTIONS


@dataclass
class Progress:
    stages: dict[str, StageStats]
    broken_logs: list[str]  # log files whose hash chain does not verify

    @property
    def covered(self) -> int:
        return sum(s.covered for s in self.stages.values())

    @property
    def requests(self) -> int:
        return sum(s.requests for s in self.stages.values())

    @property
    def with_idea(self) -> int:
        return sum(s.with_idea for s in self.stages.values())


def project_progress(log_folder: Path, stages: list[str]) -> Progress:
    """Every turn of every chat log of the project, grouped by stage (stages no longer in the project included)."""
    result = {s: StageStats(s) for s in stages}
    broken = []
    for path in sorted(log_folder.glob("chat_*.jsonl")):
        ok, _ = logbook.verify(path)
        if not ok:
            broken.append(path.name)
        for rec in logbook.read(path):
            if rec.get("event") != "turn":
                continue
            stats = result.setdefault(rec.get("stage", "?"), StageStats(rec.get("stage", "?")))
            stats.requests += 1
            stats.questions += rec.get("kind") == "question"
            stats.with_idea += bool(rec.get("student_idea", "").strip())
            stats.max_tier = max(stats.max_tier, rec.get("tier", 0))
            stats.chats.add(rec.get("session", ""))
            stats.turns.append(rec)
    for stats in result.values():
        stats.turns.sort(key=lambda r: r["time"])
    return Progress(result, broken)


def export_markdown(project: dict, progress: Progress, reflections: dict[str, str]) -> str:
    """Stage 2 worksheet: a coverage table, then per stage the logged questions, ideas, replies and the reflection."""
    lo, hi = REFLECTION_WORDS
    lines = [
        f"# {project['name']}: stage log and reflections",
        "",
        f"Stages covered: {progress.covered}/{len(project.get('stages') or progress.stages)} · "
        f"requests: {progress.requests} · own idea stated: {progress.with_idea}/{progress.requests}",
        "",
        "| Stage | Questions | Requests | Own idea | Highest tier | Reflection words |",
        "|---|---|---|---|---|---|",
    ]
    for s in progress.stages.values():
        words = word_count(reflections.get(s.stage, ""))
        lines.append(
            f"| {s.stage} | {s.questions} | {s.requests} | {s.with_idea}/{s.requests} | {s.max_tier or '-'} | {words} |"
        )
    if progress.broken_logs:
        lines += ["", "Logs that fail verification: " + ", ".join(progress.broken_logs)]
    for s in progress.stages.values():
        lines += ["", f"## {s.stage}", ""]
        if not s.turns:
            lines.append("_No logged turn at this stage yet._")
        for rec in s.turns:
            lines += [
                f"**{rec['time']} · {rec.get('kind', '')} · tier {rec.get('tier', '')}** (log `chat_{rec['session']}`, "
                f"record {rec['seq']})",
                "",
                f"- Question: {rec.get('question', '')}",
                f"- My idea: {rec.get('student_idea') or '(not stated)'}",
                "- Tutor: " + rec.get("reply", "").replace("\n", "\n  "),
                "",
            ]
        reflection = reflections.get(s.stage, "").strip()
        lines += [
            f"### Reflection ({word_count(reflection)} words, {lo}-{hi} expected)",
            "",
            reflection or "_To write._",
        ]
    return "\n".join(lines) + "\n"
