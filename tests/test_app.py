"""End-to-end UI tests: the real app (all pages) with a fake model and temporary data folders."""

import pytest
from streamlit.testing.v1 import AppTest
from test_knowledge import tiny_pdf

from tutor import config, logbook
from tutor.store import Store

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


def log_file(chat):
    return config.log_dir() / (chat["project_id"] or "no_project") / f"chat_{chat['id']}.jsonl"


def aicup_id():
    return next(p["id"] for p in Store(config.data_dir()).list_projects() if p["name"] == "AI CUP 2026")


def open_project_page(at):
    at.switch_page("app_pages/projects.py").run()
    assert not at.exception
    at.button(key=f"open_{aicup_id()}").click().run()
    assert not at.exception


def test_first_run_opens_a_plain_new_chat(app):
    at, _ = app
    assert at.session_state["chat"]["project_id"] is None
    assert not any(s.label == "Project" for s in at.selectbox)  # New chat is just a chat: no project picker
    assert not any(b.label == "AI CUP 2026" for b in at.main.button)  # and no breadcrumb
    tiers = at.segmented_control(key=f"tier_{at.session_state['chat']['id']}")
    assert tiers.label == "Hint tier" and tiers.options == ["1 · Direction", "2 · Specific hint", "3 · Short example"]
    assert tiers.value == 1


def test_new_chat_from_a_project_page_is_in_that_project(app):
    at, _ = app
    open_project_page(at)
    at.button(key="project_new_chat").click().run()
    assert not at.exception
    assert at.session_state["chat"]["project_id"] == aicup_id() and any(
        b.label == "AI CUP 2026" for b in at.main.button
    )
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
    assert at.segmented_control(key=f"tier_{at.session_state['chat']['id']}").value == 2  # follows the button
    assert any(c.value == "Names a concrete technique to try." for c in at.caption)

    chat = at.session_state["chat"]
    log = log_file(chat)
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


def test_tier_toggle_sets_the_next_reply_tier_and_is_logged(app):
    at, fake = app
    ask(at, "How do I compute the F1 score?")
    chat_id = at.session_state["chat"]["id"]
    at.segmented_control(key=f"tier_{chat_id}").set_value(3).run()
    assert not at.exception and at.session_state["chat"]["tier"] == 3
    ask(at, "Show me the key step.")
    assert "TIER 3" in fake.calls[1][0]["content"]

    chat = at.session_state["chat"]
    records = logbook.read(log_file(chat))
    assert [r["event"] for r in records] == ["turn", "tier_change", "turn"]
    assert (records[1]["previous_tier"], records[1]["tier"], records[2]["tier"]) == (1, 3, 3)
    assert records[0]["debug_mode"] is True  # debug mode (on by default) is what allowed the jump


def test_without_debug_mode_hints_go_one_tier_at_a_time(app):
    at, fake = app
    at.sidebar.toggle(key="debug_mode").set_value(False).run()
    ask(at, "How do I compute the F1 score?")
    chat_id = at.session_state["chat"]["id"]
    tiers = at.segmented_control(key=f"tier_{chat_id}")
    assert tiers.disabled  # shown, but not a shortcut to tier 3
    at.session_state[f"tier_{chat_id}"] = 3  # forced anyway, as a crafted request would: ignored
    at.run()
    assert not at.exception and at.session_state["chat"]["tier"] == 1

    button(at, "More hints").click().run()
    assert at.session_state["chat"]["tier"] == 2 and "TIER 2" in fake.calls[1][0]["content"]
    button(at, "More hints").click().run()
    assert at.session_state["chat"]["tier"] == 3 and button(at, "More hints").disabled

    records = logbook.read(log_file(at.session_state["chat"]))
    assert [(r["event"], r["tier"], r["debug_mode"]) for r in records] == [
        ("turn", 1, False),
        ("turn", 2, False),
        ("turn", 3, False),
    ]


