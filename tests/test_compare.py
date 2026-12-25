from compare import complete_turns


def rec(qid, turn):
    return {"id": qid, "turn": turn}


def test_interrupted_attempts_do_not_count_as_a_complete_question():
    interrupted = [rec("M1", 1), rec("M1", 2), rec("M1", 1)]
    assert len(complete_turns(interrupted, "M1", 3)) == 0
    records = [*interrupted, rec("M1", 1), rec("M1", 2), rec("M1", 3), rec("R2", 1)]
    assert complete_turns(records, "M1", 3) == records[3:6]
    assert complete_turns(records, "R2", 1) == records[6:]
