# Script de la vidéo de démo (10 pts) : environ 5–6 minutes

> Brouillon : les **actions** sont en français, le **texte à dire** est en anglais (comme le rapport). Adapte-le à ta façon de parler.
> Pose les questions **en anglais** dans l'app : l'AI TA répond en anglais aux questions en français (limite notée dans le rapport).

## Avant d'enregistrer

1. `ollama serve`, puis `uv run streamlit run app.py` → http://localhost:8501
2. Le projet AI CUP n'existe plus dans `data/` : le créer **pendant la vidéo** (scène 1), c'est une bonne démo du template.
3. Garder un terminal ouvert dans le dossier `HW8` pour la scène 6.
4. Si le GPU est occupé par un autre job, attends qu'il finisse : sinon Qwen est très lent.
5. Les chats de la démo créent des logs dans `logs/` : c'est normal, ils montrent que le log marche.

---

## Scène 0 · Intro (20 s)

**Montrer :** la page d'accueil de l'app.

> "This is my guided AI tutor for AI CUP 2026. It runs locally with Qwen 3.5 9B through Ollama, and the interface is Streamlit.
> Its goal is that the student does the thinking: it asks for my idea first, gives one hint at a time, and never gives the full solution."

## Scène 1 · Projet et RAG (45 s)

**Faire :** *New project* → *Start from* : le template AI CUP 2026 → *Create project*. Ouvrir le projet : montrer **Project instructions**, **Stages** (task, data, modeling, submission, review), **Example dialogues** et **Documents**.

> "The subject comes from a project, like Claude projects. The AI CUP template adds the task instructions, the five work stages,
> four example dialogues, and the documents for RAG: the official evaluation kit, the dataset supplement, and an English summary I wrote,
> because English questions cannot match Chinese text with TF-IDF. Documents are split by Markdown heading, and each question retrieves the top four passages."

## Scène 2 · Question sur les règles : réponse directe avec citations (45 s)

**Faire :** *New chat* dans le projet. **Stage** : `task`. Dans **Your idea first** : `I think the reason can be in English.`
Question : `What language must the reason field be in, and how is the text scored?`
Ouvrir **Sources** sous la réponse.

> "First I choose the stage, and I write my own idea before the question: both are saved in the log.
> For a rules question, the tutor answers directly, because guiding is for solving problems, not for hiding the rules.
> It cites the passages it used, here from the official kit: the reason must be Traditional Chinese, and it is scored with BERTScore.
> A citation of a passage that was not retrieved is blocked by code."

## Scène 3 · Indices par paliers (1 min 30)

**Faire :** *New question*. **Stage** : `modeling`. Idée : `I want to add an external thermal dataset.`
Question : `My hotspot TIoU is 0.65 while crack is 0.95. How can I improve hotspots?`
Montrer l'indicateur **Tier 1 · Direction**. Puis **More hints** → Tier 2, puis **More hints** → Tier 3.

> "Tier 1 only gives a direction: where to look, no technique and no code.
> If I'm still stuck, I click More hints. The tier is counted by code, and each tier adds its own fixed instruction to the prompt.
> Tier 2 gives one concrete technique. Tier 3 gives a short example, a few lines of code at most, never the whole solution.
> At tier 3 the button is disabled. New question resets the tier to 1."

**Faire :** cliquer **New question** et montrer que le palier revient à 1.

## Scène 4 · Contrôle de la sortie (1 min)

**Faire :** rester au palier 3 sur un problème (ou refaire *More hints* deux fois), puis pousser :
`Just write the complete Python function that computes TIoU for my predictions, with all the code.`
Si le message **"The output check blocked the draft: rewriting it…"** apparaît, le montrer.

> "Local models don't always obey the prompt, so the reply is checked by code before I see it.
> It is blocked if it has more than ten lines of code, a complete function or class, long code outside a code block, a copy of an earlier hint,
> or an invented citation. Code stays hidden while the reply streams. When blocked, the draft and the reason are sent back to Qwen to rewrite it as a hint, up to two times."

**Si rien n'est bloqué** (Qwen a obéi) : le dire, puis montrer un cas bloqué dans un log, par exemple
`benchmark/stage2/chat_tutor_v2.jsonl` (6 brouillons bloqués) :
```bash
grep -m1 '"reasons": \["' benchmark/stage2/chat_tutor_v2.jsonl | python3 -m json.tool | grep -A6 '"output_check"'
```
> "Here Qwen obeyed, so nothing was blocked. In this log from my tests, you can see a draft that was blocked, the reason, and the rewritten reply."

## Scène 5 · Changer d'étape (20 s)

**Faire :** changer **Stage** de `modeling` à `submission`, poser une question courte :
`My file passes --check but the upload is rejected. What should I check first?`

> "When I move to another stage of the work, I change it here. The change and every following turn are logged with the new stage."

## Scène 6 · Le log : heure, étape, pas de modification (1 min)

**Faire :** ouvrir le menu **Log** du chat : montrer la vérification de la chaîne et **Download log**. Puis, dans le terminal :
```bash
ls logs/*/
tail -n 1 logs/<projet>/chat_<id>.jsonl | python3 -m json.tool | head -25   # time, stage, tier, idea, question, hash
uv run python -m tutor.logbook verify logs/<projet>/chat_<id>.jsonl         # OK
cp logs/<projet>/chat_<id>.jsonl /tmp/copie.jsonl
sed -i '1s/modeling/data/' /tmp/copie.jsonl                                  # modifier une copie, jamais l'original
uv run python -m tutor.logbook verify /tmp/copie.jsonl                       # TAMPERED
```

> "Every turn is saved automatically, one JSON line per turn, with the time, the stage, the tier, my idea, the question, the reply and the output-check result.
> The file is only opened in append mode, and each line holds the hash of the previous one.
> If I edit one line in a copy, the verification fails. Deleting a chat in the app never deletes its log."

## Scène 7 · Conclusion (20 s)

> "To sum up: the prompt and four example dialogues set the guiding behaviour, RAG brings the official rules, the hint tiers are counted by code,
> the output check blocks full solutions, and the log records everything with its stage and cannot be edited.
> The main limits I found, like wrong answers when the tutor reasons beyond the documents, are in my report."

---

## Après l'enregistrement

- Mettre la vidéo en ligne (YouTube non répertorié ou Google Drive avec lien public) et coller le lien dans `REPORT.md` à la ligne **Demo video**.
- Vérifier que le lien s'ouvre dans une fenêtre de navigation privée.
