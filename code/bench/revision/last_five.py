"""Recount the five released installed-EXE ledgers. Standard library only."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
# Each frozen summary binds its receipt bytes and the original normalization tags.
SUMMARIES = {
    "lantern": "30851337329284aa1f8ec07c76b26dc3c9219e3e4d9aef50ccc4970fb223902a",
    "gale": "4e4e26635d68910e23504497ee9c0534917d04c1c3dc5285db76dd19fc12b282",
    "ripple": "ee7ebcf18abc76dbb13ecebacef4ad32e939dd678b5295ae2980d09c496b161f",
    "cirrus": "6de89eaad6be6c290766d362d27823a292cf4cf2160e45a6f163ab25d398b6b3",
    "drift": "ae56cafb7e53512208efad54f01642ed32616196f0e5f54880e058d0507495c0",
}


def recount(name):
    root = ROOT / (name + "_holdout")
    trial = root / "evidence" / "trial"
    raw = (trial / "summary.json").read_bytes()
    assert sha256(raw).hexdigest() == SUMMARIES[name]
    summary = json.loads(raw)
    ledger = (trial / "receipts.jsonl").read_bytes()
    digest = sha256(ledger).hexdigest()
    assert digest == summary["sha256"] and digest in (root / "results.md").read_text("utf8")
    rows = [json.loads(line) for line in ledger.splitlines()]
    assert not summary["probe"] and [r["key"] for r in rows] == summary["keys"]
    assert len(set(summary["keys"])) == len(rows) == len(summary["tags"])
    counts = Counter(planned=len(rows))
    for r in rows:
        key = r["key"]
        tags = summary["tags"][key]
        negative = r["group"] in {"withdraw", "report", "other"}
        counts["positive_planned"] += not negative
        if r.get("kind") == "dependency":
            assert tags == ["dependency"] and not negative and not r["ok"] and "events" not in r
            print(key, "unplayed")
            continue
        assert r["gesture_ok"] and r["full_audio"] and len(set(r["frames"])) == 1
        counts["played"] += 1
        counts["passes"] += r["ok"]
        exact = "final_text_difference" not in tags
        counts["matched"] += exact
        yes = sum(answer is True for _, _, answer in r["reviews"])
        counts["confirmations"] += yes
        counts["blocked"] += bool(r["blocked"])
        counts["extra"] += r["extra"]
        counts["wrong"] += bool(r.get("wrong_motion") or r.get("wrong_selection"))
        first = min(r["times"], default=None)
        assert (first is None) == (r["first_visible_ms"] is None)
        if first is not None:
            assert abs(first - r["speech_end"] - r["first_visible_ms"]) < .01
        early = first is not None and first < r["speech_end"]
        assert early == r["early"]
        counts["early"] += early
        if negative:
            assert not (r["attempt_count"] or r["sent"] or r["reviews"] or r["times"])
            assert not r["route"] and r.get("answer_visible_ms") is None
            counts["negative"] += 1
            counts["abstained"] += r["ok"]
            continue
        counts["positive"] += 1
        counts["exact_positive"] += exact
        counts["exact_miss"] += exact and not r["ok"]
        counts["complete"] += r["ok"]
        counts["assisted" if yes else "without_yes"] += r["ok"]
        counts["chrome" if key.startswith("b") else "qt"] += 1
        if r["ok"]:
            assert first is not None and bool(yes) == key.startswith("q")
        if r.get("required_tabs"):
            counts["visit_needed"] += 1
            if r["observed_tabs"]:
                assert r["observed_tabs"] == r["required_tabs"] and r["document_ok"]
                assert r["document_route"][:1] == r["required_tabs"]
                counts["arrived"] += 1
                counts["visit_complete"] += r["ok"]
                counts["partial_visit"] += not r["ok"]
            else:
                assert not r["ok"]
        if r["group"] in {"current", "follow", "local", "retrieve"}:
            kind = "remote_fact" if r.get("required_tabs") else "local_fact"
            counts[kind] += 1
            counts[kind + "_complete"] += r["ok"]
        if first is not None and not r["ok"]:
            print(key, "partial", r["route"], "confirmed", yes)
            counts["partial"] += 1
        if r["reviews"] or r["blocked"]:
            print(key, "confirmations", yes, "complete", r["ok"], "blocked", r["blocked"])
    assert counts["passes"] == summary["passed"] == counts["complete"] + counts["abstained"]
    assert counts["played"] == summary.get("presented", len(rows))
    assert counts["matched"] == summary.get("matched", counts["matched"])
    return counts


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization so evidence checks remain enabled.")
    runs = {name: recount(name) for name in SUMMARIES}
    print("metric", *runs, "total", sep="\t")
    for metric in sorted(set().union(*runs.values())):
        values = [c[metric] for c in runs.values()]
        print(metric, *values, sum(values), sep="\t")
