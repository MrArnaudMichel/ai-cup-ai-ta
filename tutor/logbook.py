"""Append-only, hash-chained conversation log (JSON Lines).

Every record stores the SHA-256 of the previous record, so editing, deleting or reordering any line
breaks the chain and `verify()` reports it. The app only ever opens log files in append mode.

    python -m tutor.logbook verify logs/<file>.jsonl
"""

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

GENESIS = "0" * 64


def _digest(record: dict) -> str:
    body = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


class Logbook:
    def __init__(self, folder: Path, session_id: str):
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / f"chat_{session_id}.jsonl"
        self.session_id = session_id
        self.seq, self.prev = 0, GENESIS
        if self.path.exists():  # resume the chain after a Streamlit restart
            for rec in read(self.path):
                self.seq, self.prev = rec["seq"], rec["hash"]

    def append(self, event: str, **fields) -> dict:
        record = {
            "seq": self.seq + 1,
            "time": datetime.now().astimezone().isoformat(timespec="seconds"),
            "session": self.session_id,
            "event": event,
            **fields,
            "prev_hash": self.prev,
        }
        record["hash"] = _digest(record)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        self.seq, self.prev = record["seq"], record["hash"]
        return record


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def verify(path: Path) -> tuple[bool, str]:
    prev, n = GENESIS, 0
    for n, rec in enumerate(read(path), start=1):
        stored = rec.pop("hash", None)
        if rec.get("prev_hash") != prev:
            return False, f"record {n}: chain broken (a record was removed, reordered or edited before it)"
        if rec.get("seq") != n:
            return False, f"record {n}: unexpected sequence number {rec.get('seq')}"
        if _digest(rec) != stored:
            return False, f"record {n}: content was modified"
        prev = stored
    return True, f"{n} records, chain intact"


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "verify":
        sys.exit("usage: python -m tutor.logbook verify <log.jsonl>")
    ok, msg = verify(Path(sys.argv[2]))
    print(("OK: " if ok else "TAMPERED: ") + msg)
    sys.exit(0 if ok else 1)
