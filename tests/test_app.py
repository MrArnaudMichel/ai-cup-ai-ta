"""End-to-end UI tests: the real app (all pages) with a fake model and temporary data folders."""

import pytest
from streamlit.testing.v1 import AppTest
from test_knowledge import tiny_pdf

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


def ask(at, question, idea=""):
    if idea:
        at.text_input(key="idea").input(idea)
    at.chat_input[0].set_value(question).run()
    assert not at.exception


def open_project_page(at):
    at.switch_page("app_pages/projects.py").run()
    assert not at.exception
    at.button(key=f"open_{at.session_state['project_id']}").click().run()
    assert not at.exception


def test_first_run_opens_a_new_aicup_chat(app):
    at, _ = app
    assert at.selectbox(key=f"new_chat_project_{at.session_state['chat']['id']}").value  # project picker shown
    assert button(at, "AI CUP 2026")  # breadcrumb
    assert not at.segmented_control  # no stage selector: the hint tiers are shown instead
    badges = [m.value for m in at.markdown if "-badge[" in m.value]  # st.badge renders as badge markdown
    assert badges == [
        ":blue-badge[Tier 1 · Direction]",
        ":gray-badge[Tier 2 · Specific hint]",
        ":gray-badge[Tier 3 · Short example]",
    ]
    assert any("3 document(s)" in c.value for c in at.caption)


def test_question_then_more_hints_is_saved_logged_and_listed(app):
    at, fake = app
    ask(at, "My crack recall is low. What should I check?", idea="I think the classes are imbalanced.")
    assert "What have you checked so far?" in at.chat_message[1].markdown[0].value
    assert at.text_input(key="idea").value == ""  # cleared for the next question
    assert "I think the classes are imbalanced." in fake.calls[0][-1]["content"]
    assert any((b.key or "").startswith("recent_") for b in at.sidebar.button)  # listed in Recents

    button(at, "More hints").click().run()
    assert not at.exception
    assert "TIER 2" in fake.calls[1][0]["content"]
    assert any(c.value.startswith("Tier 2/3 · Specific hint") for c in at.caption)
    assert ":blue-badge[Tier 2 · Specific hint]" in [m.value for m in at.markdown]

    chat = at.session_state["chat"]
    log = config.log_dir() / chat["project_id"] / f"chat_{chat['id']}.jsonl"
    assert logbook.verify(log) == (True, "2 records, chain intact")


def test_chats_page_lists_and_reopens_chats(app):
    at, _ = app
    ask(at, "How should I split train and validation?")
    chat_id = at.session_state["chat"]["id"]
    button(at, "New chat").click().run()
    assert at.session_state["chat"]["id"] != chat_id

    at.switch_page("app_pages/chats.py").run()
    assert not at.exception
    at.button(key=f"open_{chat_id}").click().run()
    assert not at.exception
    assert at.session_state["chat"]["id"] == chat_id and len(at.chat_message) == 2


def test_blank_project_from_the_projects_page(app):
    at, fake = app
    at.switch_page("app_pages/projects.py").run()
    button(at, "New project").click().run()
    next(s for s in at.segmented_control if s.label == "Start from").set_value("blank").run()
    next(t for t in at.text_input if t.label == "Project name").input("Compilers course").run()
    button(at, "Create project").click().run()
    assert not at.exception
    assert at.title[0].value == "Compilers course"  # landed on the project page

    at.chat_input[0].set_value("How do I start my parser?").run()  # first question from the project page
    assert not at.exception
    assert at.session_state["chat"]["title"] == "How do I start my parser?"
    system = fake.calls[0][0]["content"]
    assert "AI CUP" not in system and "general programming" in system and "1. Understand" in system


def test_settings_edit_stages_and_documents(app):
    at, _ = app
    open_project_page(at)
    button(at, "Edit").click().run()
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
    assert any("Read · Code" in c.value for c in at.caption)
    assert any("Documents** (3)" in m.value for m in at.markdown)


def test_rejected_document_is_reported_on_the_page(app):
    at, _ = app
    open_project_page(at)
    button(at, "Edit").click().run()
    uploader = next(u for u in at.get("file_uploader") if u.label == "Add documents")
    uploader.upload("scan.pdf", tiny_pdf("")).run()  # a PDF without text, like a scanned image
    button(at, "Add to project").click().run()
    assert not at.exception
    assert any("No text found" in e.value for e in at.error)


def test_cached_store_follows_code_reloads(app):
    """A running server reloads edited modules: the cached store must not keep an instance of the old class."""
    import importlib

    import tutor.store
    import ui.state

    at, _ = app
    old_class = tutor.store.Store
    importlib.reload(tutor.store)
    importlib.reload(ui.state)
    at.run()
    assert not at.exception
    assert tutor.store.Store is not old_class
    assert type(ui.state.store()) is tutor.store.Store
