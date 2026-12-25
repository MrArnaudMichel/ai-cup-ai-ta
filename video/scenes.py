"""All demo scenes in one browser session (the Streamlit session keeps the chat between scenes).

Each scene starts with a "scene:<name>" marker; the montage cuts the recording on these markers and maps the
other markers (clicks, replies done) onto the words of the voice-over.
"""

import json
import re
import sys
from pathlib import Path

import rec

ROOT = Path(__file__).resolve().parent
LOGS = ROOT / "demo_data" / "logs"


def main_area(page):
    return page.locator('[data-testid="stMainBlockContainer"]')


def sidebar(page):
    return page.locator('[data-testid="stSidebar"]')


def chat_box(page):
    return page.locator('[data-testid="stChatInputTextArea"]')


def ask(r, page, text, mark, idea=None):
    if idea:
        r.type(page.get_by_label("Your idea first"), idea, f"{mark}_idea")
    r.type(chat_box(page), text, f"{mark}_typing")
    r.idle(0.3)
    r.click(page.locator('[data-testid="stChatInputSubmitButton"]'), mark)


def toggle(r, page, label, mark, scope=None):
    r.click((scope or page).get_by_text(label, exact=True), mark)


def model_section(r, page, mark=None):
    r.click(sidebar(page).get_by_text("Model", exact=True), mark)


def last_turn_record():
    files = sorted(LOGS.glob("*/*.jsonl"), key=lambda p: p.stat().st_mtime)
    lines = [json.loads(x) for x in files[-1].read_text().splitlines() if x.strip()]
    return files[-1], lines[-1]


