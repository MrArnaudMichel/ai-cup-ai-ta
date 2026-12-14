# AI CUP 2026 Guided Tutor (AI TA, Stage 1)

A local AI teaching assistant for AI CUP 2026 (solar panel defect detection and root-cause analysis).
It guides the student to the answer instead of handing it over:

```
student question → RAG lookup → hint tier → Qwen + prompt → output check → reply (+ log)
```

| Component | Where | What it does |
|---|---|---|
| System prompt + 4 example dialogues | `tutor/prompts.py` | Guiding role, rules, one example per hint tier and one rules question |
| RAG | `tutor/rag.py`, `knowledge/` | Markdown-aware chunking + character n-gram TF-IDF over the official AI CUP docs |
| Tiered hints | `app.py`, `tutor/prompts.py` | "More hints" button: tier 1 → 2 → 3; "New question" resets; each tier adds its own instruction |
| Output check | `tutor/guard.py`, `tutor/pipeline.py` | Blocks > 10 code lines (tier 1: 0, tier 2: 3), complete `def`/`class`, and citations of passages that were not retrieved; asks Qwen to redo (2×), then redacts |
| Logging | `tutor/logbook.py` | Append-only JSONL per session with time, AI CUP stage, tier, sources, check result; SHA-256 hash chain makes edits detectable |
| Benchmark | `benchmark.py`, `benchmark/questions.json` | 10 AI CUP questions (2 per stage), same wording for the AI TA and GPT / Claude |

## Setup

```bash
ollama pull qwen3.5:9b          # or qwen2.5:3b / 1.5b on small machines
uv sync                         # or: python -m pip install -r requirements.txt
uv run streamlit run app.py     # http://localhost:8501
```

## Projects and chats
Like Claude projects: the sidebar groups chats by **project**. A project has a name and optional **instructions**
(team setup, model, GPU…) added to the tutor's prompt in each of its chats. Each chat keeps its own AI CUP stage,
hint tier and history, and is saved in `data/projects/<project>/chats/` (git-ignored), so it survives restarts.
Use the "…" menu next to the project name to rename or delete a chat. Deleting a chat or a project never touches its log in
`logs/<project>/chat_<id>.jsonl`, which is the graded record.

## Using it
1. Pick the **AI CUP stage** of the chat (task, data, modeling, submission, review): it is saved with every turn.
2. Write **your idea first** (what you think, what you tried), then ask in the chat box.
3. Still stuck? Press **More hints** (tier 1 direction → tier 2 specific hint → tier 3 short example of ≤ 10 lines).
4. **New question** starts a new problem at tier 1.
5. Under each reply: tier, model, latency, output-check result, and the retrieved passages with their scores.
6. The sidebar shows the log file, verifies its hash chain and lets you download it.

Verify a log from the command line:

```bash
uv run python -m tutor.logbook verify logs/session_<id>.jsonl
```

## Knowledge base (`knowledge/`)
- `10_aicup_overview_en.md`: English summary of the task, data, labels, metric, rules, methods and pitfalls, with Chinese key terms (written from the official documents + training-set statistics).
- `20_official_evaluation_kit_zh.md`: the official evaluation kit README (author-kit_1012).
- `21_official_dataset_supplement_zh.md`: the official dataset supplement.

Add any `.md`/`.txt` file to the folder: the index rebuilds automatically.

## Benchmark

```bash
uv run python benchmark.py                       # all 10 questions, tier 1, RAG on
uv run python benchmark.py --no-rag              # ablation without RAG
uv run python benchmark.py --tiers 1 2 3 --only Q05 Q06
```

Results go to `benchmark/results/<run>.jsonl` and `<run>.md`. The `.md` sheet has empty GPT / Claude sections
and a 4-dimension score table (guidance, own thinking, accuracy and AI CUP fit, real help).

## Tests

```bash
uv run pytest -q
```
