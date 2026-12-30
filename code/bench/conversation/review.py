"""Verify the sealed synthetic Qt results without importing the application."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "acceptance"))
from report import describe

SEAL = "6adef33a4163503262de15465680c0506768d42bda29435692f6db28527bcfc4"


def verify(path):
    reservation = (HERE / "evidence/reservation.txt").read_bytes()
    if sha256(reservation).hexdigest() != SEAL:
        raise ValueError("Reservation changed")
    meta = json.loads(path.with_suffix(".manifest.json").read_bytes())
    journal = path.read_bytes()
    if not meta["complete"] or sha256(journal).hexdigest() != meta["sha256"]:
        raise ValueError("Incomplete or corrupt run")
    for name in ("hidden.py", "repertoire.py", "score.py"):
        digest = sha256((HERE / name).read_bytes()).hexdigest()
        if f"{name} {digest}" not in reservation.decode().splitlines() or meta["harness"][name] != digest:
            raise ValueError(f"{name} differs from reservation")
    rows = [json.loads(line) for line in journal.splitlines()]
    if [row["case"]["key"] for row in rows] != meta["cases"]:
        raise ValueError("Tasks differ from manifest")
    return rows


def summarize(rows):
    for row in rows:
        case = row["case"]
        expected = " ".join(case["transitions"]) or "-"
        seen = " ".join(row.get("route", [])) or "-"
        state = "pass" if row["ok"] else row.get("kind", "fail")
        approvals = sum(answer for _, _, answer in row.get("reviews", []))
        print(f"{case['key']} {state:<10} expected {expected:<19} observed {seen:<19} approvals {approvals}")
    describe("Qt", rows)
    for metric in ("blocked", "faults", "extra", "timeout", "early"):
        print(metric, [row["case"]["key"] for row in rows if row.get(metric)])
    print("Audio incomplete", [row["case"]["key"] for row in rows if row.get("full_audio") is False])
    related = [row for row in rows if row["case"]["key"] in ("q22", "q24", "q25") and "before" in row]
    if len(related) == 3:
        print("Same PCM", len({row["pcm_sha256"] for row in related}) == 1)
        keys = ("checked", "route", "order", "routes")
        print("Same selections and layout", all(row["before"][key] == related[0]["before"][key]
                                                for row in related for key in keys))
        print("Focus before follow-up", [row["before"]["focus"] for row in related])
        print("Previous session memory supplied", [row["previous"] for row in related])
    else:
        print("Incomplete comparison", len(related), "of 3")


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "evidence/trial-1798430287493193000.jsonl"
    summarize(verify(path))
