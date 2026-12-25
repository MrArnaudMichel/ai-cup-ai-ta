"""What the slide frame shows, on the camera timeline (seconds in raw/cam.mp4, from the Whisper word times).

screen: a span of the screen recording, from marker `from` to marker `to`; each anchor (time, marker) makes that
        on-screen action land on the word said at that time. zooms: (time, duration, rect in 1920x1080 px).
card:   an insert card (cards/<name>_<k>.png); `reveal` lists when each next element appears.
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_marks = [m for _, m in json.load(open(os.path.join(HERE, "screen", "demo", "meta.json")))["marks"]]


def last(prefix):
    """Index of the last attempt of a retried step (ask_rules0, ask_rules1, ...)."""
    n = [int(m[len(prefix):]) for m in _marks if m.startswith(prefix) and m[len(prefix):].isdigit()]
    return max(n) if n else 0


R = last("ask_rules")   # attempt that gave the direct answer
F = last("ask_func")    # attempt whose output check passed
RULES_FROM = "project_chat" if R == 0 else f"rules_retry{R}"
FUNC_FROM = f"ask_func{F}_typing"

# UI rectangles in the 1920x1080 screen frames (sidebar is 450 px wide; main column x 657-1713)
R_MODEL = (45, 690, 360, 250)        # Model section open: Ollama model selectbox
R_TOGGLE = (1490, 435, 260, 120)      # Tiered hints toggle (moves up when tiers go off)
R_TIERS = (640, 310, 580, 110)       # Hint tier selector (top of a chat)
R_BOTTOM = (1380, 740, 360, 70)       # More hints / New question
R_DIALOG = (400, 100, 1100, 420)      # New project dialog: template pills and project name
R_SIDE = (1400, 150, 330, 780)        # project page: instructions, documents, examples
R_REPLY = (700, 270, 1020, 200)      # rules reply: the Traditional Chinese / BERTScore sentences
R_CODE = (700, 170, 1020, 190)        # tier-3 reply: the short code example
R_META = (720, 540, 760, 60)          # caption under the reply: tier, model, latency, output check
R_SOURCES = (700, 290, 1020, 120)    # an expanded source: passage id and text
R_LOG = (1180, 150, 560, 350)        # Log popover

VISUALS = [
    # 1 · a general AI TA
    dict(at=4.3, kind="screen", **{"from": "scene:intro", "to": "scene:plain"},
         anchors=[(12.4, "model_open"), (15.6, "model_close")], zooms=[(12.7, 2.7, R_MODEL)]),
    dict(at=20.9, kind="card", name="principles", reveal=[24.4, 25.9, 27.7]),
    dict(at=32.8, kind="screen", **{"from": "scene:plain", "to": "scene:project"},
         anchors=[(33.4, "new_chat"), (36.8, "tiers_off"), (38.3, "ask_plain"), (47.2, "plain_done"),
                  (62.6, "tiers_on")],
         zooms=[(36.6, 1.8, R_TOGGLE)]),
    # 2 · projects and RAG
    dict(at=68.3, kind="screen", **{"from": "scene:project", "to": "hover_documents"},
         anchors=[(69.1, "projects_page"), (70.5, "new_project"), (80.8, "create"),
                  (81.4, "hover_instructions"), (84.0, "hover_documents")],
         zooms=[(74.6, 5.8, R_DIALOG), (81.2, 3.9, R_SIDE)]),
    dict(at=85.3, kind="card", name="rag", reveal=[85.4, 90.8, 96.0, 97.6, 98.4]),
    # 3 · a rules question
    dict(at=103.4, kind="screen", **{"from": RULES_FROM, "to": "scene:tiers"},
         anchors=[(103.6, RULES_FROM), (104.4, f"ask_rules{R}_idea"), (108.9, f"ask_rules{R}"),
                  (112.8, f"rules_done{R}"), (117.7, "sources_open")],
         zooms=[(119.5, 4.0, R_REPLY), (124.6, 3.6, R_SOURCES)]),
    # 4 · hint tiers
    dict(at=134.2, kind="screen", **{"from": "newq1", "to": "more1"},
         anchors=[(134.8, "ask_hot"), (139.4, "hot_done"), (143.2, "more1")], zooms=[(143.0, 1.4, R_BOTTOM)]),
    dict(at=144.4, kind="card", name="tiers", reveal=[144.8, 146.5, 148.1]),
    dict(at=149.9, kind="screen", **{"from": "more1_done", "to": "more2_done"},
         anchors=[(153.0, "more2"), (156.0, "more2_done")], zooms=[(156.1, 3.8, R_CODE)]),
    dict(at=160.4, kind="screen", **{"from": "tier_locked", "to": "ask_hot_idea"}, zooms=[(160.6, 4.3, R_TIERS)]),
    dict(at=165.0, kind="screen", **{"from": "more2_done", "to": "tier3"},
         anchors=[(166.0, "more_disabled"), (167.5, "newq2"), (174.1, "debug_on"), (175.6, "tier3")],
         zooms=[(165.2, 2.0, R_BOTTOM), (175.4, 2.4, R_TIERS)]),
    dict(at=182.6, kind="card", name="debug_json", reveal=[184.4]),
    # 5 · output check
    dict(at=190.7, kind="screen", **{"from": FUNC_FROM, "to": f"func_done{F}"}, anchors=[(194.0, f"ask_func{F}")]),
    dict(at=196.4, kind="card", name="check", reveal=[198.3, 200.2, 201.7, 204.1, 206.0, 207.9, 210.8]),
    dict(at=231.7, kind="screen", **{"from": f"func_done{F}", "to": "scene:general"}, zooms=[(232.0, 2.8, R_META)]),
    dict(at=234.8, kind="card", name="blocked", reveal=[237.2, 238.1, 239.1]),
    # 6 · generic design and the log
    dict(at=242.5, kind="screen", **{"from": "scene:general", "to": "scene:log"},
         anchors=[(243.3, "hover_tier_row"), (245.8, "projects_generic")], zooms=[(243.2, 2.2, R_TIERS)]),
    dict(at=260.2, kind="card", name="record", reveal=[262.6, 264.2, 264.8, 265.6, 266.4, 268.3, 269.3, 270.1, 270.9]),
    dict(at=272.3, kind="screen", **{"from": "scene:log", "to": "scene:end"},
         anchors=[(273.4, "log_open"), (276.6, "hover_download")], zooms=[(275.4, 2.8, R_LOG)]),
    dict(at=278.3, kind="card", name="tamper", reveal=[279.4, 280.6]),
    # 7 · summary
    dict(at=289.5, kind="card", name="recap", reveal=[293.6, 297.1, 299.6, 301.9, 304.2]),
]
