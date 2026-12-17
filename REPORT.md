# Stage 1 Build Report — Guided AI Tutor, tested on AI CUP 2026 (DRAFT)

> Draft: review and rewrite in your own words, add screenshots and the demo video link.

**Demo video:** _TODO: link_
**Model:** qwen3.5:9b (Q4_K_M) via Ollama, thinking disabled (`think: false`) · **UI:** Streamlit

## 0. Design overview

The tutor is generic: the guiding behaviour (rules, hint tiers, output check, logs) is the same for every subject,
and the subject comes from a **project** (instructions, work stages, example dialogues, documents), like Claude projects.
AI CUP 2026 is a **template** (`templates/aicup2026/`): its documents, stages (task, data, modeling, submission, review),
example dialogues and benchmark questions. The AI TA was tuned and benchmarked on this template; a blank project gives
the same guided tutor for any other course.

## 1. Prompt and example design, and the reasons behind it (3 pts)

- **Prompt layers** (`tutor/prompts.py`): fixed guiding rules, then the project instructions (for AI CUP: the task in
  4 lines (modalities, labels, score formula) and the rule that predictions must come from the student's own model),
  then the example dialogues, then the current stage and tier. A turn with poor retrieval still stays on the subject.
- **Seven explicit rules.** Ask for the student's idea first, one hint per reply at the given tier, never a complete solution,
  facts only from retrieved documents with `[id]` citations, rules questions answered directly
  (guiding is for problem solving, not for hiding the rules), end with a question, reply in the student's language.
- **Four example dialogues** (`templates/aicup2026/examples.md`; generic ones for blank projects), one per behaviour: tier 1 (student asks for code → direction), tier 2 (student states
  an idea → one concrete technique), tier 3 (short example, 2 lines of code), and a rules question answered directly.
- **Why examples on a different topic (IR hotspot normalisation)?** In the first version, the examples were about crack class
  imbalance, the same topic as benchmark question Q05: Qwen copied the example almost word for word and cited a
  passage that had not been retrieved. Moving the examples to another topic removed the copying.
- **Tier instructions are appended by code** (`build_system_prompt(tier, stage, instructions, examples)`), so the prompt
  always states exactly one tier and the current stage.

## 2. RAG data, chunking and retrieval (3 pts)

- **Data** (`templates/aicup2026/knowledge/`, copied into each AI CUP project). The official evaluation kit README (58 KB, Traditional Chinese), the official dataset supplement, and an
  English summary I wrote from them, with training-set statistics computed from the labels
  (1,046 EO / 1,046 IR images; 352 crack and 444 hotspot polygons vs ~56k solar_panel; 12 flight groups).
- **Why an English summary?** Most questions are in English but the official documents are in Chinese; TF-IDF only
  matches shared character n-grams, so an English question cannot retrieve a Chinese passage. The summary
  keeps the Chinese key terms in brackets so that Chinese questions still match it.
- **Chunking.** One chunk per Markdown heading section, keeping the heading path (e.g. `5. 定位分數 F1_TIoU > 小算例`).
  Sections longer than 1,200 characters are split on blank lines with a one-paragraph overlap. `#` lines inside
  code blocks are not treated as headings. 66 chunks in total.
- **Retrieval.** `TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)` over `heading + text`,
  cosine similarity, top-k = 4, minimum score 0.05. Character n-grams work for Chinese (no spaces) and English.
  For follow-up turns, the query is the first question of the problem plus the new message, so that "I'm still stuck"
  still retrieves the right passages. Each project has its own index, cached and rebuilt when a document changes.
- **Any project can add documents** (Markdown, text, PDF). PDFs are converted once at upload, one `## Page N` section
  per page, so the same chunker handles them. File names are reduced to safe characters because they become citation ids.
- **Citations are checked**: a reply citing a passage that was not retrieved (in this turn or earlier for the same problem) is blocked.

## 3. How the tiered hints and the output check work (2 pts)

- **Tiers (code + prompt).** Each chat stores its tier (starts at 1). *More hints* sends "I'm still stuck…" at tier + 1
  (disabled at tier 3); *New question* resets the tier, the model history and the problem anchor, and logs a
  `new_question` event. Each tier adds its own fixed instruction to the system prompt.
- **Output check (code).** Runs on the full reply before anything is shown (the reply is generated into a buffer;
  the UI only shows a token counter). Rules: code lines in fenced blocks > tier limit (0 / 3 / 10); a complete
  `def` or `class` with a body, fenced or not; citations of passages that were not retrieved. When blocked, the draft
  and a redo instruction ("blocked because …, rewrite as a tier-N hint") are sent back to Qwen, up to 2 times;
  if it still fails, code blocks and definitions are removed. Every draft, the reasons it was blocked and whether
  the reply was redacted are saved in the log.
- **Log.** One JSONL file per chat (`logs/<project>/chat_<id>.jsonl`), opened only in append mode. Each record has time, AI CUP stage, tier, idea,
  question, reply, model settings, sources and the output-check result, plus `prev_hash`/`hash` (SHA-256): editing,
  deleting or reordering a line breaks the chain (`python -m tutor.logbook verify`, also shown in the sidebar).
  Deleting a chat or a project in the UI removes its chat file but never its log.
- **Stages.** The AI CUP template uses the five stages of the assignment (task, data, modeling, submission, review),
  each with a goal (e.g. Data: "EO and IR images, polygon labels, class balance, train/validation split"). The stage
  is chosen per chat, saved in every log record, and its goal is added to the system prompt so hints fit the stage.
- **Own idea, enforced by code.** The question box and the "More hints" button stay disabled until the student writes
  their idea or what they tried, so every logged request has a `student_idea`.
- **Stage progress.** The project page counts, from the hash-chained logs, the stages covered, the requests with an
  idea and the questions per stage, holds the 150–200 word reflection of each stage, and exports a Markdown
  worksheet (every logged question, idea and reply per stage, with log file and record number) for the Stage 2 report.

## 4. Problems met and how they were solved (2 pts)

| Problem | Solution |
|---|---|
| Starter app crashed: `path.existsa()` typo, and `st.write()` received a generator instead of the text | Rewrote the app into modules; replies are collected into a string |
| Streaming the reply contradicts the output check (the student would see the code before it is blocked) | Generate into a buffer, show a progress counter, display only after the check |
| English questions retrieved nothing from the Chinese official documents | English summary with Chinese key terms; heading paths indexed with the text |
| Qwen copied a few-shot example verbatim and cited a passage that was not retrieved | Examples moved to a different topic; citation check in code |
| A question in English about "Traditional Chinese reasons" was answered in Chinese | Stronger rule: reply in the language of the question even if the documents are Chinese |
| The citation check blocked a valid citation from the previous turn of the same problem (found in a real session) | Passages retrieved earlier for the same problem are also allowed |
| qwen3.5 "thinks" before answering (slow) | Detect the `thinking` capability with `/api/show` and send `think: false` |
| After making the prompt generic, English questions about AI CUP were answered in Chinese again (benchmark Q01, Q02) | The reply language is now decided by code (CJK characters in the question or not) and stated right before the question |
| Students forgot to state their idea, and "More hints" was sent without any (no own thinking in the log) | The idea is required by code before every request, "More hints" included |
| Chats of different topics were mixed in one session | Projects and persistent chats, each with its own stage, tier and history |
| The tutor only worked for AI CUP | Generic guiding rules; AI CUP moved to a template; per-project documents and settings |
| Qwen sometimes misquotes a number from a retrieved passage (Q01: "2–10 vertices" instead of 2–100) | Not solved: retrieval gives the right passage but the small model copies it imperfectly; to discuss in the Stage 2 analysis |
| Tier 1 replies sometimes still name a concrete technique | Not fully solved by the prompt; a possible improvement is a content-aware check (2nd model call) |

## 5. Benchmark (for the comparison with GPT / Claude)

`templates/aicup2026/benchmark.json` holds 10 questions (2 per AI CUP stage). `benchmark.py` runs them through the same
pipeline and writes a comparison sheet in `benchmark/results/` with empty GPT / Claude sections and a 4-dimension score table.
