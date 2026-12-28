"""Verify the frozen browser trial without running the speech or UI stack."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
SEAL = "224533361c6c61cf4877828be39b4f65c6cc0bf8450a786dc72274b0bbb299c1"
FILES = ("route.py", "brochure.py", "score.py", "sound.py")


def verify(path):
    reservation = (HERE / "evidence/reservation.txt").read_bytes()
    if sha256(reservation).hexdigest() != SEAL:
        raise ValueError("Reservation changed")
    meta = json.loads(path.with_suffix(".manifest.json").read_bytes())
    data = path.read_bytes()
    if not meta["complete"] or sha256(data).hexdigest() != meta["sha256"]:
        raise ValueError("Incomplete or corrupt run")
    for name in FILES:
        digest = sha256((HERE / name).read_bytes()).hexdigest()
        if f"{name} {digest}" not in reservation.decode().splitlines() or meta["harness"][name] != digest:
            raise ValueError(f"{name} differs from reservation")
    rows = [json.loads(line) for line in data.splitlines()]
    if [row["case"]["key"] for row in rows] != meta["cases"]:
        raise ValueError("Tasks differ from manifest")
    indexed = {row["case"]["key"]: row for row in rows}
    for idx in range(51, 57):
        row = indexed[f"b{idx}"]
        clips = row["clip_info"]
        if not (row["one_take"] and len(clips) == 1 and clips[0]["chunks"] == 1
                and clips[0]["duration_ms"] == row["speech_end"] and row["case"]["gap"] == 0):
            raise ValueError("Unexpected clip boundary")
    if not (indexed["b57"]["clip_info"][0] == indexed["b58"]["clip_info"][0]
            == indexed["b60"]["clip_info"][1]):
        raise ValueError("Command audio differed")
    if indexed["b61"]["pcm_sha256"] != indexed["b62"]["pcm_sha256"]:
        raise ValueError("Fact and missing-fact audio differed")
    return rows


def issued(row):
    return [t for t, name, data in row["events"] if name == "sent"]


def summary(rows):
    print("Times in ms relative to speech end. Negative values mean during speech.")
    for row in rows:
        key = row["case"]["key"]
        end = row["speech_end"]
        times = [round(t - end) for t in issued(row)]
        visible = [round(t - end) for t in row["times"]]
        status = "pass" if row["ok"] else "fail"
        quiet = max(c["longest_quiet_ms"] for c in row["clip_info"])
        print(f"{key} {row['browser']:6} {status} quiet {quiet:3} "
              f"sent {times!s:21} visible {visible!s:21}", row["route"])
    for category, group in (
        ("Chrome", [r for r in rows if r["browser"] == "Chrome"]),
        ("Brave", [r for r in rows if r["browser"] == "Brave"]),
        ("Continuous", [r for r in rows if r["one_take"]]),
        ("Combined", rows),
    ):
        actions = [r for r in group if r["case"]["transitions"]]
        abstain = [r for r in group if not r["case"]["transitions"]]
        passed = [r for r in actions if r["ok"]]
        print(category, "changed", len(passed), "/", len(actions),
              "declined", sum(r["ok"] for r in abstain), "/", len(abstain))
        if passed:
            first = [r["times"][0] - r["speech_end"] for r in passed]
            last = [r["times"][-1] - r["speech_end"] for r in passed]
            print("  median first and last visible vs speech end", round(median(first), 1),
                  round(median(last), 1), "early successful", sum(t < 0 for t in first))
    for metric in ("attempted", "reviews", "blocked", "faults", "extra", "timeout", "early"):
        print(metric, [row["case"]["key"] for row in rows if row.get(metric)])
    delays = [t - r["speech_end"] for r in rows for t in issued(r)]
    print("Dispatched during speech", sum(t < 0 for t in delays), "of", len(delays))
    print("Audio incomplete", [row["case"]["key"] for row in rows if not row["full_audio"]])
    print("Frame totals", [sum(row["frames"][i] for row in rows) for i in range(3)])
    print("Max age and producer lag, ms",
          *(round(max(r[field] for r in rows), 1) for field in ("peak_age_ms", "peak_lag_ms")))


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "evidence/trial-1798435722184183200.jsonl"
    summary(verify(path))
