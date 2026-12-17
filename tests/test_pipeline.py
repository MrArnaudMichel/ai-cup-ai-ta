from conftest import AICUP_KNOWLEDGE

from tutor.pipeline import MAX_REDOS, ModelSettings, run_turn
from tutor.prompts import build_system_prompt
from tutor.rag import KnowledgeIndex

SETTINGS = ModelSettings(model="fake")


def test_blocked_reply_is_redone_as_hint(fake_chat):
    full = "```python\ndef train(model):\n    for epoch in range(10):\n        step()\n```"
    fake = fake_chat(full, "Look at your class counts first. What do you notice?")
    res = run_turn("give me code", settings=SETTINGS, tier=1, stage="Build", index=None)
    assert res.reply.startswith("Look at") and not res.redacted
    assert [a["passed"] for a in res.attempts] == [False, True]
    assert "blocked by the output check" in fake.calls[1][-1]["content"]  # redo instruction sent back


def test_reply_is_redacted_when_the_model_keeps_pushing_code(fake_chat):
    fake = fake_chat("Here:\n```python\n" + "\n".join(f"line{i} = {i}" for i in range(15)) + "\n```")
    res = run_turn("q", settings=SETTINGS, tier=3, stage="Build", index=None)
    assert res.redacted and len(fake.calls) == 1 + MAX_REDOS and "line14" not in res.reply


def test_passages_from_earlier_turns_may_be_cited(fake_chat):
    fake = fake_chat("As we saw in [overview#7], hold out whole groups. Which group?")
    res = run_turn("still stuck", settings=SETTINGS, tier=2, stage="Data", index=None, known_ids=["overview#7"])
    assert res.attempts[0]["passed"] and len(fake.calls) == 1


def test_project_setup_and_documents_reach_the_model(fake_chat):
    fake = fake_chat("What have you tried so far?")
    index = KnowledgeIndex.from_folder(AICUP_KNOWLEDGE)
    run_turn(
        "What is the submission size limit?",
        settings=SETTINGS,
        tier=1,
        stage="4. Submission",
        index=index,
        instructions="We are team 7.",
        examples="--- Example X ---",
    )
    system, user = fake.calls[0][0]["content"], fake.calls[0][-1]["content"]
    assert "We are team 7." in system and "--- Example X ---" in system and "4. Submission" in system
    assert "50 MB" in user  # the retrieved rule is in the prompt


def test_generic_prompt_without_project_setup():
    prompt = build_system_prompt(1, "1. Understand")
    assert "general programming" in prompt and "Example 1" in prompt and "TIER 1" in prompt


def test_reply_language_is_set_by_code(fake_chat):
    fake = fake_chat("What have you tried?")
    run_turn("What exactly do we have to predict?", settings=SETTINGS, tier=1, stage="Task", index=None)
    run_turn("提交檔要用什麼格式？", settings=SETTINGS, tier=1, stage="Task", index=None)
    assert fake.calls[0][-1]["content"].endswith("Reply in English.")
    assert fake.calls[1][-1]["content"].endswith("Reply in Traditional Chinese.")


def test_stage_goal_goes_into_the_system_prompt(fake_chat):
    fake = fake_chat("Which classes are rare?")
    run_turn("q", settings=SETTINGS, tier=1, stage="2. Data", stage_goal="Explore the class balance.", index=None)
    system = fake.calls[0][0]["content"]
    assert "stage of their work: 2. Data" in system and "Goal of this stage: Explore the class balance." in system
