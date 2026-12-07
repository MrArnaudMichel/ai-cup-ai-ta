# Machine Learning AI Tutor — Ollama + TF-IDF RAG

This is a minimum viable product (MVP) for Labs 0–5 in the **Implementation AI Tutor** slides. **The included course notes are examples, not official assignment requirements.**

## Included Files
- `app.py`: Streamlit interface, Ollama API integration, system prompt, TF-IDF RAG, Top-k, and temperature controls.
- `course_notes.txt`: Sample Titanic DNN course materials that students or instructors can edit.
- `requirements.txt`: Required Python packages.
- `README.md`: Setup, usage, and troubleshooting instructions.

## Lab 0: Preparation
Install Python 3.10 or later. Keep all four files in the same folder. Make sure you can open a terminal and have enough free disk space and memory.

## Lab 1: Install Ollama and Download a Model
Install Ollama from https://ollama.com/download and make sure its service is running. In a terminal, run:

```bash
ollama pull qwen2.5:0.5b
ollama list
ollama run qwen2.5:0.5b
```

Exit the interactive model session before proceeding; leave the Ollama service running.

## Lab 2: Set Up Python
From the folder containing `app.py`, create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Or on macOS / Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Lab 3: Test the AI Tutor Without RAG

```bash
python -m streamlit run app.py
```

Open http://localhost:8501. Select `qwen2.5:0.5b`, switch **RAG OFF**, and ask:

> Why is Titanic survival prediction a binary classification task?

Confirm that the model returns a response.

## Lab 4: Load and Edit Course Materials, Then Enable RAG
1. Make sure `course_notes.txt` is in the same folder as `app.py`. **No upload button is required:** the application reads the file directly from disk.
2. Open `course_notes.txt` in a text editor. The file contains sections on splitting data, missing Age values, sigmoid/BCE, and overfitting.
3. Add a new paragraph, separated from the others by a blank line. For example:

   ```text
   For this Titanic DNN classroom exercise, split the data before imputing missing Age values. Compute the Age median from the training set only and apply that same median to the test set.
   ```

4. Save the file. In Streamlit, enable **RAG ON** and set **Retriever Top-k = 2**. Ask:

   > Should missing Age values in Titanic be imputed before splitting the data?

5. Expand **Retrieved Course Passages** and check whether the added paragraph was retrieved. Compare the response with **RAG OFF**. If the edited text is not reflected, rerun the question or restart Streamlit.

**How retrieval works:** the app reads `course_notes.txt`, splits it at blank lines, computes character 2–4-gram TF-IDF vectors, ranks passages by cosine similarity, and supplies the top matching passages to Ollama. For teaching simplicity, it rebuilds the small TF-IDF matrix for each RAG query; it does not persist a prebuilt index.

## Lab 5: Functional Verification
1. Confirm that both RAG OFF and RAG ON return responses.
2. With RAG ON, confirm that retrieved passages and similarity scores are displayed.
3. Stop Ollama temporarily and verify that the application shows a connection error; restart it afterward.
4. Change the model, system prompt, temperature, and Top-k; confirm that the selected settings take effect. Download additional models before selecting them.
5. Ask a question not covered by the course notes. Record whether the answer makes unsupported claims.

## Experiments A–F
- **A — API vs. local baseline:** GPT/Gemini APIs are **not integrated** into this starter application. Use a separate API client or instructor-provided reference responses, keeping the questions and prompts comparable.
- **B — System prompt tuning:** Edit **System Prompt** in the sidebar.
- **C — RAG OFF vs. ON:** Toggle RAG while keeping other settings constant.
- **D — Temperature tuning:** Compare 0.1 and 0.7, with at least three runs per setting.
- **E — Retriever Top-k tuning:** Compare 2 and 5. The sample course notes have only a few passages; add at least five distinguishable passages for a meaningful comparison. The retriever excludes passages with zero similarity, so fewer than k passages may be returned.
- **F — Model size comparison:** Download `qwen2.5:1.5b` and `qwen2.5:3b` with `ollama pull` before selecting them. The 3B model is optional on limited hardware.

## Known Limitations
- This is a classroom demo, not a production service. It does not include authentication, conversation memory, per-user isolation, persistent experiment logs, or an agent.
- Chunking uses blank lines rather than token-based chunk sizes or overlapping windows.
- TF-IDF captures lexical similarity; it does not guarantee semantic relevance or factual correctness.
- Ollama may produce inaccurate answers. Always verify responses against course materials and actual code execution.
- API-model comparisons and 0–2-point human scoring must be recorded separately.
