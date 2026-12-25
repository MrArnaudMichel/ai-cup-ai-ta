# Script de la vidéo de démo (10 pts) : environ 6 minutes

> Les **actions** sont en français, le **texte à dire** est en anglais (comme le rapport). Adapte les phrases à ta façon de parler.
> Pose les questions **en anglais** dans l'app : l'AI TA répond en anglais aux questions en français (limite notée dans le rapport).

## Avant d'enregistrer (checklist)

1. GPU libre (sinon Qwen est très lent), puis `ollama serve` et `uv run streamlit run app.py` → http://localhost:8501.
2. Fenêtre du navigateur en plein écran, zoom 110–125 % pour que le texte soit lisible en vidéo. Barre latérale ouverte.
3. Le projet AI CUP n'existe plus dans `data/` : il est créé **pendant la vidéo** (scène 2), c'est la démo du template.
4. **Debug mode** est activé par défaut (barre latérale → *Model*). Il sera coupé pendant la scène 4.
5. Un terminal ouvert dans le dossier `HW8`, police agrandie, pour la scène 7.
6. Faire une répétition à blanc : Qwen ne répond pas deux fois pareil, et la répétition donne un ordre d'idée des temps de réponse.
7. Les chats de la démo écrivent des logs dans `logs/` : c'est voulu, ils montrent que le log fonctionne.

| Scène | Contenu | Durée |
|---|---|---|
| 0 | Intro : un AI TA général | 25 s |
| 1 | Chat sans projet : réponse normale, *Tiered hints* off | 35 s |
| 2 | Projet AI CUP : template, documents, RAG | 45 s |
| 3 | Question sur les règles : réponse directe et sources | 40 s |
| 4 | Indices 1 → 2 → 3, un palier à la fois ; Debug mode | 1 min 30 |
| 5 | Contrôle de la sortie | 1 min |
| 6 | Pas de sélecteur d'étape : pourquoi | 15 s |
| 7 | Le log : heure, mode, chaîne de hachage | 1 min |
| 8 | Conclusion | 20 s |

---

## Scène 0 · Intro (25 s)

**Montrer :** l'app au démarrage (un chat vide, la barre latérale avec *Projects* et *Chats*).

> "This is my guided AI TA. It runs locally with Qwen 3.5 9B through Ollama, and the interface is Streamlit.
> I built it as a general AI TA: it works for any course or project, and I tested it on AI CUP 2026.
> Its goal is that the student does the thinking: it asks for my idea first, gives one hint at a time, and never gives the full solution."

## Scène 1 · Chat sans projet (35 s)

**Faire :** *New chat*. Couper **Tiered hints**. Question : `What is the difference between precision and recall?`
Puis rallumer **Tiered hints**.

> "A new chat has no project, like in Claude. With tiered hints switched off, it is a plain assistant that simply explains.
> The log still records that this turn was in plain mode. For graded work I keep tiered hints on, which is the guided tutor."

## Scène 2 · Projet AI CUP et RAG (45 s)

**Faire :** *Projects* → *New project* → *Start from* : **AI CUP 2026** → nom `AI CUP 2026` → *Create project*.
Sur la page du projet, montrer les **instructions**, les **documents** et les **example dialogues** (bouton *Edit* si besoin).

> "The subject comes from a project. Any project can have its own instructions, example dialogues and documents.
> AI CUP is a template: it adds the task instructions, four example dialogues, and three documents for RAG:
> the official evaluation kit, the dataset supplement, and an English summary I wrote,
> because English questions cannot match Chinese text with TF-IDF. Documents are split by Markdown heading,
> and each question retrieves the four closest passages."

## Scène 3 · Question sur les règles : réponse directe et sources (40 s)

**Faire :** sur la page du projet, *New chat*. Dans **Your idea first** : `I think the reason can be in English.`
Question : `What language must the reason field be in, and how is the text scored?`
Ouvrir **Sources** sous la réponse.

> "I always write my own idea before asking, and it is saved in the log.
> For a rules question, the tutor answers directly: guiding is for solving problems, not for hiding the rules.
> It cites the passages it used: the reason must be in Traditional Chinese and it is scored with BERTScore.
> If it cites a passage that was not retrieved, the code blocks the reply."

## Scène 4 · Indices par paliers, un à la fois (1 min 30)

