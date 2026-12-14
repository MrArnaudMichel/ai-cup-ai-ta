"""One tutor turn: RAG lookup -> hint tier -> Qwen + prompt -> output check (-> redo)."""
import time
from dataclasses import dataclass, field
from typing import Callable

from . import guard, llm, prompts
from .rag import Chunk, KnowledgeIndex, format_context

MAX_REDOS = 2      # extra model calls when the output check blocks a reply
HISTORY_TURNS = 6  # previous messages of the same problem sent back to the model


@dataclass
class TurnResult:
    reply: str
    tier: int
    hits: list[tuple[Chunk, float]]
    attempts: list[dict] = field(default_factory=list)  # every draft and its check result
    redacted: bool = False
    latency_s: float = 0.0


def run_turn(*, model: str, question: str, idea: str, tier: int, stage: str, history: list[dict],
             index: KnowledgeIndex | None, top_k: int, temperature: float, think: bool | None,
             rag_query: str | None = None, known_ids: list[str] = (), project_context: str = "",
             on_token: Callable[[str], None] | None = None) -> TurnResult:
    start = time.perf_counter()
    hits = index.search(rag_query or question, k=top_k) if index else []
    messages = [{"role": "system", "content": prompts.build_system_prompt(tier, stage, project_context)}]
    messages += history[-HISTORY_TURNS:]
    messages.append({"role": "user", "content": prompts.build_user_turn(question, idea, format_context(hits))})

    # Passages retrieved earlier for the same problem may be cited again (they are in the history).
    allowed = [c.id for c, _ in hits] + [i for i in known_ids if i not in {c.id for c, _ in hits}]
    result = TurnResult(reply="", tier=tier, hits=hits)
    for attempt in range(MAX_REDOS + 1):
        reply = llm.chat(model, messages, temperature, think=think, on_token=on_token)
        check = guard.check_reply(reply, tier, allowed)
        result.attempts.append({"attempt": attempt + 1, "reply": reply, "passed": check.passed,
                                "code_lines": check.code_lines, "limit": check.limit, "reasons": check.reasons})
        if check.passed:
            result.reply = reply
            break
        # Blocked: show the model its own draft and ask it to answer again as a hint.
        messages += [{"role": "assistant", "content": reply},
                     {"role": "user", "content": prompts.redo_instruction(tier, check.reasons, allowed)}]
    else:
        result.reply = guard.strip_unknown_citations(guard.redact_code(result.attempts[-1]["reply"]), allowed)
        result.redacted = True
    result.latency_s = time.perf_counter() - start
    return result
