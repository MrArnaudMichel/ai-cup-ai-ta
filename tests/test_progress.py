from tutor import logbook, progress

STAGES = ["1. Task", "2. Data", "3. Modeling", "4. Submission", "5. Review"]


def _turn(log, stage, kind, idea="", tier=1, question="q"):
    log.append("turn", stage=stage, kind=kind, tier=tier, student_idea=idea, question=question, reply="r")


def test_progress_counts_stages_ideas_and_questions(tmp_path):
    a, b = logbook.Logbook(tmp_path, "a"), logbook.Logbook(tmp_path, "b")
    _turn(a, "1. Task", "question", idea="I think the metric mixes IoU and text.")
    _turn(a, "1. Task", "more_hints", idea="I read the rules section.", tier=2)
    a.append("new_question", stage="1. Task")  # not a request
    _turn(b, "1. Task", "question", idea="Polygons per module?")
    _turn(b, "2. Data", "question")  # no idea stated

    prog = progress.project_progress(tmp_path, STAGES)
    task, data = prog.stages["1. Task"], prog.stages["2. Data"]
    assert (task.questions, task.requests, task.with_idea, task.max_tier) == (2, 3, 3, 2)
    assert task.enough_questions and len(task.chats) == 2
    assert data.covered and not data.enough_questions and data.with_idea == 0
    assert not prog.stages["5. Review"].covered
    assert (prog.covered, prog.requests, prog.with_idea) == (2, 4, 3)
    assert prog.broken_logs == []


def test_tampered_log_is_reported(tmp_path):
    log = logbook.Logbook(tmp_path, "a")
    _turn(log, "1. Task", "question", idea="x")
    log.path.write_text(log.path.read_text().replace('"tier": 1', '"tier": 3'))
    assert progress.project_progress(tmp_path, STAGES).broken_logs == ["chat_a.jsonl"]


def test_word_count_latin_and_chinese():
    assert progress.word_count("I changed my split strategy.") == 5
    assert progress.word_count("我改變了") == 4
    assert progress.word_count("") == 0


def test_export_lists_turns_and_reflections(tmp_path):
    log = logbook.Logbook(tmp_path, "a")
    _turn(log, "2. Data", "question", idea="Crack is rare.", question="How do I balance classes?")
    prog = progress.project_progress(tmp_path, STAGES)
    md = progress.export_markdown({"name": "AI CUP 2026", "stages": STAGES}, prog, {"2. Data": "word " * 160})
    assert "Stages covered: 1/5" in md and "| 2. Data | 1 | 1 | 1/1 | 1 | 160 |" in md
    assert "How do I balance classes?" in md and "My idea: Crack is rare." in md
    assert "### Reflection (160 words, 150-200 expected)" in md and "_No logged turn at this stage yet._" in md
