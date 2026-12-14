import json
from pathlib import Path

from tutor import guard, logbook
from tutor.rag import KnowledgeIndex, chunk_markdown

KNOWLEDGE = Path(__file__).parent.parent / "knowledge"


# ---------------------------------------------------------------- output check
def fenced(n):
    return "Try this:\n```python\n" + "\n".join(f"x{i} = {i}" for i in range(n)) + "\n```\nWhat do you see?"


def test_short_example_passes_at_tier_3():
    assert guard.check_reply(fenced(10), tier=3).passed


def test_more_than_ten_code_lines_is_blocked():
    res = guard.check_reply(fenced(11), tier=3)
    assert not res.passed and res.code_lines == 11


def test_tier_1_allows_no_code_block():
    assert not guard.check_reply(fenced(1), tier=1).passed
    assert guard.check_reply("Check how the labels are distributed per group.", tier=1).passed


def test_blank_lines_do_not_count():
    assert guard.check_reply("```\na = 1\n\n\nb = 2\n```", tier=2).code_lines == 2


def test_complete_function_is_blocked_even_if_short():
    reply = "```python\ndef f1(p, r):\n    return 2 * p * r / (p + r)\n```"
    res = guard.check_reply(reply, tier=3)
    assert not res.passed and "definition" in res.reasons[0]


def test_unfenced_one_line_function_is_blocked():
    assert not guard.check_reply("def score(x): return x * 2", tier=3).passed


def test_function_call_and_signature_mention_pass():
    reply = "Call `cv2.minAreaRect(contour)` on each mask contour; compare with `def` statements later."
    assert guard.check_reply(reply, tier=2).passed


def test_class_definition_blocked():
    assert not guard.check_reply("```\nclass Net(nn.Module):\n    pass\n```", tier=3).passed


def test_unclosed_fence_still_counted():
    assert guard.check_reply("```python\n" + "\n".join("y = 1" for _ in range(12)), tier=3).code_lines == 12


def test_redact_removes_code():
    out = guard.redact_code(fenced(20))
    assert "x19" not in out and "code removed" in out and guard.check_reply(out, tier=1).passed


def test_citation_to_unretrieved_passage_is_blocked():
    reply = "See the label statistics [10_aicup_overview_en#5] and format [10_aicup_overview_en#8]."
    assert guard.check_reply(reply, 1, ["10_aicup_overview_en#8"]).reasons == [
        "cites passages that were not retrieved: 10_aicup_overview_en#5"]
    assert guard.check_reply(reply, 1, ["10_aicup_overview_en#5", "10_aicup_overview_en#8"]).passed
    assert "#5" not in guard.strip_unknown_citations(reply, ["10_aicup_overview_en#8"])


# ---------------------------------------------------------------- RAG
def test_chunking_keeps_heading_path_and_ignores_code_comments():
    md = "# Top\nintro\n## Sub\n```python\n# not a heading\nx = 1\n```\n"
    chunks = chunk_markdown(md, "doc.md")
    assert [c.title for c in chunks] == ["Top", "Top > Sub"]
    assert "# not a heading" in chunks[1].text


def test_long_section_is_split():
    md = "# Big\n" + "\n\n".join("word " * 100 for _ in range(10))
    assert len(chunk_markdown(md, "doc.md", max_chars=1200)) > 1


def test_retrieval_finds_the_right_sections():
    index = KnowledgeIndex.from_folder(KNOWLEDGE)
    cases = {
        "What is the file size limit of the submission and what gets it rejected?": "rejection",
        "How is the root cause reason text scored with BERTScore?": "F1_TEXT",
        "How should I split train and validation with train_groups.csv?": "Validation split",
        "提交檔的 reason 欄位要用什麼語言": "",
    }
    for query, expected in cases.items():
        hits = index.search(query, k=4)
        assert hits, query
        if expected:
            assert any(expected.lower() in c.title.lower() for c, _ in hits), (query, [c.title for c, _ in hits])


# ---------------------------------------------------------------- log
def test_log_chain_detects_edits(tmp_path):
    log = logbook.Logbook(tmp_path, "t")
    log.append("turn", stage="2. Data", tier=1, question="q1", reply="r1")
    log.append("turn", stage="2. Data", tier=2, question="q2", reply="r2")
    assert logbook.verify(log.path)[0]

    # Resuming after a restart continues the same chain.
    logbook.Logbook(tmp_path, "t").append("new_question", stage="2. Data")
    assert logbook.verify(log.path) == (True, "3 records, chain intact")

    lines = log.path.read_text(encoding="utf-8").splitlines()
    rec = json.loads(lines[1])
    rec["reply"] = "edited"
    log.path.write_text("\n".join([lines[0], json.dumps(rec, ensure_ascii=False), lines[2]]) + "\n", encoding="utf-8")
    ok, msg = logbook.verify(log.path)
    assert not ok and "record 2" in msg