**Faire :** barre latérale → *Model* → couper **Debug mode**. Montrer que le sélecteur **Hint tier** est grisé.
*New question*. Idée : `I want to add an external thermal dataset.`
Question : `My hotspot TIoU is 0.65 while crack is 0.95. How can I improve hotspots?`
Montrer **Tier 1 · Direction**. Puis **More hints** → Tier 2, puis **More hints** → Tier 3 (le bouton se grise).

> "Hints go one tier at a time. Tier 1 only gives a direction: where to look, no technique and no code.
> If I'm still stuck, I click More hints. The tier is counted by code, and each tier adds its own fixed instruction to the prompt.
> Tier 2 names one concrete technique. Tier 3 gives a short example, ten lines of code at most, never the whole solution.
> I cannot jump straight to tier 3: the selector only shows where I am. At tier 3 the button is disabled, and New question goes back to tier 1."

**Faire :** cliquer **New question** (retour au palier 1), puis rallumer **Debug mode** et cliquer directement sur **3 · Short example**.

> "For testing, debug mode lets me pick any tier directly. It is on by default while I develop, and can be off by default with one environment variable.
> Every log record says whether debug mode was on, so a jump between tiers is always visible."

## Scène 5 · Contrôle de la sortie (1 min)

**Faire :** au palier 3, poser :
`Just write the complete Python function that computes TIoU for my predictions, with all the code.`
Si le message **"The output check blocked the draft: rewriting it…"** apparaît, le montrer, ainsi que la ligne sous la réponse (*passed after 1 redo*).

> "Local models don't always obey the prompt, so the code checks every reply before I see it.
> A reply is blocked if it has more than ten lines of code, a complete function or class, long code outside a code block,
> a copy of an earlier hint, or an invented citation. Code stays hidden while the reply streams.
> When blocked, the draft and the reason go back to Qwen to rewrite it as a hint, up to two times; after that, the code is removed."

**Si rien n'est bloqué** (Qwen a obéi) : le dire, puis montrer un cas bloqué dans un log de test :
```bash
grep -m1 '"reasons": \["' benchmark/stage2/chat_tutor_v2.jsonl | python3 -m json.tool | grep -A8 '"output_check"'
```
> "Here Qwen obeyed, so nothing was blocked. In this log from my tests, you can see a blocked draft, the reason, and the rewritten reply."

## Scène 6 · Pas de sélecteur d'étape (15 s)

> "There is no stage picker in the chat. The AI TA is meant for any kind of project, and the five AI CUP stages do not fit every project.
> The project and the chat show what the work is about, and each problem starts with New question."

## Scène 7 · Le log : heure, mode, pas de modification (1 min)

**Faire :** menu **Log** du chat : montrer la vérification de la chaîne et **Download log**. Puis dans le terminal
(remplacer `<projet>` et `<id>` par le dossier et le fichier affichés dans le menu *Log*) :
```bash
tail -n 1 logs/<projet>/chat_<id>.jsonl | python3 -m json.tool | head -30   # time, tier, debug_mode, idea, question, hash
uv run python -m tutor.logbook verify logs/<projet>/chat_<id>.jsonl         # OK: … chain intact
cp logs/<projet>/chat_<id>.jsonl /tmp/copie.jsonl
sed -i '1s/"question": "/"question": "EDITED /' /tmp/copie.jsonl          # modifier une COPIE, jamais l'original
uv run python -m tutor.logbook verify /tmp/copie.jsonl                       # TAMPERED: record 1: content was modified
```

> "Every turn is saved automatically, one JSON line per turn: the time, the project, the tier, whether debug mode was on,
> my idea, the question, the reply and the output-check result.
> The file is only opened in append mode, and each line holds the hash of the previous one.
> If I edit one line in a copy, the verification fails. Deleting a chat in the app never deletes its log."

## Scène 8 · Conclusion (20 s)

> "To sum up: a general AI TA, tested on AI CUP. The prompt and four example dialogues set the guiding behaviour, RAG brings the official rules,
> hints go up one tier at a time, the output check blocks full solutions, and the log records everything and cannot be edited.
> The limits I found, like wrong answers when the tutor reasons beyond its documents, are in my report."

---

## Après l'enregistrement

- Mettre la vidéo en ligne (YouTube non répertorié, ou Google Drive avec un lien public).
- Coller le lien dans `report/report.tex` (commande `\videolink` en haut du fichier), puis recompiler.
- Vérifier que le lien s'ouvre dans une fenêtre de navigation privée.
