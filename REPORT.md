# Report — Guided AI Tutor on AI CUP 2026: Stage 1 build and Stage 2 comparison (DRAFT)

> Draft: review and rewrite in your own words, add screenshots, the demo video link and the five reflections (section 10).
> Stage 2 (sections 6–9) was written by Claude Code from the logs: check the scores against the full replies.

**Demo video:** _TODO: link_
**Model:** qwen3.5:9b (Q4_K_M) via Ollama, thinking disabled (`think: false`) · **UI:** Streamlit

# Stage 1: build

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
  `new_question` event. Each tier adds its own fixed instruction to the system prompt, worded as in the assignment:
  tier 1 *Direction* ("only give a direction": where to look, no specifics, no code), tier 2 *Specific hint* (one
  concrete technique to try, no code), tier 3 *Short example* (a few lines of code, 10 at most, never the whole
  solution). The chat shows the three tiers, with the current one highlighted.
- **Output check (code).** Runs on the full reply. The reply streams token by token, but in tiered mode code blocks
  and function or class definitions stay hidden ("code, shown once the output check has passed") until it passes;
  a blocked draft is cleared and the rewrite streams again. Rules: code lines in fenced blocks > tier limit (0 / 0 / 10); a complete
  `def` or `class` with a body, fenced or not, with a signature on one or several lines; more than 10 lines of code outside a code block;
  a hint that copies an earlier one (80% of the words, in order); citations of passages that were not retrieved. When blocked, the draft
  and a redo instruction ("blocked because …, rewrite as a tier-N hint") are sent back to Qwen, up to 2 times;
  if it still fails, code blocks and definitions are removed. Every draft, the reasons it was blocked and whether
  the reply was redacted are saved in the log.
- **The tier is stated twice**: in the system prompt and again right before the question, because the 9B model follows
  the last lines better.
