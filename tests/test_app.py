"""End-to-end UI tests: the real app.py with a fake model and temporary data folders."""

import pytest
from streamlit.testing.v1 import AppTest

from tutor import config, logbook

APP = str(config.ROOT / "app.py")


@pytest.fixture
def app(isolated_dirs, fake_chat, monkeypatch):
    monkeypatch.setattr("tutor.llm.list_models", lambda: ["fake-model"])
    monkeypatch.setattr("tutor.llm.supports_thinking", lambda model: False)
    fake = fake_chat("What have you checked so far?", "Try weighting the loss by class. Which weights?")
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    return at, fake


def button(at, label):
    return next(b for b in at.button if b.label == label)


def test_first_run_opens_the_aicup_project(app):
    at, _ = app
    assert at.subheader[0].value == "New chat"
    assert "AI CUP 2026" in at.caption[0].value and "3 document(s)" in at.caption[0].value
    assert at.segmented_control[0].value == "1. Task"


def test_question_then_more_hints_is_saved_and_logged(app):
    at, fake = app
    at.text_area(key="idea").input("I think the classes are imbalanced.")
    at.chat_input[0].set_value("My crack recall is low. What should I check?").run()
    assert not at.exception
    assert at.subheader[0].value == "My crack recall is low. What should I check?"
    assert "What have you checked so far?" in at.chat_message[1].markdown[0].value
    assert at.text_area(key="idea").value == ""  # cleared for the next question
    assert "I think the classes are imbalanced." in fake.calls[0][-1]["content"]

    button(at, "More hints").click().run()
    assert not at.exception
    assert any("Hint tier 2/3" in m.value for m in at.markdown)
    assert "TIER 2" in fake.calls[1][0]["content"]

    chat = at.session_state["chat"]
    log = config.log_dir() / chat["project_id"] / f"chat_{chat['id']}.jsonl"
    assert logbook.verify(log) == (True, "2 records, chain intact")


def test_blank_project_is_a_generic_tutor(app):
    at, fake = app
    button(at, "New project").click().run()
    next(s for s in at.segmented_control if s.label == "Start from").set_value("blank").run()
    next(t for t in at.text_input if t.label == "Project name").input("Compilers course").run()
    button(at, "Create project").click().run()
    assert not at.exception
    assert "Compilers course" in at.caption[0].value and "0 document(s)" in at.caption[0].value
    assert at.segmented_control[0].value == "1. Understand"

    at.chat_input[0].set_value("How do I start my parser?").run()
    assert not at.exception
    system = fake.calls[0][0]["content"]
    assert "AI CUP" not in system and "general programming" in system


def test_settings_edit_stages_and_documents(app):
    at, _ = app
    button(at, "Settings").click().run()
    uploader = next(u for u in at.get("file_uploader") if u.label == "Add documents")
    uploader.upload("course rules.md", b"# Rules\n\nReports are due on Friday.").run()
    button(at, "Add to project").click().run()
    assert not at.exception
    assert any(b.key == "rm_course_rules.md" for b in at.button)  # listed, with a citable name

    at.button(key="rm_10_aicup_overview_en.md").click().run()
    assert not any(b.key == "rm_10_aicup_overview_en.md" for b in at.button)

    next(t for t in at.text_area if t.label.startswith("Work stages")).input("Read\nCode").run()
    at.button(key="save_general").click().run()
    assert not at.exception
    assert at.segmented_control[0].options == ["Read", "Code"] and at.segmented_control[0].value == "Read"
    assert "3 document(s)" in at.caption[0].value


def test_rejected_document_is_reported_on_the_page(app):
    from test_knowledge import tiny_pdf

    at, _ = app
    button(at, "Settings").click().run()
    uploader = next(u for u in at.get("file_uploader") if u.label == "Add documents")
    uploader.upload("scan.pdf", tiny_pdf("")).run()  # a PDF without text, like a scanned image
    button(at, "Add to project").click().run()
    assert not at.exception
    assert any("No text found" in e.value for e in at.error)
