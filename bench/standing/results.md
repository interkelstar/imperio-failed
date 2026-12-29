# Candidate survival after the speaker finishes

**Reject.** The classifier was fast but it did not meet either quality
criterion, even with exact annotated candidate boundaries. Among the
80 requests that still applied it confidently discarded 26 in 23 of
the 60 actionable utterances. Conversely it confidently retained five
of the 60 retired or unassigned requests.

[Training annotations for reported speech](reports.jsonl) at 3801716,
[protocol](protocol.md) and implementation at c069a4d, [disclosure](../standing_holdout/reservation.md)
at 98ac005. An independent reader noticed that the process observer's
directory could shadow the standard library profile module. Importing
cProfile failed without loading any weights. fc09808 removed the
extra search path after importing the observer. The import then passed.
No change to the protocol, scoring, model or data. The first and only
fit used that correction. All 100 test texts passed the disjointness
checks. No normalized candidate matched a training candidate.

## Paired decisions

One turn with two candidates needs both right. Raw decisions use 0.5.
Strong decisions use 0.85 and 0.15. An unresolved turn is a miss.
A confident error can occur alongside an unresolved decision.

| Turns | Raw exact | Strong exact | Any strong error | False veto |
|---|---:|---:|---:|---:|
| Single, 20 | 12 | 12 | 7 | 7 |
| Addition, 20 | 13 | 9 | 7 | 7 |
| Repair, 20 | 9 | 8 | 10 | 9 |
| Cancellation, 20 | 17 | 16 | 2 | 0 |
| Report, 20 | 19 | 17 | 1 | 0 |
| All, 100 | 70 | 62 | 27 | 23 |

Of the 140 pairs, 106 correct at 0.5, 96 strong correct, 31 strong
wrong and 13 unresolved. Just 8/20 strong repairs against 15 required,
31 strong errors against zero allowed. 33/40 strong correctly rejected
controls against 36 required. Spurious vetoes on 23 turns against one
allowed. CPU median 12.537 ms, p95 15.364 ms for one pair. This excludes
any cost of producing the candidate. A repeat verification of the
installer overlapped part of training but ended before scoring.

## Limited opportunities on actual proposals

Of 24 [Strata](../strata/results.md) clips only eight had a current
active proposal covering a proper prefix of the final reading before
release. There were nine distinct prefixes. Only four matched their
full first part. The other five mixed shorter and longer material.
Do not score those against the first part's intention.

* Compound 4 retained the first part, 0.9993.
* Repair 18 rejected it, 0.00012.
* Cancellation 21 rejected it, 0.000094.
* Cancellation 16 retained the withdrawn request, 0.9951, despite
  seeing the final words. This prefix cannot justify dispatch.

No candidate extraction, model permission, active listener or change
to the installed product. The held test contained words and privileged
spans. The secondary test used archived synthetic speech hypotheses.

[Recount](recount.py) verifies the files and reassembles decisions
from the tags, local scores and thresholds. Run with the isolated
development interpreter. Console .local/independent/standing36/standing.txt.
Raw result .local/standing-ne8wm_k7/result.json SHA-256
fb55b92293de57231c2f921ac4a755519a3e2d54b159307eb73d80d9eb49976a.
