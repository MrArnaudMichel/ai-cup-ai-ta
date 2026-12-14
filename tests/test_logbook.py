import json

from tutor import logbook


def test_chain_survives_restart_and_detects_edits(tmp_path):
    log = logbook.Logbook(tmp_path, "t")
    log.append("turn", stage="2. Data", tier=1, question="q1", reply="r1")
    log.append("turn", stage="2. Data", tier=2, question="q2", reply="r2")
    logbook.Logbook(tmp_path, "t").append("new_question", stage="2. Data")  # resumes the same chain
    assert logbook.verify(log.path) == (True, "3 records, chain intact")

    lines = log.path.read_text(encoding="utf-8").splitlines()
    record = json.loads(lines[1]) | {"reply": "edited"}
    log.path.write_text("\n".join([lines[0], json.dumps(record), lines[2]]) + "\n", encoding="utf-8")
    ok, msg = logbook.verify(log.path)
    assert not ok and "record 2" in msg


def test_deleted_record_is_detected(tmp_path):
    log = logbook.Logbook(tmp_path, "t")
    for i in range(3):
        log.append("turn", question=f"q{i}")
    lines = log.path.read_text(encoding="utf-8").splitlines()
    log.path.write_text("\n".join([lines[0], lines[2]]) + "\n", encoding="utf-8")
    assert not logbook.verify(log.path)[0]
