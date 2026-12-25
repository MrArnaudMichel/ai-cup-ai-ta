"""Terminal insert cards built from real files and real command output (run from HW8/ after scenes.py).

blocked:    a turn from the benchmark log where the output check blocked the first draft
debug_json: the tier and debug_mode fields of the demo log's tier-3 turn
record:     the last demo turn, as `python -m json.tool` prints it
tamper:     `logbook verify` on the demo log, then on a copy edited with sed
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import cards

HW8 = Path(__file__).resolve().parent.parent
VID = HW8 / "video"
INK, VIO, GREY, GREEN, RED, ORA = cards.INK, cards.VIO, cards.GREY, cards.GREEN, cards.RED, cards.ORA


def cut(s, n):
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1] + "…"


def blocked():
    path = HW8 / "benchmark" / "stage2" / "chat_tutor_v2.jsonl"
    for line in path.open():
        r = json.loads(line)
        att = (r.get("output_check") or {}).get("attempts", [])
        if att and not att[0]["passed"] and att[-1]["passed"]:
            break
    else:
        sys.exit("no blocked-then-passed turn in " + str(path))
    draft = att[0]["reply"]
    code = draft[draft.index("```python"):].split("\n")[1:4]
    lines = [
        ("benchmark/stage2/chat_tutor_v2.jsonl (shortened)", INK),
        (f'turn {r["turn"]} · tier {r["tier"]} · {r["model"]} · "{cut(r["message"], 44)}"', GREY),
        ("", INK),
        ("attempt 1 · passed: false", RED),
        *[("    " + c, INK) for c in code],
        (f'reasons: {att[0]["reasons"]}', RED),
        ("", INK),
        (f"attempt {att[-1]['attempt']} · passed: true", GREEN),
        ("    " + cut(att[-1]["reply"], 150), INK),
    ]
    n0, n1, n2 = 3, 4 + len(code), 5 + len(code)
    return ("05 · OUTPUT CHECK", "A blocked draft, from my tests", 9, lines, [n0, n1, n2, len(lines)])


def demo_log():
    logs = sorted((VID / "demo_data" / "logs").glob("*/*.jsonl"), key=lambda p: p.stat().st_size)
    return logs[-1]


def turns(path):
    return [r for r in map(json.loads, path.open()) if r.get("event") == "turn"]


def debug_json(path):
    r = [t for t in turns(path) if t.get("tier") == 3 and t.get("debug_mode")][-1]
    lines = [(f"$ grep '\"tier\": 3' {path.parent.name}/{path.name} | tail -n 1 | python -m json.tool", INK),
             ("{", INK),
             (f'    "time": "{r["time"]}",', GREY),
             (f'    "tier": {r["tier"]},', VIO),
             (f'    "debug_mode": {json.dumps(r["debug_mode"])},', ORA),
             (f'    "question": "{cut(r["question"], 70)}",', GREY),
             ("    …", GREY)]
    return ("04 · HINT TIERS", "Debug mode is in the log", 7, lines, [1, len(lines)])


def record(path):
    r = [t for t in turns(path) if t.get("student_idea")][-1]  # the voice-over names "my idea"
    oc = r.get("output_check") or {}
    passed = all(a.get("passed", True) for a in oc.get("attempts", [])[-1:])
    lines = [(f"$ sed -n {r['seq']}p {path.parent.name}/{path.name} | python -m json.tool", INK),
             ("{", INK),
             (f'    "time": "{r["time"]}",', INK),
             (f'    "project": "{r.get("project", r.get("stage", ""))}",', INK),
             (f'    "tier": {r["tier"]},', INK),
             (f'    "debug_mode": {json.dumps(r.get("debug_mode"))},', INK),
             (f'    "student_idea": "{cut(r.get("student_idea", ""), 70)}",', VIO),
             (f'    "question": "{cut(r["question"], 70)}",', INK),
             (f'    "reply": "{cut(r["reply"], 70)}",', INK),
             (f'    "output_check": {{"attempts": [{{"passed": {json.dumps(passed)}, …}}]}},', GREEN),
             (f'    "prev_hash": "{r["prev_hash"][:12]}…", "hash": "{r["hash"][:12]}…"', GREY)]
    return ("06 · THE LOG", "One JSON line per turn", 12, lines, [1, 2, 3, 4, 5, 6, 7, 8, 9, len(lines)])


def tamper(path):
    def run(cmd):
        p = subprocess.run(cmd, shell=True, cwd=HW8, capture_output=True, text=True)
        return (p.stdout + p.stderr).strip()

    rel = path.relative_to(HW8)
    copy = Path("/tmp") / "edited.jsonl"
    shutil.copy(path, copy)
    ok = run(f"uv run python -m tutor.logbook verify {rel}")
    run(f"sed -i '1s/\"question\": \"/\"question\": \"EDITED /' {copy}")
    bad = run(f"uv run python -m tutor.logbook verify {copy}")
    copy.unlink()
    short = f"{path.parent.name}/{path.name}"
    lines = [(f"$ python -m tutor.logbook verify {short}", INK), (ok, GREEN), ("", INK),
             (f"$ cp {short} edited.jsonl", INK),
             ("$ sed -i '1s/\"question\": \"/\"question\": \"EDITED /' edited.jsonl", INK), ("", INK),
             ("$ python -m tutor.logbook verify edited.jsonl", INK), (bad, RED)]
    return ("06 · THE LOG", "Edit one line, and verify fails", 13, lines, [2, 5, len(lines)])


if __name__ == "__main__":
    log = demo_log()
    specs = {"blocked": blocked(), "debug_json": debug_json(log), "record": record(log), "tamper": tamper(log)}
    for name, s in specs.items():
        print(name, "·", s[3][-1][0] if name == "tamper" else len(s[3]), "lines")
    print(cards.build(VID / "cards", specs))
