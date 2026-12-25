"""One tutor turn: RAG lookup -> hint tier -> model + prompt -> output check (-> redo)."""

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from . import guard, llm, prompts
from .rag import Chunk, KnowledgeIndex, format_context

MAX_REDOS = 2  # extra model calls when the output check blocks a reply
HISTORY_MESSAGES = 6  # previous messages of the same problem sent back to the model


@dataclass(frozen=True)
class ModelSettings:
    model: str
    temperature: float = 0.2
    top_k: int = 4
    think: bool | None = None  # False disables the hidden reasoning of thinking models


@dataclass
class TurnResult:
    reply: str
    tier: int
    hits: list[tuple[Chunk, float]]
    attempts: list[dict] = field(default_factory=list)  # every draft and its check result
    redacted: bool = False
    latency_s: float = 0.0


def run_turn(
    question: str,
    *,
    settings: ModelSettings,
    tier: int,
    stage: str,
    index: KnowledgeIndex | None,
    idea: str = "",
    history: Sequence[dict] = (),
    instructions: str = "",
    examples: str = "",
    rag_query: str | None = None,
    known_ids: Sequence[str] = (),
    on_token: Callable[[str], None] | None = None,
    on_attempt: Callable[[int], None] | None = None,
) -> TurnResult:
    """on_token receives the reply as it is written; on_attempt(n) is called before each draft (n > 1: a redo)."""
    start = time.perf_counter()
    hits = index.search(rag_query or question, k=settings.top_k) if index else []
    messages = [
        {"role": "system", "content": prompts.build_system_prompt(tier, stage, instructions, examples)},
        *history[-HISTORY_MESSAGES:],
        {
            "role": "user",
            "content": prompts.build_user_turn(
                question,
                idea,
                format_context(hits),
                rag_on=index is not None,
                guided=tier != prompts.TIERS_OFF,
                tier_reminder=prompts.tier_reminder(tier, follows_hint=bool(history)),
            ),
        },
    ]
    # Passages retrieved earlier for the same problem may be cited again: they are in the history.
    retrieved = [c.id for c, _ in hits]
    allowed = retrieved + [i for i in known_ids if i not in retrieved]

    earlier = [m["content"] for m in history if m["role"] == "assistant"]

    result = TurnResult(reply="", tier=tier, hits=hits)
    for attempt in range(1, MAX_REDOS + 2):
        if on_attempt:
            on_attempt(attempt)
        reply = llm.chat(settings.model, messages, settings.temperature, think=settings.think, on_token=on_token)
        check = guard.check_reply(reply, tier, allowed, earlier)
        result.attempts.append(
            {
                "attempt": attempt,
                "reply": reply,
                "passed": check.passed,
                "code_lines": check.code_lines,
                "limit": check.limit,
                "reasons": check.reasons,
            }
        )
        if check.passed:
            result.reply = reply
            break
        # Blocked: show the model its own draft and ask it to answer again (as a hint, in tiered mode).
        messages += [
            {"role": "assistant", "content": reply},
            {"role": "user", "content": prompts.redo_instruction(tier, check.reasons, allowed)},
        ]
    else:
        last = result.attempts[-1]["reply"]
        kept = last if tier == prompts.TIERS_OFF else guard.redact_code(last)  # code is allowed with tiers off
        result.reply = guard.strip_unknown_citations(kept, allowed)
        result.redacted = True
    result.latency_s = time.perf_counter() - start
    return result
