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


def test_tiers_off_prompt_is_a_plain_answer(fake_chat):
    fake = fake_chat("A transformer relies on self-attention.")
    res = run_turn("Explain the transformer in NLP", settings=SETTINGS, tier=0, stage="Build", index=None)
    system, user = fake.calls[0][0]["content"], fake.calls[0][-1]["content"]
    assert res.tier == 0 and "explains things clearly" in system
    assert "HINT TIER" not in system and "guided teaching assistant" not in system and "Example" not in system
    assert "document" not in user.lower() and "idea" not in user.lower()  # RAG off: documents never mentioned


def test_document_policy_per_case():
    from tutor.prompts import document_policy

    assert document_policy("", rag_on=False) == ""
    nothing = document_policy("", rag_on=True)
    assert "do not cover it" in nothing and "do not mention documents" in nothing
    found = document_policy("[rules#1] Reports are due Friday.", rag_on=True)
    assert "[rules#1]" in found and "only if they are relevant" in found


def test_rag_on_without_match_tells_the_model_how_to_react(fake_chat):
    fake = fake_chat("ok")
    index = KnowledgeIndex.from_folder(AICUP_KNOWLEDGE)
    assert index is not None
    run_turn("zzzz qqqq", settings=SETTINGS, tier=0, stage="Build", index=index)  # matches no passage
    assert "No project document matched" in fake.calls[0][-1]["content"]


def test_tokens_stream_and_each_redo_starts_a_new_draft(fake_chat):
    fake_chat("```python\n" + "\n".join(f"x{i} = {i}" for i in range(12)) + "\n```", "Count the classes first.")
    events = []
    run_turn(
        "q",
        settings=SETTINGS,
        tier=1,
        stage="Build",
        index=None,
        on_token=lambda t: events.append(("token", t)),
        on_attempt=lambda n: events.append(("attempt", n)),
    )
    attempts = [e for e in events if e[0] == "attempt"]
    assert attempts == [("attempt", 1), ("attempt", 2)]  # the code draft was blocked, then redone
    second = events[events.index(("attempt", 2)) + 1 :]
    assert "".join(t for _, t in second) == "Count the classes first."


def test_next_hint_that_repeats_the_previous_one_is_redone(fake_chat):
    """Seen with qwen3.5 at temperature 0.1: tier 3 copied the tier 2 reply word for word."""
    old = "Compare the palette of the test images with the training images. What differs between them?"
    fake = fake_chat(
        old.replace("Compare", "Check"), "Invert the palette with a lookup table. Which colours will you use?"
    )
    history = [{"role": "user", "content": "q"}, {"role": "assistant", "content": old}]
    res = run_turn("next hint?", settings=SETTINGS, tier=2, stage="Data", index=None, history=history)
    assert res.reply.startswith("Invert") and not res.redacted
    assert "repeats" in res.attempts[0]["reasons"][0]
    assert "repeats" in fake.calls[1][-1]["content"]


def test_the_tier_is_repeated_next_to_the_question(fake_chat):
    fake = fake_chat("Try a lookup table.")
    run_turn("q", settings=SETTINGS, tier=2, stage="Data", index=None)
    assert "HINT TIER 2" in fake.calls[0][-1]["content"]
    assert "previous hint" not in fake.calls[0][-1]["content"]
    history = [{"role": "user", "content": "q"}, {"role": "assistant", "content": "Look at the colours."}]
    run_turn("next", settings=SETTINGS, tier=3, stage="Data", index=None, history=history)
    last = fake.calls[1][-1]["content"]
    assert "HINT TIER 3" in last and "previous hint" in last
    run_turn("next", settings=SETTINGS, tier=0, stage="Data", index=None, history=history)
    assert "HINT" not in fake.calls[2][-1]["content"]  # tiers off: plain answer
