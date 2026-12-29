# Addressing the active window

**Failed.** [Protocol](README.md) first execution, runtime
28f9ff611d4b1f3124e8164f8873ba42cf2dc225. The E4B Vulkan and E5
text-only screen stopped at the dispatch entry. It supplied only the
utterance to the speech checks, with an inert controls scene for
planning. It could not actually resize any window. No ASR, UIA,
alternate reading, review or visual verification.

| Expected | Minimize | Maximize | Restore | Declined |
|---|---:|---:|---:|---:|
| Minimize | 5 | 0 | 0 | 1 |
| Maximize | 0 | 4 | 0 | 2 |
| Restore | 0 | 0 | 6 | 0 |
| No change to this window | 2 | 0 | 3 | 37 |

All 60 results were present. Median 2904.94 ms across positives
and negatives. Three refused positives, no wrong nonempty result
among the 18 positives. Five wrong nonempty results among the
42 negatives. These involved all windows, an inactive minimized
window, a positional reference and an explicit title. Agreement
on a verb and one additional foreground question are insufficient
to bind a window. Keep this failure when adding a review. A review
does not make the underlying language decision correct.

Local .local/independent/window-target-first/results.jsonl SHA-256
1fe0bb1d9fca7afbda7839c9cd77903074ea37ff9bd5a1ed46f93565db0bb8b5.
Use run.py --audit --freeze with the above commit in its matching
checkout and --out window-target-first to validate the ledger.
