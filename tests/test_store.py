import json

from tutor import knowledge, templates
from tutor.store import SCHEMA, Store, chat_title


def test_first_run_creates_an_aicup_project_with_its_documents(tmp_path):
    store = Store(tmp_path)
    [project] = store.list_projects()
    assert project["template"] == "aicup2026" and project["stages"][0] == "1. Task"
    assert "AI CUP 2026" in project["instructions"] and "Example 4" in project["examples"]
    assert len(knowledge.list_files(store.knowledge_dir(project["id"]))) == 3


def test_blank_project_is_generic(tmp_path):
    store = Store(tmp_path)
    project = store.create_project("  Compilers course ", templates.BLANK, "Course: compilers, in OCaml.")
    assert project["name"] == "Compilers course" and project["template"] == "blank"
    assert project["stages"] == list(templates.BLANK.stages) and project["examples"] == ""
    assert knowledge.list_files(store.knowledge_dir(project["id"])) == []


def test_chats_lifecycle(tmp_path):
    store = Store(tmp_path)
    project = store.create_project("P", templates.BLANK)
    chat = store.new_chat(project["id"], "2. Plan")
    assert store.list_chats(project["id"]) == []  # not saved before the first message

    chat["title"] = chat_title("How should I split   train and validation with groups? " * 3)
    store.save_chat(chat)
    other = store.new_chat(project["id"], "3. Build")
    store.save_chat(other)
    assert [c["id"] for c in store.list_chats(project["id"])] == [other["id"], chat["id"]]  # most recent first
    assert len(chat["title"]) == 60 and chat["title"].endswith("…")
    assert store.load_chat(project["id"], chat["id"])["stage"] == "2. Plan"

    store.delete_chat(project["id"], other["id"])
    assert len(store.list_chats(project["id"])) == 1
    store.update_project(project["id"], instructions="Updated")
    assert store.get_project(project["id"])["instructions"] == "Updated"
    store.delete_project(project["id"])
    assert all(p["id"] != project["id"] for p in store.list_projects())


def test_projects_from_the_aicup_only_version_are_migrated(tmp_path):
    old = tmp_path / "projects" / "abc"
    old.mkdir(parents=True)
    (old / "project.json").write_text(
        json.dumps(
            {"id": "abc", "name": "Team", "instructions": "We use YOLO.", "created": "2026-12-14T13:55:08+08:00"}
        )
    )
    project = Store(tmp_path).get_project("abc")
    assert project["schema"] == SCHEMA and project["template"] == "aicup2026"
    assert project["instructions"].startswith("This project is AI CUP") and project["instructions"].endswith(
        "We use YOLO."
    )
    assert len(knowledge.list_files(tmp_path / "projects" / "abc" / "knowledge")) == 3


def test_stage_goals_and_fallback_for_older_projects(tmp_path):
    store = Store(tmp_path)
    project = store.create_project("Cup", templates.get_template("aicup2026"))
    assert set(project["stage_goals"]) == set(project["stages"]) and project["reflections"] == {}
    older = {k: v for k, v in project.items() if k != "stage_goals"}  # made before stage goals existed
    assert "F1_TIoU" in Store.stage_goals(older)["1. Task"]
    assert Store.stage_goals(store.create_project("B", templates.BLANK))["1. Understand"]