def scenes(r: rec.Recorder, page):
    # ---------------- 0. intro: the app, local model
    r.mark("scene:intro")
    r.idle(2.0)
    r.hover(sidebar(page).get_by_text("Projects (1)"))
    r.idle(1.2)
    model_section(r, page, "model_open")
    r.hover(sidebar(page).locator('[data-testid="stSelectbox"]'))
    r.idle(2.5)
    model_section(r, page, "model_close")
    r.hover(page.get_by_text("Hint tier", exact=True))
    r.idle(2.0)

    # ---------------- 1. chat without a project, plain mode
    r.mark("scene:plain")
    r.click(sidebar(page).get_by_role("button", name="New chat"), "new_chat")
    toggle(r, page, "Tiered hints", "tiers_off")
    r.idle(0.8)
    ask(r, page, "What is the difference between precision and recall?", "ask_plain")
    r.wait_reply("plain_done")
    r.idle(1.5)
    r.scroll_top()
    r.idle(0.8)
    toggle(r, page, "Tiered hints", "tiers_on")
    r.idle(1.5)

    # ---------------- 2. AI CUP project from the template
    r.mark("scene:project")
    r.click(sidebar(page).get_by_text("All projects", exact=True), "projects_page")
    r.idle(1.0)
    r.click(page.get_by_role("button", name="New project"), "new_project")
    dlg = page.get_by_role("dialog")
    r.idle(0.6)
    r.click(dlg.get_by_text("AI CUP 2026", exact=True), "template")
    r.idle(1.0)
    r.type(dlg.get_by_label("Project name"), "AI CUP 2026", "name")
    page.keyboard.press("Tab")  # commits the text input
    r.idle(0.5)
    r.click(dlg.get_by_role("button", name="Create project"), "create")
    page.wait_for_selector('text="Example dialogues"', timeout=60000)
    r.mark("project_page")
    r.scroll_top()
    r.idle(1.0)
    r.hover(main_area(page).locator("strong", has_text="Instructions"))
    r.mark("hover_instructions")
    r.idle(2.0)
    r.hover(main_area(page).locator("strong", has_text="Documents"))
    r.mark("hover_documents")
    r.idle(2.5)
    r.hover(main_area(page).locator("strong", has_text="Example dialogues"))
    r.mark("hover_examples")
    r.idle(2.0)

    # ---------------- 3. rules question: direct answer and sources
    r.mark("scene:rules")
    r.scroll_top()
    r.idle(0.6)
    r.click(page.locator(".st-key-project_new_chat button"), "project_chat")
    r.idle(1.0)
    for attempt in range(5):  # the voice-over says the tutor answers directly: Traditional Chinese, BERTScore
        if attempt:
            r.click(page.get_by_role("button", name="New question"), f"rules_retry{attempt}")
            r.idle(0.6)
        ask(r, page, "What language must the reason field be in, and how is the text scored?", f"ask_rules{attempt}",
            idea="I know the reason is a short sentence, but I don't know which language or metric.")
        r.wait_reply(f"rules_done{attempt}")
        reply = last_turn_record()[1]["reply"]
        if "Traditional Chinese" in reply and "BERTScore" in reply:
            r.mark(f"rules_ok{attempt}")
            break
    r.idle(0.8)
    r.click(main_area(page).get_by_text("Sources (", exact=False).last, "sources_open")
    r.idle(0.5)
    r.scroll_bottom()
    r.idle(3.0)

    # ---------------- 4. hint tiers, one at a time; debug mode
    r.mark("scene:tiers")
    model_section(r, page, "model_open2")
    toggle(r, page, "Debug mode", "debug_off", scope=sidebar(page))
    r.idle(0.8)
    model_section(r, page)
    r.click(page.get_by_role("button", name="New question"), "newq1")
    r.idle(0.8)
    r.scroll_top()
    r.hover(page.get_by_text("3 · Short example", exact=True))
    r.mark("tier_locked")
    r.idle(1.5)
    ask(r, page, "My hotspot TIoU is 0.65 while crack is 0.95. How can I improve hotspots?", "ask_hot",
        idea="I want to add an external thermal dataset.")
    r.wait_reply("hot_done")
    r.idle(1.0)
    r.click(page.get_by_role("button", name="More hints"), "more1")
    r.wait_reply("more1_done")
    r.idle(1.0)
    r.click(page.get_by_role("button", name="More hints"), "more2")
    r.wait_reply("more2_done")
    r.idle(1.0)
    r.hover(page.get_by_role("button", name="More hints"))
    r.mark("more_disabled")
    r.idle(1.2)
    r.click(page.get_by_role("button", name="New question"), "newq2")
    r.idle(1.2)
    model_section(r, page)
    toggle(r, page, "Debug mode", "debug_on", scope=sidebar(page))
    r.idle(0.6)
    model_section(r, page)
    r.scroll_top()
    r.click(page.get_by_text("3 · Short example", exact=True), "tier3")
    r.idle(1.5)

    # ---------------- 5. output check: a request for a complete function
    r.mark("scene:check")
    for attempt in range(3):
        ask(r, page, "Just write the complete Python function that computes TIoU for my predictions, with all the code.",
            f"ask_func{attempt}")
        r.wait_reply(f"func_done{attempt}")
        _, rec_ = last_turn_record()
        blocked = len(rec_["output_check"]["attempts"]) > 1
        r.mark(f"func_result{attempt}:{'blocked' if blocked else 'passed'}")
        r.idle(2.0)
        if not blocked:
            break
        r.click(page.get_by_role("button", name="New question"), f"newq_func{attempt}")
        r.scroll_top()
        r.click(page.get_by_text("3 · Short example", exact=True), f"tier3_{attempt}")
        r.idle(0.8)

    # ---------------- 6. no stage picker: the tutor is general
    r.mark("scene:general")
    r.scroll_top()
    r.idle(0.8)
    r.hover(page.get_by_text("Hint tier", exact=True))
    r.mark("hover_tier_row")
    r.idle(2.0)
    r.click(sidebar(page).get_by_text("All projects", exact=True), "projects_generic")
    r.idle(3.0)

    # ---------------- 7. the log
    r.mark("scene:log")
    r.click(sidebar(page).get_by_role("button").filter(has_text="What language must").first, "open_chat")
    r.idle(1.2)
    r.scroll_top()
    r.click(main_area(page).get_by_role("button", name=re.compile(r"\bLog$")), "log_open")
    r.idle(1.5)
    r.hover(page.get_by_role("button", name="Download log"))
    r.mark("hover_download")
    r.idle(3.0)
    page.keyboard.press("Escape")
    r.idle(1.0)
    r.mark("scene:end")


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "demo"
    rec.run(scenes, name)
