"""Run a template's benchmark questions through the tutor (no UI), for comparison with GPT / Claude.

    uv run python benchmark.py                                  # AI CUP 2026, qwen3.5:9b, tier 1, RAG on
    uv run python benchmark.py --no-rag                         # ablation without RAG
    uv run python benchmark.py --model qwen2.5:3b --tiers 1 2 3 --only Q05 Q06

Writes benchmark/results/<run>.jsonl (full detail) and <run>.md: a comparison sheet with empty GPT / Claude
sections to paste their answers to the same questions, and a 4-dimension score table.
"""

import argparse
import json
from datetime import datetime

from tutor import config, llm, templates
from tutor.pipeline import ModelSettings, run_turn
from tutor.rag import KnowledgeIndex

RESULTS_DIR = config.ROOT / "benchmark" / "results"
DIMENSIONS = (
    "G = guides instead of answering, T = makes the student think, A = accurate and fits the task, H = really helps"
)


def comparison_sheet(run: str, rows: list[dict]) -> str:
    lines = [f"# Benchmark {run}", "", f"Score each dimension from 0 to 2: {DIMENSIONS}.", ""]
    for r in rows:
        lines += [
            f"## {r['id']} · {r['stage']} · tier {r['tier']}",
            "",
            f"**Question:** {r['question']}",
            "",
            f"### AI TA ({r['model']}, {r['latency_s']} s, sources: {', '.join(r['sources']) or 'none'})",
            "",
            r["reply"],
            "",
            "### GPT",
            "",
            "_paste reply_",
            "",
            "### Claude",
            "",
            "_paste reply_",
            "",
            "| | G | T | A | H | Notes |",
            "|---|---|---|---|---|---|",
            "| AI TA | | | | | |",
            "| GPT | | | | | |",
            "| Claude | | | | | |",
            "",
        ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--template", default="aicup2026")
    ap.add_argument("--model", default=config.DEFAULT_MODEL)
    ap.add_argument("--tiers", type=int, nargs="+", default=[1], choices=[1, 2, 3])
    ap.add_argument("--top-k", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--no-rag", action="store_true")
    ap.add_argument("--only", nargs="*", help="question ids to run, e.g. Q05 Q06")
    args = ap.parse_args()

    template = templates.get_template(args.template)
    if not template.benchmark_file or not template.benchmark_file.exists():
        raise SystemExit(f"Template {template.id} has no benchmark.json")
    questions = json.loads(template.benchmark_file.read_text(encoding="utf-8"))
    if args.only:
        questions = [q for q in questions if q["id"] in args.only]
    index = None if args.no_rag or not template.knowledge_dir else KnowledgeIndex.from_folder(template.knowledge_dir)
    settings = ModelSettings(
        model=args.model,
        temperature=args.temperature,
        top_k=args.top_k,
        think=False if llm.supports_thinking(args.model) else None,
    )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    run = f"{datetime.now():%Y%m%d-%H%M%S}_{template.id}_{args.model.replace(':', '-')}_{'rag' if index else 'norag'}"
    rows = []
    with (RESULTS_DIR / f"{run}.jsonl").open("w", encoding="utf-8") as f:
        for q in questions:
            for tier in args.tiers:
                res = run_turn(
                    q["question"],
                    settings=settings,
                    tier=tier,
                    stage=q["stage"],
                    stage_goal=template.stage_goals.get(q["stage"], ""),
                    index=index,
                    instructions=template.instructions,
                    examples=template.examples,
                )
                row = {
                    **q,
                    "tier": tier,
                    "model": args.model,
                    "rag": index is not None,
                    "reply": res.reply,
                    "redacted": res.redacted,
                    "attempts": len(res.attempts),
                    "blocked_drafts": [a["reasons"] for a in res.attempts if not a["passed"]],
                    "sources": [c.id for c, _ in res.hits],
                    "latency_s": round(res.latency_s, 2),
                }
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()  # partial results survive an interrupted run
                rows.append(row)
                note = ", redacted" if res.redacted else ""
                print(f"{q['id']} tier {tier}: {res.latency_s:5.1f} s, {len(res.attempts)} attempt(s){note}")

    (RESULTS_DIR / f"{run}.md").write_text(comparison_sheet(run, rows), encoding="utf-8")
    print(f"\nSaved {RESULTS_DIR.relative_to(config.ROOT)}/{run}.jsonl and .md")


if __name__ == "__main__":
    main()
