from tutor import guard


def fenced(n: int) -> str:
    return "Try this:\n```python\n" + "\n".join(f"x{i} = {i}" for i in range(n)) + "\n```\nWhat do you see?"


def test_short_example_passes_at_tier_3():
    assert guard.check_reply(fenced(10), tier=3).passed


def test_more_than_ten_code_lines_is_blocked():
    res = guard.check_reply(fenced(11), tier=3)
    assert not res.passed and res.code_lines == 11


def test_tier_limits():
    assert not guard.check_reply(fenced(1), tier=1).passed
    assert not guard.check_reply(fenced(1), tier=2).passed  # tier 2 names a technique, no code
    assert guard.check_reply(
        "Try class weights: `CrossEntropyLoss(weight=...)` gives rare classes more weight.", tier=2
    ).passed
    assert guard.check_reply("Check how the labels are distributed per group.", tier=1).passed


def test_blank_lines_do_not_count():
    assert guard.check_reply("```\na = 1\n\n\nb = 2\n```", tier=3).code_lines == 2


def test_complete_function_is_blocked_even_if_short():
    res = guard.check_reply("```python\ndef f1(p, r):\n    return 2 * p * r / (p + r)\n```", tier=3)
    assert not res.passed and "definition" in res.reasons[0]


def test_unfenced_one_line_function_is_blocked():
    assert not guard.check_reply("def score(x): return x * 2", tier=3).passed


def test_class_definition_is_blocked():
    assert not guard.check_reply("```\nclass Net(nn.Module):\n    pass\n```", tier=3).passed


def test_function_calls_and_mentions_pass():
    reply = "Call `cv2.minAreaRect(contour)` on each mask contour; compare with `def` statements later."
    assert guard.check_reply(reply, tier=2).passed


def test_unclosed_fence_is_still_counted():
    assert guard.check_reply("```python\n" + "\n".join("y = 1" for _ in range(12)), tier=3).code_lines == 12


def test_redact_removes_code():
    out = guard.redact_code(fenced(20))
    assert "x19" not in out and "code removed" in out and guard.check_reply(out, tier=1).passed


def test_citation_to_unretrieved_passage_is_blocked():
    reply = "See the statistics [overview#5] and the format [overview#8]."
    assert guard.check_reply(reply, 1, ["overview#8"]).reasons == ["cites passages that were not retrieved: overview#5"]
    assert guard.check_reply(reply, 1, ["overview#5", "overview#8"]).passed
    assert "#5" not in guard.strip_unknown_citations(reply, ["overview#8"])


def test_tiers_off_is_a_plain_answer():
    """Tier 0 (tiered hints switched off): code is not limited, only invented citations are blocked."""
    assert guard.check_reply(fenced(30), tier=0).passed
    assert guard.check_reply("def score(x): return x * 2", tier=0).passed
    assert not guard.check_reply("See [rules#9].", tier=0, allowed_ids=["rules#1"]).passed


def test_streaming_view_hides_code_until_checked():
    text = "Use class weights.\n```python\nloss = f(x)\n```\ndef train(m):\nThen check recall."
    shown = guard.streaming_view(text, tier=3)
    assert "Use class weights." in shown and "Then check recall." in shown
    assert "loss = f(x)" not in shown and "def train" not in shown and guard.CODE_PENDING in shown
    assert guard.streaming_view("```python\nx = 1", tier=2).strip() == guard.CODE_PENDING  # unclosed fence
    assert guard.streaming_view(text, tier=0) == text  # plain answers stream everything


def test_function_with_multiline_signature_is_blocked():
    reply = "```python\ndef train(\n    model,\n    loader,\n) -> None:\n    model.fit(loader)\n```"
    res = guard.check_reply(reply, tier=3)
    assert not res.passed and "definition" in res.reasons[0]


def test_more_than_ten_unfenced_code_lines_are_blocked():
    reply = "Run this:\n" + "\n".join(f"x{i} = load({i})" for i in range(11))
    res = guard.check_reply(reply, tier=3)
    assert not res.passed and res.code_lines == 11
    assert "x10 = load" not in guard.redact_code(reply)


def test_long_prose_answer_is_not_counted_as_code():
    reply = "\n".join(f"- Step {i}: check the labels (group {i}), then compare F1 = 0.{i}." for i in range(15))
    assert guard.check_reply(reply, tier=1).passed


def test_redact_removes_the_body_of_an_unfenced_function():
    out = guard.redact_code("Look:\ndef f(\n    x,\n):\n    y = x * 2\n    return y\nWhat do you see?")
    assert "return y" not in out and "x," not in out and "What do you see?" in out
