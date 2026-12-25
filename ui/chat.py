"""Chat rendering and one tutor turn, wired to the session state, the chat file and the log."""

import uuid

import requests
import streamlit as st

from tutor import guard
from tutor.pipeline import ModelSettings, run_turn
from tutor.prompts import TIERS_OFF, tier_name
from tutor.rag import KnowledgeIndex
from tutor.store import chat_title

from . import state


def _message(role: str, content: str, **extra) -> dict:
    return {"id": uuid.uuid4().hex, "role": role, "content": content, **extra}


def render_meta(meta: dict):
    redo = len(meta["attempts"]) - 1
    check = "redacted" if meta["redacted"] else ("passed" if redo == 0 else f"passed after {redo} redo")
    tier = meta["tier"]
    if tier:
        level = f"Tier {tier} · {tier_name(tier)}"
        st.caption(f"{level} · {meta['model']} · {meta['latency_s']:.1f} s · output check: {check}")
    else:  # plain answer (tiered hints off): no tutor details
        st.caption(f"{meta['model']} · {meta['latency_s']:.1f} s")
    if meta["sources"]:
        with st.expander(f"Sources ({len(meta['sources'])})", icon=":material/menu_book:"):
            for s in meta["sources"]:
                st.markdown(f"**[{s['id']}]** {s['title']} · score {s['score']:.3f}")
                st.text(s["text"][:600])


def render(chat: dict):
    for msg in chat["messages"]:
        if msg["role"] == "divider":
            st.divider()
            st.caption(msg["content"])
            continue
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("meta"):
                render_meta(msg["meta"])


def reset_problem(chat: dict, project: dict):
    """'New question': back to tier 1 with a fresh model history, in the same chat."""
    state.chat_log(chat).append(
        "new_question",
        project=project["name"],
        chat=chat["title"],
        stage=chat["stage"],
        previous_problem=chat["problem"],
        last_tier=chat["tier"],
    )
    chat.update(tier=1, history=[], problem="", problem_sources=[])
    chat["messages"].append(_message("divider", "New question: hint tier reset to 1"))
    state.store().save_chat(chat)


def handle_turn(
    text: str,
    kind: str,
    chat: dict,
    project: dict,
    settings: ModelSettings,
    index: KnowledgeIndex | None,
    tiers_on: bool = True,
):
    """Run one turn, then save the chat and append it to the log. kind: question, follow_up or more_hints.

    With tiers_on False the tiered-hint system is skipped (tier 0): a plain answer, only citations are checked.
    """
    tier = chat["tier"] if tiers_on else TIERS_OFF
    first_of_problem = not chat["problem"]
    if first_of_problem:
        chat["problem"] = text
    idea = "" if kind == "more_hints" or not tiers_on else (st.session_state.get("idea") or "").strip()
    shown = f"{text}\n\n*My idea:* {idea}" if idea else text
    chat["messages"].append(_message("user", shown))
    with st.chat_message("user"):
        st.markdown(shown)

    with st.chat_message("assistant"):
        status = st.empty()
        status.caption("Searching the project documents and thinking…" if index else "Thinking…")
        live = st.empty()
        draft: list[str] = []

        def on_attempt(attempt: int):
            draft.clear()
            live.empty()
            if attempt > 1:
                status.caption("The output check blocked the draft: rewriting it…")

        def on_token(token: str):
            """Token by token; in tiered mode, code stays hidden until the check has passed."""
            if not draft:
                status.empty()
            draft.append(token)
            live.markdown(guard.streaming_view("".join(draft), tier) + " ▌")

        try:
            res = run_turn(
                text,
                settings=settings,
                tier=tier,
                stage=chat["stage"],
                index=index,
                idea=idea,
                history=chat["history"],
                instructions=project["instructions"],
                examples=project.get("examples", ""),
                rag_query=text if first_of_problem else f"{chat['problem']}\n{text}",
                known_ids=chat["problem_sources"],
                on_token=on_token,
                on_attempt=on_attempt,
            )
        except (requests.exceptions.RequestException, RuntimeError) as exc:
            live.empty()  # drop a partly streamed draft
            if isinstance(exc, requests.exceptions.ConnectionError):
                status.error("Cannot reach Ollama. Start it with `ollama serve`.", icon=":material/cloud_off:")
            else:
                status.error(f"Ollama error: {exc}", icon=":material/error:")
            # Undo the turn so a failed call neither costs a hint tier nor anchors a problem.
            chat["messages"].pop()
            if kind == "more_hints":
                chat["tier"] -= 1
            if first_of_problem:
                chat["problem"] = ""
            return
        status.empty()

    sources = [{"id": c.id, "title": c.section, "score": round(s, 4), "text": c.text} for c, s in res.hits]
    meta = {
        "tier": res.tier,
        "model": settings.model,
        "latency_s": res.latency_s,
        "attempts": res.attempts,
        "redacted": res.redacted,
        "sources": sources,
    }
    chat["messages"].append(_message("assistant", res.reply, meta=meta))
    chat["problem_sources"] += [s["id"] for s in sources if s["id"] not in chat["problem_sources"]]
    user_for_model = f"{text}\n(My idea: {idea})" if idea else text
    chat["history"] += [{"role": "user", "content": user_for_model}, {"role": "assistant", "content": res.reply}]
    chat["title"] = chat["title"] or chat_title(text)
    state.store().save_chat(chat)
    state.chat_log(chat).append(
        "turn",
        project=project["name"],
        chat=chat["title"],
        stage=chat["stage"],
        kind=kind,
        tiered_hints=tiers_on,
        debug_mode=state.debug_mode(),
        tier=res.tier,
        problem=chat["problem"],
        student_idea=idea,
        question=text,
        reply=res.reply,
        model=settings.model,
        temperature=settings.temperature,
        top_k=settings.top_k,
        rag=index is not None,
        sources=[{"id": s["id"], "score": s["score"]} for s in sources],
        output_check={"attempts": res.attempts, "redacted": res.redacted},
        latency_s=round(res.latency_s, 2),
    )
    st.session_state.clear_idea = True
    st.rerun()