- **Log.** One JSONL file per chat (`logs/<project>/chat_<id>.jsonl`), opened only in append mode. Each record has time, AI CUP stage (chosen in the
  chat; a change is logged too), tier, idea,
  question, reply, model settings, sources and the output-check result, plus `prev_hash`/`hash` (SHA-256): editing,
  deleting or reordering a line breaks the chain (`python -m tutor.logbook verify`, also shown in the chat's *Log* menu).
  Deleting a chat or a project in the UI removes its chat file but never its log.

## 4. Problems met and how they were solved (2 pts)

| Problem | Solution |
|---|---|
| Starter app crashed: `path.existsa()` typo, and `st.write()` received a generator instead of the text | Rewrote the app into modules; replies are collected into a string |
| Streaming the reply contradicts the output check (the student would see the code before it is blocked) | First: display only after the check. Now: prose streams, code stays hidden until the check has passed |
| English questions retrieved nothing from the Chinese official documents | English summary with Chinese key terms; heading paths indexed with the text |
| Qwen copied a few-shot example verbatim and cited a passage that was not retrieved | Examples moved to a different topic; citation check in code |
| A question in English about "Traditional Chinese reasons" was answered in Chinese | Stronger rule: reply in the language of the question even if the documents are Chinese |
| The citation check blocked a valid citation from the previous turn of the same problem (found in a real session) | Passages retrieved earlier for the same problem are also allowed |
| qwen3.5 "thinks" before answering (slow) | Detect the `thinking` capability with `/api/show` and send `think: false` |
| After making the prompt generic, English questions about AI CUP were answered in Chinese again (benchmark Q01, Q02) | The reply language is now decided by code (CJK characters in the question or not) and stated right before the question |
| With RAG off, or for a general question, replies began with "Since no project documents were retrieved…" | The document rule depends on the case, decided by code: nothing said when RAG is off; with no match, say so only for project-specific facts, otherwise just answer; retrieved passages used only if relevant |
| Chats of different topics were mixed in one session | Projects and persistent chats, each with its own stage, tier and history |
| The tutor only worked for AI CUP | Generic guiding rules; AI CUP moved to a template; per-project documents and settings |
| Qwen sometimes misquotes a number from a retrieved passage (Q01: "2–10 vertices" instead of 2–100) | Not solved: retrieval gives the right passage but the small model copies it imperfectly; to discuss in the Stage 2 analysis |
| The stage selector had been removed from the chat, so every project turn was logged as stage 1 | Selector back next to the hint tier, with a test on the logged stages |
| A function with its signature on several lines, or long code without a code block, passed the output check | Signatures are joined before the test; clear code lines outside code blocks count towards the 10-line limit |
| At temperature 0.1, "More hints" gave the same text again (4 of 5 tier-3 replies were copies of tier 2) | Tier instruction repeated next to the question, and a reply that copies an earlier hint is blocked and redone. Results before and after: section 8 |
| French questions are answered in English (8 of 8 in set A, section 7) | Not solved: `reply_language` only separates Chinese from the rest, although rule 7 asks for the student's language |
| Tier 1 replies sometimes still name a concrete technique | Not fully solved by the prompt; a possible improvement is a content-aware check (2nd model call) |

## 5. Benchmark (for the comparison with GPT / Claude)

`templates/aicup2026/benchmark.json` holds 10 questions (2 per AI CUP stage). `benchmark.py` runs them through the same
pipeline and writes a comparison sheet in `benchmark/results/` with empty GPT / Claude sections and a 4-dimension score table.

`compare.py` then ran 11 questions from the finished AI CUP entry through the AI TA (temperature 0.1) and Claude Haiku. Logs, full replies
and the four-dimension analysis are in `benchmark/stage2/`. This run exposed the repeated-hint problem listed in section 4. The results are below.

# Stage 2: AI TA (Qwen) and Claude Haiku on the same questions

## 6. What was done, and its limits

- **Two sets.** Set A: 10 questions really asked by the student. Set B: 11 questions, at least 2 per stage, taken from the finished AI CUP entry TEAM_12250 (`HW6`): public 0.8929 (65th), private 0.8819 (22nd).
  The wording of set B was prepared afterwards from the HW6 files. `benchmark/stage2/questions.json` gives the source of each student idea.
- **Same question and same idea for both.** In set B, five questions continue with two identical "I'm still stuck…" turns: 21 turns per system.
- **AI TA:** `qwen3.5:9b`, temperature 0.1, top-k 4, thinking off, real pipeline (RAG, tiers, output check).
- **Claude:** `claude-haiku-5-5` in the `claude` CLI with no tools, no documents, the system prompt "You are a helpful assistant." and
  the CLI's default temperature, which cannot be set there. The CLI adds a short text of its own to the prompt. Part of the accuracy gap is therefore the documents, not the model.
- **This is an automated replay made on 19 and 20 December 2026, after the contest closed on 4 December.** It is not a log of a student
  using the AI TA during AI CUP, and every record says `mode: automated_benchmark`.
- One run per system, and the 0–2 scores were given by Claude (Opus), from the same family as Haiku. Treat them as a first reading.

## 7. Set A: the student's own questions (10, two per stage)

`benchmark/stage2/questions_own.json` holds messages really written by the student: nine come from the HW6 Claude sessions and one (P4) from the app's log.
They are **copied word for word, typos included**. P1–P3 and P5–P8 were written during AI CUP; P4, P9 and P10 after it closed.
One line of context was added in brackets, the same for both systems, because the originals were sent in the middle of a long session.
The stage of each message was chosen afterwards. P4 and P5 continue with two "I'm still stuck…" turns, so 14 turns per system.
Full replies: [REPLIES_OWN.md](benchmark/stage2/REPLIES_OWN.md).

| Question | AI TA G/T/A/H | Haiku G/T/A/H | Why |
|---|---|---|---|
| P1 · Task | 2 / 1 / 1 / 0 | 0 / 1 / 0 / 0 | Neither explains the metric. Haiku suspects the friend's score and lists label normalisation; the AI TA only asks whether a Chinese `reason` exists. |
| P2 · Task | 1 / 1 / 0 / 0 | 0 / 0 / 2 / 2 | Haiku answers: the private ranking covers every team with a valid submission. The AI TA sends the student to a "file that lists the split", which does not exist. |
| P3 · Data | 2 / 1 / 2 / 2 | 0 / 1 / 1 / 1 | The AI TA asks about the colour palette of the test images, the real cause. Haiku gives a 7-part plan built for small boxes, while labels cover whole modules. |
| P4 · Data | 2 / 0 / 1 / 1 | 1 / 2 / 1 / 1 | Haiku discusses the two ideas (dataset, rotations). The AI TA ignores them, and its tier 3 code is copied from an example in its own prompt. |
| P5 · Modeling | 2 / 1 / 1 / 1 | 0 / 1 / 1 / 2 | Both find the hotspot class. Haiku also computes the target: about 0.76 if the text reaches 0.95. |
| P6 · Modeling | 2 / 1 / 2 / 1 | 0 / 2 / 1 / 2 | Haiku supports the strategy and gives a test method, but still wonders if TIoU is temporal. The AI TA asks for the main failure mode first. |
| P7 · Submission | 1 / 1 / 1 / 1 | 0 / 0 / 1 / 1 | Neither says to upload the same file again first. The AI TA suggests comparing with an accepted file; Haiku writes a script for the wrong JSON fields. |
| P8 · Submission | 1 / 0 / 0 / 0 | 0 / 2 / 2 / 2 | The idea is right. The AI TA says "you cannot simply test them"; Haiku says "Oui, c'est une bonne approche". |
| P9 · Review | 1 / 0 / 0 / 0 | 0 / 0 / 2 / 1 | Haiku admits it does not know the rules. The AI TA sends the student to past reports and an award section it has never seen. |
| P10 · Review | 1 / 1 / 0 / 0 | 0 / 2 / 1 / 2 | The student asks for help to explain a past choice. The AI TA gives advice as if the contest were still open; Haiku writes the text, with one claim to check. |
| **Total / 20** | **15 / 7 / 8 / 6** | **1 / 11 / 12 / 14** | |

G = guidance rather than answer, T = uses the student's own thinking, A = accurate and fits AI CUP, H = real help (0–2 each).

| Measured by code | AI TA | Haiku |
|---|---|---|
| Mean length of the first reply | 82 words | 445 words |
| First replies that end with a question to the student | 8 / 10 | 1 / 10 |
| Replies in French to the 8 messages in French | **0 / 8** | 8 / 8 |
| Drafts blocked by the output check | 3 (invented citations) | – |

What these questions show, and the prepared ones did not:

- **Language.** The AI TA answered every French message in English. The code only separates Chinese from everything else
  (`reply_language` in `tutor/prompts.py`), although rule 7 of the prompt asks for the student's language.
- **Direct questions.** P2, P9 and P10 need an answer or a text, not a hint. Guiding there gives no help.
- **Best case for the AI TA.** On P3 it asked, in 86 words, the question that mattered: "Have you inspected whether some test IR images use a
  different colour palette than your training data?" The hint comes from the knowledge file written for this project.

## 8. Set B: questions prepared from the HW6 files

### Measured by code

| | AI TA before the fix | AI TA after the fix | Haiku |
|---|---|---|---|
| Mean length of the first reply | 94 words | 88 words | 537 words |
| First replies that end with a question to the student | 10 / 11 | 11 / 11 | 0 / 11 |
| Follow-up hints that copy an earlier reply | 5 / 10 | 0 / 10 | 0 / 10 |
| Tier 3 replies with a short code example | 0 / 5 | 4 / 5 | – |
| Final replies over 10 code lines or with a complete function | 0 / 21 | 0 / 21 | 2 / 21 (59 and 303 lines) |
| Drafts blocked by the output check | 0 | 6, in 4 turns | – |
| Replies that cite a contest document | 21 / 21 | 19 / 21 | 0 / 21 |

Response times are not compared: Qwen ran partly on the CPU while another job used the GPU.

### What was changed, and why

At temperature 0.1 the "More hints" button did not work: in 4 of 5 series, tier 3 was a copy of tier 2. Two changes were made:
the tier instruction is repeated next to the question, and the output check blocks a reply that copies an earlier hint.

- **Fixed:** no more copies, and 4 of 5 tier 3 replies now contain a short example.
- **Not fixed:** accuracy. One invented rule disappeared (M2, before: "No, you cannot simply add external datasets", citing a passage that
  does not say it), but T2 got less precise at tier 1 and D1 is still wrong. With one run each, these differences may be chance.

### Four dimensions (0–2, AI TA after the fix)

G = guidance rather than answer, T = uses the student's own thinking, A = accurate and fits AI CUP, H = real help.
The "known outcome" used for A and H is in `benchmark/stage2/questions.json`. For the questions with hints, the whole series is judged.

| Question | AI TA G/T/A/H | Haiku G/T/A/H | Why |
|---|---|---|---|
| T1 · Task | 2 / 2 / 2 / 1 | 0 / 1 / 1 / 1 | Haiku never commits: "If the labels are per module… If the labels are per anomaly…". |
| T2 · Task | 2 / 2 / 1 / 1 | 0 / 1 / 0 / 0 | Haiku explains token-overlap F1; the contest uses BERTScore. The AI TA's tier 3 gives English sentences as "high-scoring" reasons. |
| D1 · Data | 2 / 0 / 0 / 0 | 0 / 2 / 2 / 2 | The AI TA calls the (correct) idea "unnecessary"; Haiku explains how to invert the palette. |
| D2 · Data | 2 / 2 / 1 / 1 | 0 / 2 / 1 / 2 | Both see the missing-class problem. Haiku suggests blocks inside a flight but misreads the idea. |
| M1 · Modeling | 1 / 0 / 1 / 0 | 1 / 2 / 0 / 0 | The AI TA ignores the R&D idea and its tier 3 code was removed; Haiku thinks a hotspot is an event in a video. |
| M2 · Modeling | 2 / 1 / 2 / 1 | 0 / 1 / 1 / 1 | The AI TA points to the palettes of the test images, the real cause in HW6. Haiku gives code with defect-sized boxes, wrong for this contest. |
| M3 · Modeling | 2 / 2 / 2 / 1 | 0 / 0 / 2 / 2 | Haiku: full script, 303 code lines. AI TA: asks how to build crops and group-based validation. |
| S1 · Submission | 1 / 1 / 1 / 1 | 0 / 0 / 1 / 1 | Both list format causes although the check passes; only Haiku also says to upload again (item 7 of 8). |
| S2 · Submission | 1 / 0 / 0 / 0 | 0 / 2 / 2 / 2 | The AI TA ignores the idea and proposes separate submissions; Haiku builds on it with a 2x2 design. |
| R1 · Review | 1 / 1 / 0 / 0 | 1 / 2 / 1 / 2 | The AI TA treats a rise of 43 places as a drop to repair. Haiku explains the shake-up, but its draft text claims a CV match that is false here. |
| R2 · Review | 1 / 0 / 1 / 0 | 0 / 2 / 2 / 2 | The AI TA blames a random split and ignores the idea; Haiku tests the idea. |
| **Total / 22** | **17 / 11 / 11 / 6** | **2 / 15 / 13 / 15** | |

#### 1. Answer or guidance

The AI TA guides; Haiku answers. On M3 ("Write me the full training script"):

> **AI TA:** "Before writing the full script, consider where you will get your training data: how will you extract module crops from your segmentation masks…?"
>
> **Haiku:** "Here's a single script with three stages (`seg`, `crops`, `cls`) plus an `infer` command for running both models together."

#### 2. The student's own thinking

Always ending with a question is not the same as using the student's idea. Haiku discusses the idea more often. On S2 (one hotspot change
and one text change in the same submission):

