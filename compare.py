"""Stage 2 comparison: the same real AI CUP questions to the AI TA (Qwen) and to Claude Haiku.

    uv run python compare.py                         # temperature 0.1, questions of benchmark/stage2/questions.json
    uv run python compare.py --num-gpu 8             # only 8 layers on the GPU, when another job uses it

Both get the same question and the same student idea. Questions marked "hints" continue with two "More hints" turns.
The AI TA goes through the real pipeline (RAG, tier, output check). Haiku runs in the claude CLI with no tools, no
documents and a one-line system prompt. This is an automated replay: records carry mode=automated_benchmark and go to
benchmark/stage2/, not to logs/, which holds the student's own chats. Finished questions are skipped on a rerun.
"""

import argparse
import functools
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from tutor import config, llm, templates
from tutor.logbook import Logbook, read
from tutor.pipeline import ModelSettings, run_turn
from tutor.prompts import MORE_HINT_MESSAGE
from tutor.rag import KnowledgeIndex

OUT = config.ROOT / "benchmark" / "stage2"
HAIKU = "claude-haiku-5-5"
HAIKU_SYSTEM = "You are a helpful assistant."
MODE = "automated_benchmark"


def free_memory_mb() -> tuple[int, int]:
    """(RAM available, GPU memory free), to stay out of the way of other programs."""
    ram = int(re.findall(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[0]) // 1024
    cmd = ["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"]
    return ram, int(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.split()[0])


def asked(q: dict) -> str:
    """The question, after its line of context when it was first asked in the middle of a long session."""
    return f"[{q['context']}]\n{q['question']}" if q.get("context") else q["question"]


def student_message(q: dict) -> str:
    return asked(q) if q["idea"] == "(not stated)" else f"{asked(q)}\n\nMy idea: {q['idea']}"


def ask_haiku(message: str, session: str | None, cwd: str) -> dict:
    cmd = ["claude", "-p", message, "--model", HAIKU, "--tools", "", "--safe-mode", "--output-format", "json"]
    cmd += ["--system-prompt", HAIKU_SYSTEM] + (["--resume", session] if session else [])
    start = time.perf_counter()
    out = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, timeout=300, stdin=subprocess.DEVNULL)
    data = json.loads(out.stdout)
    if data.get("is_error"):
        raise RuntimeError(data.get("result"))
    return {"reply": data["result"], "session": data["session_id"], "latency_s": round(time.perf_counter() - start, 2)}


def run_haiku(questions: list[dict], log: Logbook, cwd: str):
    for q in questions:
        session = None
        for turn, text in enumerate([student_message(q)] + [MORE_HINT_MESSAGE] * (2 if q["hints"] else 0), start=1):
            res = ask_haiku(text, session, cwd)
            session = res["session"]
            log.append(
                "turn",
                mode=MODE,
                id=q["id"],
                stage=q["stage"],
                turn=turn,
                message=text,
                reply=res["reply"],
                model=HAIKU,
                temperature="CLI default",
                latency_s=res["latency_s"],
            )
            print(f"haiku {q['id']} turn {turn}: {res['latency_s']:.1f} s", flush=True)


def run_tutor(questions: list[dict], log: Logbook, settings: ModelSettings, min_ram: int, min_gpu: int):
    template = templates.get_template("aicup2026")
    index = KnowledgeIndex.from_folder(template.knowledge_dir) if template.knowledge_dir else None
    for q in questions:
        history, known = [], []
        for tier in (1, 2, 3) if q["hints"] else (1,):
            ram, gpu = free_memory_mb()
            if ram < min_ram or gpu < min_gpu:
                sys.exit(f"stopped before {q['id']}: {ram} MB RAM, {gpu} MB GPU left. Run again to continue.")
            text = asked(q) if tier == 1 else MORE_HINT_MESSAGE
            idea = q["idea"] if tier == 1 and q["idea"] != "(not stated)" else ""
            res = run_turn(
                text,
                settings=settings,
                tier=tier,
                stage=q["stage"],
                index=index,
                idea=idea,
                history=history,
                instructions=template.instructions,
                examples=template.examples,
                rag_query=text if tier == 1 else f"{asked(q)}\n{text}",  # as in ui/chat.py
                known_ids=known,
            )
            known += [c.id for c, _ in res.hits if c.id not in known]
            history += [
                {"role": "user", "content": f"{text}\n(My idea: {idea})" if idea else text},
                {"role": "assistant", "content": res.reply},
            ]
            log.append(
                "turn",
                mode=MODE,
                id=q["id"],
                stage=q["stage"],
                turn=tier,
                tier=tier,
                student_idea=idea,
                idea_source=q["idea_source"],
                message=text,
                reply=res.reply,
                model=settings.model,
                temperature=settings.temperature,
                top_k=settings.top_k,
                sources=[{"id": c.id, "score": round(s, 4)} for c, s in res.hits],
                output_check={"attempts": res.attempts, "redacted": res.redacted},
                latency_s=round(res.latency_s, 2),
            )
            print(f"tutor {q['id']} tier {tier}: {res.latency_s:.1f} s, {len(res.attempts)} draft(s)", flush=True)


