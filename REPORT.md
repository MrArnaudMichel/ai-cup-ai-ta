# Stage 1 Build Report — AI CUP 2026 Guided Tutor (DRAFT)

> Draft: review and rewrite in your own words, add screenshots and the demo video link.

**Demo video:** _TODO: link_
**Model:** qwen3.5:9b (Q4_K_M) via Ollama, thinking disabled (`think: false`) · **UI:** Streamlit

## 1. Prompt and example design, and the reasons behind it (3 pts)

- **Role and goal.** The prompt describes the AI CUP task in 4 lines (modalities, labels, score formula),
  so even a turn with poor retrieval keeps the model on the AI CUP and not on general ML.
- **Eight explicit rules.** Ask for the student's idea first, one hint per reply at the given tier, never a complete solution,
  facts only from retrieved documents with `[id]` citations, rules questions answered directly
  (guiding is for problem solving, not for hiding the rules), no manual labelling, end with a question, reply in the student's language.
- **Four example dialogues**, one per behaviour: tier 1 (student asks for code → direction), tier 2 (student states
  an idea → one concrete technique), tier 3 (short example, 2 lines of code), and a rules question answered directly.
- **Why examples on a different topic (IR hotspot normalisation)?** In the first version, the examples were about crack class
  imbalance, the same topic as benchmark question Q05: Qwen copied the example almost word for word and cited a
  passage that had not been retrieved. Moving the examples to another topic removed the copying.
- **Tier instructions are appended by code** (`build_system_prompt(tier, stage)`), so the prompt always states
  exactly one tier and the current AI CUP stage.

## 2. RAG data, chunking and retrieval (3 pts)

- **Data.** The official evaluation kit README (58 KB, Traditional Chinese), the official dataset supplement, and an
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
  still retrieves the right passages. The index is cached and rebuilt when a knowledge file changes.
- **Citations are checked**: a reply citing a passage that was not retrieved (in this turn or earlier for the same problem) is blocked.

## 3. How the tiered hints and the output check work (2 pts)

- **Tiers (code + prompt).** `st.session_state.tier` starts at 1. *More hints* sends "I'm still stuck…" at tier + 1
  (disabled at tier 3); *New question* resets the tier, the model history and the problem anchor, and logs a
  `new_question` event. Each tier adds its own fixed instruction to the system prompt.
- **Output check (code).** Runs on the full reply before anything is shown (the reply is generated into a buffer;
  the UI only shows a token counter). Rules: code lines in fenced blocks > tier limit (0 / 3 / 10); a complete
  `def` or `class` with a body, fenced or not; citations of passages that were not retrieved. When blocked, the draft
  and a redo instruction ("blocked because …, rewrite as a tier-N hint") are sent back to Qwen, up to 2 times;
  if it still fails, code blocks and definitions are removed. Every draft, the reasons it was blocked and whether
  the reply was redacted are saved in the log.
- **Log.** One JSONL file per session, opened only in append mode. Each record has time, AI CUP stage, tier, idea,
  question, reply, model settings, sources and the output-check result, plus `prev_hash`/`hash` (SHA-256): editing,
  deleting or reordering a line breaks the chain (`python -m tutor.logbook verify`, also shown in the sidebar).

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
| Tier 1 replies sometimes still name a concrete technique | Not fully solved by the prompt; a possible improvement is a content-aware check (2nd model call) |

## 5. Benchmark (for the comparison with GPT / Claude)

`benchmark/questions.json` holds 10 questions (2 per AI CUP stage). `benchmark.py` runs them through the same
pipeline and writes a comparison sheet in `benchmark/results/` with empty GPT / Claude sections and a 4-dimension score table.
