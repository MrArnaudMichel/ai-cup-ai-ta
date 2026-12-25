# Guided AI tutor

A local AI teaching assistant that **guides students to the answer instead of handing it over**.
It runs on your machine with [Ollama](https://ollama.com) (Qwen by default), works for any course or project,
and was built and benchmarked on **AI CUP 2026** (solar panel defect detection and root-cause analysis).

```
question ─► RAG on the project's documents ─► hint tier ─► local model + prompt ─► output check ─► reply + log
```

## Features

| | |
|---|---|
| **Projects** | Like Claude projects: each one has its instructions, work stages, example dialogues, documents and chats. Start blank or from a template; delete one from its settings (its logs are kept). A chat can also have no project: a general tutor without documents. |
| **RAG** | Add Markdown, text or PDF documents to a project; answers cite the passages they use, e.g. `[course_rules#3]`. |
| **Tiered hints** | *More hints* goes from a direction (tier 1, no specifics) to a specific hint (tier 2, one concrete technique, no code) to a short example of ≤ 10 lines (tier 3); *New question* resets. The tier moves **one step at a time**; in **Debug mode** (sidebar, on by default while testing, `TUTOR_DEBUG=0` starts it off) it can be picked directly at the top of the chat. The **Tiered hints** toggle switches the system off: plain, complete answers (explanations, code), with only the citation check. |
| **Output check** | Every reply is checked before display: too many code lines for the tier, a complete function or class, a copy of an earlier hint, or a citation of a passage that was not retrieved → the model must answer again as a hint (2 retries), then the code is removed. |
| **Logs** | One append-only JSONL log per chat with time, project, tier, debug mode, idea, question, reply, sources and check results; a SHA-256 hash chain makes any edit detectable. |
| **Benchmark** | Runs a template's question set and writes a sheet to compare with GPT / Claude. |

## Quick start

```bash
ollama pull qwen3.5:9b        # or a smaller model: qwen2.5:3b, qwen2.5:1.5b
uv sync                       # or: python -m pip install -r requirements.txt
uv run streamlit run app.py   # http://localhost:8501
```

The first launch creates an **AI CUP 2026** project with the official documents. Use **New project → Blank** for any
other course or project.

## Using it

The interface follows Claude's:

- **Sidebar**: *New chat*, then **Projects** and **Chats** as collapsible lists (chevron) that scroll inside their
  section so the sidebar fits the window, links to the full pages, and the model settings at the bottom.
- **Projects** page: one card per project. Open a card to see its chats and, on the right, its instructions, documents
  and stages (**Edit** changes them). Type in the box at the bottom to start a chat in that project.
- **Chat** page: *New chat* is just a chat, without a project. To chat inside a project, open the project and use its
  *New chat* button or its input box; the breadcrumb then shows *Project / Chat*. There is no stage picker: the tutor is meant for any project.
  Write **your idea first** in the bar above the input, then ask. Still stuck? **More hints** (one tier at a time).
  Under each reply: tier, model, latency, output-check result and sources. **Log** verifies and downloads the chat's log.

Verify a log from the command line:

```bash
uv run python -m tutor.logbook verify logs/<project>/chat_<id>.jsonl
```

## Templates

A template is a folder in `templates/` that new projects can start from:

```
templates/<id>/template.json   name, description, instructions, stages
templates/<id>/examples.md     example dialogues for the system prompt (optional)
templates/<id>/knowledge/      documents copied into each new project (optional)
templates/<id>/benchmark.json  questions for benchmark.py (optional)
```

`templates/aicup2026/` is the AI CUP 2026 template: an English summary of the task, data, labels, metric, rules and
methods (written from the official documents and the training-set statistics), the official evaluation-kit README and
dataset supplement, four guiding example dialogues and 10 benchmark questions (2 per stage).

## Benchmark

```bash
uv run python benchmark.py                          # AI CUP 2026, tier 1, RAG on
uv run python benchmark.py --no-rag                 # ablation without RAG
uv run python benchmark.py --tiers 1 2 3 --only Q05 Q06
```

Results go to `benchmark/results/<run>.jsonl` and `<run>.md`. The `.md` sheet has empty GPT / Claude sections and a
4-dimension score table (guidance, own thinking, accuracy, real help).

`compare.py` asks the AI TA and Claude Haiku (through the `claude` CLI) the same questions (11 prepared from a finished AI CUP entry, and 10 of the student's own),
at temperature 0.1. Questions and hash-chained logs are in `benchmark/stage2/`; the analysis is Stage 2 of the report (`report/report.tex`):

```bash
uv run python compare.py --run tutor_v3             # a new AI TA run; finished questions are skipped on a rerun
uv run python compare.py --questions questions_own --run tutor_own --haiku-run haiku_own  # the student's own questions
uv run python compare.py --only tutor --num-gpu 1   # when another program uses the GPU
```

## Project layout

```
app.py              Streamlit entry point: navigation, sidebar, then the current page
app_pages/          chat, chats, projects, project
ui/                 state and navigation, sidebar, dialogs, chat rendering and turns
tutor/              everything that does not need Streamlit
  pipeline.py         one turn: RAG → prompt → model → output check → redo
  prompts.py          guiding rules, default example dialogues, tier instructions
  rag.py              Markdown-aware chunking and TF-IDF retrieval
  guard.py            output check
  knowledge.py        project documents (PDF → Markdown at upload)
  store.py            projects and chats (JSON files)
  templates.py        project templates
  logbook.py          append-only hash-chained logs
  llm.py, config.py   Ollama client; paths, URLs, debug default (env: TUTOR_DATA_DIR, TUTOR_LOG_DIR, OLLAMA_HOST, TUTOR_DEBUG)
templates/          project templates (AI CUP 2026)
benchmark.py        benchmark runner
compare.py          AI TA and Claude Haiku on the same questions
tests/              unit tests and UI tests (AppTest, fake model: no Ollama needed)
data/               your projects and chats (git-ignored)
logs/               conversation logs
report/             report (LaTeX: latexmk -pdf report.tex) and its figures
DEMO_SCRIPT.md      demo video script
```

## Development

```bash
uv run pytest            # 65 tests, no Ollama needed
uv run ruff check .      # lint
uv run ruff format .     # format
uv run ty check          # types
```