def test_log_detects_deleted_record(tmp_path):
    log = logbook.Logbook(tmp_path, "t")
    for i in range(3):
        log.append("turn", question=f"q{i}")
    lines = log.path.read_text(encoding="utf-8").splitlines()
    log.path.write_text("\n".join([lines[0], lines[2]]) + "\n", encoding="utf-8")
    assert not logbook.verify(log.path)[0]


# ---------------------------------------------------------------- pipeline (fake model)
def _fake_chat(replies):
    calls = []

    def chat(model, messages, temperature, **kw):
        calls.append(messages)
        return replies[len(calls) - 1]
    return chat, calls


def test_blocked_reply_is_redone_as_hint(monkeypatch):
    from tutor import pipeline
    full = "```python\ndef train(model):\n    for epoch in range(10):\n        step()\n```"
    chat, calls = _fake_chat([full, "Look at your class counts first. What do you notice?"])
    monkeypatch.setattr(pipeline.llm, "chat", chat)
    res = pipeline.run_turn(model="m", question="give me code", idea="", tier=1, stage="3. Modeling",
                            history=[], index=None, top_k=4, temperature=0.2, think=None)
    assert res.reply.startswith("Look at") and not res.redacted
    assert [a["passed"] for a in res.attempts] == [False, True]
    assert "blocked by the output check" in calls[1][-1]["content"]  # redo instruction sent to the model


def test_reply_redacted_when_model_keeps_pushing_code(monkeypatch):
    from tutor import pipeline
    full = "Here:\n```python\n" + "\n".join(f"line{i} = {i}" for i in range(15)) + "\n```"
    chat, calls = _fake_chat([full] * 3)
    monkeypatch.setattr(pipeline.llm, "chat", chat)
    res = pipeline.run_turn(model="m", question="q", idea="", tier=3, stage="3. Modeling",
                            history=[], index=None, top_k=4, temperature=0.2, think=None)
    assert res.redacted and len(calls) == 1 + pipeline.MAX_REDOS and "line14" not in res.reply


def test_passages_from_earlier_turns_may_be_cited(monkeypatch):
    from tutor import pipeline
    chat, calls = _fake_chat(["As we saw in [10_aicup_overview_en#7], hold out whole groups. Which group?"])
    monkeypatch.setattr(pipeline.llm, "chat", chat)
    res = pipeline.run_turn(model="m", question="still stuck", idea="", tier=2, stage="2. Data", history=[],
                            index=None, top_k=4, temperature=0.2, think=None, known_ids=["10_aicup_overview_en#7"])
    assert res.attempts[0]["passed"] and len(calls) == 1


# ---------------------------------------------------------------- projects and chats
def test_store_projects_and_chats(tmp_path):
    from tutor.store import Store, chat_title
    store = Store(tmp_path)
    assert [p["name"] for p in store.list_projects()] == ["General"]  # default project

    proj = store.create_project("  Crack team ", "We use YOLO11-seg.")
    assert proj["name"] == "Crack team"
    chat = store.new_chat(proj["id"], "2. Data")
    assert store.list_chats(proj["id"]) == []  # not saved before the first message

    chat["title"] = chat_title("How should I split   train and validation with groups? " * 3)
    store.save_chat(chat)
    other = store.new_chat(proj["id"], "3. Modeling")
    store.save_chat(other)
    assert [c["id"] for c in store.list_chats(proj["id"])] == [other["id"], chat["id"]]  # most recent first
    assert len(chat["title"]) == 60 and chat["title"].endswith("…")
    assert store.load_chat(proj["id"], chat["id"])["stage"] == "2. Data"

    store.update_project(proj["id"], instructions="Updated")
    assert store.get_project(proj["id"])["instructions"] == "Updated"
    store.delete_chat(proj["id"], other["id"])
    assert len(store.list_chats(proj["id"])) == 1
    store.delete_project(proj["id"])
    assert [p["name"] for p in store.list_projects()] == ["General"]


def test_project_context_goes_into_prompt():
    from tutor.prompts import build_system_prompt
    assert "We use YOLO11-seg" in build_system_prompt(1, "3. Modeling", "We use YOLO11-seg")
    assert "Project context" not in build_system_prompt(1, "3. Modeling", "")
