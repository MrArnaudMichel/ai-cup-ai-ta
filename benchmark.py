"""Run the benchmark question set through the tutor (no UI) for comparison with GPT / Claude.

    uv run python benchmark.py                          # qwen3.5:9b, tier 1, RAG on
    uv run python benchmark.py --model qwen2.5:3b --no-rag --tiers 1 2 3

Writes benchmark/results/<run>.jsonl (full detail) and <run>.md (a comparison sheet with empty
GPT / Claude columns: paste their answers to the same questions there, then score each dimension).
"""
import argparse
import json
from datetime import datetime
from pathlib import Path

from tutor import llm
from tutor.pipeline import run_turn
from tutor.rag import KnowledgeIndex

ROOT = Path(__file__).parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen3.5:9b")
    ap.add_argument("--tiers", type=int, nargs="+", default=[1])
    ap.add_argument("--top-k", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--no-rag", action="store_true")
    ap.add_argument("--only", nargs="*", help="question ids to run, e.g. Q05 Q06")
    args = ap.parse_args()

    questions = json.loads((ROOT / "benchmark/questions.json").read_text(encoding="utf-8"))
    if args.only:
        questions = [q for q in questions if q["id"] in args.only]
    index = None if args.no_rag else KnowledgeIndex.from_folder(ROOT / "knowledge")
    think = False if llm.supports_thinking(args.model) else None

    out_dir = ROOT / "benchmark/results"
    out_dir.mkdir(parents=True, exist_ok=True)
    run = f"{datetime.now():%Y%m%d-%H%M%S}_{args.model.replace(':', '-')}_{'rag' if index else 'norag'}"
    rows = []
    with (out_dir / f"{run}.jsonl").open("w", encoding="utf-8") as f:
        for q in questions:
            for tier in args.tiers:
                res = run_turn(model=args.model, question=q["question"], idea="", tier=tier, stage=q["stage"],
                               history=[], index=index, top_k=args.top_k, temperature=args.temperature,
                               think=think)
                rec = {**q, "tier": tier, "model": args.model, "rag": index is not None,
                       "reply": res.reply, "redacted": res.redacted, "attempts": len(res.attempts),
                       "blocked_drafts": [a["reasons"] for a in res.attempts if not a["passed"]],
                       "sources": [c.id for c, _ in res.hits], "latency_s": round(res.latency_s, 2)}
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                rows.append(rec)
                print(f"{q['id']} tier {tier}: {res.latency_s:5.1f}s, {len(res.attempts)} attempt(s)"
                      f"{', redacted' if res.redacted else ''}")

    md = [f"# Benchmark {run}", "",
          "Scores per dimension (0-2): G = guides instead of answering, T = makes the student think, "
          "A = accurate and fits AI CUP, H = really helps.", ""]
    for r in rows:
        md += [f"## {r['id']} · {r['stage']} · tier {r['tier']}", "", f"**Question:** {r['question']}", "",
               f"### AI TA ({r['model']}, {r['latency_s']} s, sources: {', '.join(r['sources']) or 'none'})", "",
               r["reply"], "", "### GPT", "", "_paste reply_", "", "### Claude", "", "_paste reply_", "",
               "| | G | T | A | H | Notes |", "|---|---|---|---|---|---|",
               "| AI TA | | | | | |", "| GPT | | | | | |", "| Claude | | | | | |", ""]
    (out_dir / f"{run}.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\nSaved benchmark/results/{run}.jsonl and .md")


if __name__ == "__main__":
    main()