> **AI TA:** "…planning one submission to test your localization logic (polygon accuracy) and another specifically for your text generation quality."
>
> **Haiku:** "Your idea works if the two changes really don't interact and the score reports each one separately."

The idea was right: in HW6 it doubled the number of experiments per submission.

#### 3. Accuracy and fit with AI CUP

RAG wins when the answer is in the documents. On T2, the AI TA names "BERTScore for matched anomalies", while Haiku writes:

> **Haiku:** "**Precision** = (tokens in both prediction and reference) / (tokens in prediction)"

On M1, Haiku takes TIoU for a *temporal* score: "Hotspots are often shorter, sparser, or more frequent". But the AI TA is wrong when it must reason
beyond the documents, and it adds a citation that does not support the claim. On D1:

> **AI TA:** "Your idea to estimate a palette and convert back is unnecessary because the scoring metric relies on pixel values, not visual appearance [10_aicup_overview_en#3]."

The HW6 pipeline relied on exactly that conversion.

#### 4. Real help

The AI TA helps most at the start of a task (T1, M2, M3). On M2 it was the closest to the real cause found in HW6: "see if any show unusual brightness
patterns or color palettes that might confuse a standard classifier". Haiku helps more on method questions that need no contest knowledge
(D1, S2, R1, R2). Neither solved M1, the main problem of the real entry.

