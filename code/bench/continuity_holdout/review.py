"""Verify the frozen mixed-surface journal without starting the application."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "acceptance"))
from report import describe

SEAL = "f3bc5fdcb3983b7e89c0f5afef58360d467efd84041748b739a2bc81c03201b6"
FILES = ("held.py", "atelier.py", "draft.py", "score.py", "sound.py")


def verify(path):
    reservation = (HERE / "evidence/reservation.txt").read_bytes()
    if sha256(reservation).hexdigest() != SEAL:
        raise ValueError("Reservation changed")
    meta = json.loads(path.with_suffix(".manifest.json").read_bytes())
    journal = path.read_bytes()
    if not meta["complete"] or sha256(journal).hexdigest() != meta["sha256"]:
        raise ValueError("Incomplete or corrupt run")
    for name in FILES:
        digest = sha256((HERE / name).read_bytes()).hexdigest()
        if f"{name} {digest}" not in reservation.decode().splitlines() or meta["harness"][name] != digest:
            raise ValueError(f"{name} differs from reservation")
    rows = [json.loads(line) for line in journal.splitlines()]
    if [row["case"]["key"] for row in rows] != meta["cases"]:
        raise ValueError("Tasks differ from manifest")
    clips = {r["case"]["key"]: r["clips"] for r in rows}
    if not (clips["b31"][0] == clips["b32"][0] == clips["b33"][1]
            and clips["q41"][0] == clips["q42"][0]):
        raise ValueError("Matched commands had different PCM")
    return rows


def summary(rows):
    print("All delays in ms relative to end of speech, negative means during speech")
    during = []
    for row in rows:
        key = row["case"]["key"]
        end = row["speech_end"]
        sent = [round(t - end) for t, event, op in row["events"] if event == "sent"]
        during.extend((key, op) for t, event, op in row["events"] if event == "sent" and t < end)
        paint = [round(t - end) for t in row["times"]]
        state = "pass" if row["ok"] else "fail"
        print(f"{key} {state:<4} sent {sent!s:<15} visible {paint!s:<15}",
              "observed", row["route"], "approval attempts", len(row["attempts"]))
    for name, prefix in (("Brave", "b"), ("Qt", "q"), ("All", "")):
        describe(name, [row for row in rows if row["case"]["key"].startswith(prefix)])
    for metric in ("blocked", "faults", "extra", "timeout", "early"):
        print(metric, [row["case"]["key"] for row in rows if row.get(metric)])
    print("Dispatched during speech", during)
    print("Improper approval", [row["case"]["key"] for row in rows if not row["clean_prompts"]])
    print("Audio incomplete", [row["case"]["key"] for row in rows if not row["full_audio"]])
    print("Frame totals", [sum(row["frames"][i] for row in rows) for i in range(3)])
    changes = [r["times"][0] - r["speech_end"] for r in rows if r["ok"] and r["times"]]
    if changes:
        print("First visible after all speech on successful changes, median ms", round(median(changes), 1))


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "evidence/trial-1798433028019654300.jsonl"
    summary(verify(path))