def test_debug_mode_default_comes_from_the_environment(isolated_dirs, fake_chat, monkeypatch):
    monkeypatch.setenv("TUTOR_DEBUG", "0")
    monkeypatch.setattr("tutor.llm.list_models", lambda: ["fake-model"])
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception and at.sidebar.toggle(key="debug_mode").value is False
    assert at.segmented_control(key=f"tier_{at.session_state['chat']['id']}").disabled


def test_tiered_hints_can_be_switched_off(app):
    at, fake = app
    at.toggle(key="tiers_on").set_value(False).run()
    assert not at.exception
    assert not any((s.key or "").startswith("tier_") for s in at.segmented_control)  # selector hidden
    ask(at, "How do I compute the F1 score?")
    assert "explains things clearly" in fake.calls[0][0]["content"]
    labels = [b.label for b in at.button]
    assert "More hints" not in labels and "New question" not in labels  # tutor controls hidden
    assert not any(t.key == "idea" for t in at.text_input)
    assert any(c.value == "fake-model · " + c.value.split(" · ")[-1] for c in at.caption)  # no tier, no check

    chat = at.session_state["chat"]
    record = logbook.read(log_file(chat))[-1]
    assert record["tiered_hints"] is False and record["tier"] == 0

    at.toggle(key="tiers_on").set_value(True).run()  # back on: the chat's own tier again
    assert at.segmented_control(key=f"tier_{chat['id']}").value == 1


def test_chat_without_project_uses_no_documents(app, monkeypatch):
    at, fake = app
    searched = []
    monkeypatch.setattr("tutor.rag.KnowledgeIndex.search", lambda self, *a, **k: searched.append(1) or [])
    ask(at, "What is overfitting?")
    chat = at.session_state["chat"]
    assert chat["project_id"] is None and not searched
    assert "general programming" in fake.calls[0][0]["content"] and "AI CUP" not in fake.calls[0][0]["content"]
    assert (config.data_dir() / "chats" / f"{chat['id']}.json").exists()
    assert logbook.verify(log_file(chat))[0] and log_file(chat).parent.name == "no_project"
    assert any(m.value == f"**{chat['title']}**" for m in at.markdown)  # title without a project breadcrumb


def test_delete_project_from_its_settings_keeps_its_logs(app):
    at, _ = app
    pid = aicup_id()
    open_project_page(at)
    at.button(key="project_new_chat").click().run()
    ask(at, "What is scored?")
    log = log_file(at.session_state["chat"])

    open_project_page(at)
    assert not at.get("menu_button")  # no delete shortcut on the page: it lives in the settings
    button(at, "Edit").click().run()
    at.checkbox(key=f"confirm_delete_{pid}").check().run()
    button(at, "Delete project").click().run()
    assert not at.exception
    assert Store(config.data_dir()).list_projects() == [] and log.exists()  # logs are the graded record
    assert at.session_state["chat"]["project_id"] is None  # its chat closed, a chat without project opened
    assert any(c.value.startswith("No project yet") for c in at.caption)


def test_invalid_tier_is_repaired_and_ignored(app):
    at, _ = app
    ask(at, "Combien de jambes a un humain ?")
    chat = at.session_state["chat"]
    key = f"tier_{chat['id']}"
    at.segmented_control(key=key).set_value(None).run()  # what a browser may send when the picker reappears
    assert not at.exception and at.session_state["chat"]["tier"] == 1

    store = Store(config.data_dir())
    saved = store.load_chat(None, chat["id"]) | {"tier": None}  # a chat saved by the buggy version
    store.save_chat(saved)
    at.switch_page("app_pages/chats.py").run()
    at.button(key=f"open_{chat['id']}").click().run()
    assert not at.exception
    assert at.session_state["chat"]["tier"] == 1 and at.segmented_control(key=key).value == 1


def test_sidebar_lists_projects_above_chats(app):
    at, _ = app
    ask(at, "What is overfitting?")
    expanders = [e.label for e in at.sidebar.expander]
    assert expanders[:2] == ["Projects (1)", "Chats (1)"]  # projects first, each a collapsible list
    at.sidebar.button(key=f"side_project_{aicup_id()}").click().run()
    assert not at.exception and at.title[0].value == "AI CUP 2026"