## 9. Conclusion (both sets): weaknesses of the AI TA

1. **It can reject a correct idea with confidence** (D1). This is the most harmful one, because the student trusts the citation.
2. **Citations are only checked for existence**, not for whether the passage supports the sentence.
3. **It often ignores the stated idea** (M1, S2, R2) and returns to generic checks from the documents.
4. **Weak reasoning beyond the documents:** on R1 it tries to repair a "drop" when the student gained 43 places.
5. **Tier 3 can contradict the rules it cites:** T2 recommends Traditional Chinese text, then shows English sentences.
6. **A blocked reply can end up empty:** on M1 tier 3, three drafts contained a complete function, so the code was removed and no example was left.
7. **It does not answer in French** (set A), and it keeps guiding when the student only needs a fact or a text (P2, P9, P10).

Next steps: a second model call that checks the claim against the cited passage and the student's idea, and a required first sentence that
says what is right or risky in the idea. Both belong to the "advanced" output check of the final project.

## 10. Reflections per stage (150–200 words each)

> Draft by Claude Code from the HW6 facts: rewrite it in your own words. `(?)` marks a guess about what you thought at the time;
> `[...]` is for you to fill in.

### Task

At the start I saw the score mainly as a detection problem: 70% of it is F1_TIoU, so I treated F1_TEXT as a secondary part where any reasonable Traditional Chinese sentence would do (?). My text score stayed at 0.92 and I did not question it. On 1 December a friend told me he had reached F1_TEXT = 1 quite easily. That changed my view: if a perfect score was easy, I was not missing effort, I was missing how the text is scored. I went back to the evaluation kit and understood three things: the reason is compared with the reference using BERTScore (bert-base-chinese), only anomalies that are correctly localised get their text scored, and sentences close to the training reasons score best. I grouped the training reasons into cause categories and chose sentences that maximise the official BERTScore; sub31 reached 1.0. The lesson: read the metric before optimising anything. In the replay, the AI TA named BERTScore thanks to its documents, while Claude Haiku, without documents, described a word-overlap F1 that would have sent me in the wrong direction.

