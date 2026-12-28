"""Verify and summarize the synthetic Brave journal without loading the app."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "acceptance"))
from report import describe


def review(path):
    meta = json.loads(path.with_suffix(".manifest.json").read_bytes())
    data = path.read_bytes()
    if not meta["complete"] or sha256(data).hexdigest() != meta["sha256"]:
        raise ValueError("Incomplete or changed journal")
    rows = [json.loads(line) for line in data.splitlines()]
    if meta["cases"] != [row["case"]["key"] for row in rows]:
        raise ValueError("Case list does not match the recorded run")
    for name in ("pages.py", "requests_blind.py", "score.py"):
        if sha256((HERE / name).read_bytes()).hexdigest() != meta["harness"][name]:
            raise ValueError(f"{name} differs from the original run")
    for row in rows:
        case = row["case"]
        expected = " ".join(case["transitions"]) or "-"
        seen = " ".join(row.get("route", [])) or "-"
        state = "pass" if row["ok"] else row.get("kind", "fail")
        print(f"{case['key']} {state:<10} expected {expected:<13} observed {seen}")
    describe(meta["browser"], rows)
    for metric in ("blocked", "faults", "extra", "timeout", "early"):
        print(metric, [row["case"]["key"] for row in rows if row.get(metric)])
    print("Audio incomplete", [row["case"]["key"] for row in rows if row.get("full_audio") is False])


if __name__ == "__main__":
    review(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "evidence/trial-1798427937875655700.jsonl")