def complete_turns(records: list[dict], question_id: str, n: int) -> list[dict]:
    """The n turns of the last uninterrupted attempt at a question, or [] (stopped attempts stay in the log)."""
    turns = [r for r in records if r["id"] == question_id][-n:]
    return turns if [r["turn"] for r in turns] == list(range(1, n + 1)) else []


def remaining(questions: list[dict], log: Logbook) -> list[dict]:
    records = read(log.path) if log.path.exists() else []
    return [q for q in questions if not complete_turns(records, q["id"], 3 if q["hints"] else 1)]


def write_sheet(questions: list[dict], runs: list[str], haiku: str, path: Path) -> Path:
    """Every question with the full replies of the AI TA runs and of Haiku, side by side with the known outcome."""
    lines = [
        "# Full replies: AI TA (Qwen) and Claude Haiku",
        "",
        "Automated replay, see report/report.pdf (Stage 2).",
        "",
    ]
    for q in questions:
        lines += [f"## {q['id']} · {q['stage']}", "", f"**Question:** {asked(q)}", ""]
        lines += [f"**Student idea** ({q['idea_source']}): {q['idea']}", ""]
        lines += [f"**What is known:** {q['reference']}", ""]
        for run in [*runs, haiku]:
            for r in complete_turns(read(OUT / f"chat_{run}.jsonl"), q["id"], 3 if q["hints"] else 1):
                level = f"tier {r['tier']}" if "tier" in r else f"turn {r['turn']}"
                size = f"{len(r['reply'].split())} words · {r['latency_s']} s"
                head = f"<details><summary>{run} · {level} · {size}</summary>"
                lines += [head, "", r["reply"], "", "</details>", ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default=config.DEFAULT_MODEL)
    ap.add_argument("--temperature", type=float, default=0.1)
    ap.add_argument("--num-gpu", type=int, help="model layers on the GPU (default: chosen by Ollama)")
    ap.add_argument("--min-ram", type=int, default=1200, help="stop when less RAM (MB) is available")
    ap.add_argument("--min-gpu", type=int, default=0, help="stop when less GPU memory (MB) is free")
    ap.add_argument("--questions", default="questions", help="question file in benchmark/stage2, without .json")
    ap.add_argument("--haiku-run", default="haiku", help="log name of the Haiku run")
    ap.add_argument("--run", default="tutor", help="log name of the AI TA run, e.g. tutor_v2 after a change")
    ap.add_argument("--only", choices=["haiku", "tutor"])
    ap.add_argument("--sheet", nargs="+", metavar="RUN", help="only write REPLIES.md from these AI TA runs")
    args = ap.parse_args()
    questions = json.loads((OUT / f"{args.questions}.json").read_text(encoding="utf-8"))
    if args.sheet:
        name = args.questions.replace("questions", "REPLIES").upper()
        print(write_sheet(questions, args.sheet, args.haiku_run, OUT / f"{name}.md"))
        return

    if args.only != "tutor":
        log = Logbook(OUT, args.haiku_run)
        with tempfile.TemporaryDirectory() as neutral:  # no project files around the CLI
            run_haiku(remaining(questions, log), log, neutral)
    if args.only != "haiku":
        if args.num_gpu is not None:
            llm.chat = functools.partial(llm.chat, num_gpu=args.num_gpu)
        settings = ModelSettings(
            model=args.model,
            temperature=args.temperature,
            think=False if llm.supports_thinking(args.model) else None,
        )
        log = Logbook(OUT, args.run)
        run_tutor(remaining(questions, log), log, settings, args.min_ram, args.min_gpu)


if __name__ == "__main__":
    main()