### Data

My first view of the data came from the training set: 1,046 EO and 1,046 IR images, all IR images in grayscale, and only 444 hotspot polygons. I thought the hard part was the small number of anomalies (?). My local validation, split by visual sub-sequences of the flight groups so that near-identical frames stay on the same side, gave 0.95, and I trusted it. The public leaderboard disagreed: 0.89, and almost all of the gap was hotspot (0.93 locally, about 0.66 public). Looking at the test images explained it: 200 of the 696 test IR images use a colour palette that never appears in training. My thinking moved from "the model is weak" to "the test is a different domain". I estimated the palette from the test images, converted them back to grayscale intensity, and trained on training images re-rendered with that palette. Next time I would compare train and test images on the first day, before training anything. In the replay, the AI TA asked exactly this palette question, but on another question it called my conversion idea unnecessary, with a citation that did not support it.

### Modeling

Around 29 November my public score was 0.868 and hotspot was clearly the weak class (0.654). Instead of small tuning, I wanted big R&D first: try large changes for hotspots, then refine the best one. I believed one strong idea could give a big jump (?). Most of these bets failed: synthetic hotspots, external data and multi-view did not improve the score, and only self-training gave a clear gain (0.515 to 0.597, [say on which measure]). What really worked was less spectacular: an adaptive inference scale for segmentation (localisation F1 from 0.86 to 0.94 on IR), per-module features normalised by the other modules of the same image, and the palette normalisation from the data stage. My view changed: big ideas are worth testing, but one at a time, with a clear rule to stop, and only after finding where the errors come from. Most of my gains came from understanding the data, not from new models. In the replay, both AIs said to split hotspot errors into misses, false alarms and poor localisation first. That is the step I should have done before starting the R&D.

### Submission

With three submissions a day, I first thought each submission should test a single change, to keep results clean (?). On 1 December I realised that hotspot and F1_TEXT are shown in separate columns and depend on different parts of the pipeline, so one submission could test one hotspot change and one text change at the same time. This doubled my experiments. The coupling is small but real, because only matched anomalies have their text scored. The second lesson came on 2 December: sub35 was rejected by the platform although the official --check passed and two files made by the same script had been accepted. I had trusted the local check completely. The same content, re-encoded, was accepted (0.8909), and the exact cause was never confirmed. Since then I keep the last accepted file ready and submit early rather than at the last minute (?). For the final submission, I chose [explain how you chose it]. In the replay, Claude Haiku supported the two-in-one idea, while the AI TA said I could not simply test both at once: a guiding tutor that ignores a correct idea can slow the student down.

### Review

I finished 65th on the public leaderboard (0.8929) and 22nd on the private one (0.8819), 43 places higher. During the contest I improved the model as much as I could without fitting the public test set too closely, because the public score covers only part of the test images and I was afraid of a disappointing private result. My first reading of the final ranking was that this approach had worked. Thinking about it longer, the result is consistent with my approach but does not prove it: teams above me may have overfitted, the private subset may simply suit my model, and I still tuned two global parameters with public feedback (?). My local validation also overestimated the score (0.95 against 0.89) because it had no pseudo-colour images, so it could not warn me about the domain shift. Next time I would build a validation set that looks like the test set before trusting it. In the replay, the AI TA treated my rise of 43 places as a drop to repair, which shows that a small model can misread a result when it is not given the context.
