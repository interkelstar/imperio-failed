# When an early operation was still possible

This read-only reconstruction uses five published installed synthetic trials,
each from a different build. The scripts use only Python's standard library.

~~~powershell
.local\py\python.exe -I -B -X utf8 bench\timeline\replay.py
.local\py\python.exe -I -B -X utf8 bench\timeline\test_replay.py
~~~

[The script](replay.py) pins each journal by filename and SHA-256, checks
its manifest, ordering, audio completeness, end marker and independent early
verdict. The first native launch failed before a journal was recorded. Its
[error](../native_holdout/evidence/trial-1798442658236960200.error.json) is
outside the denominator. The five complete runs assigned 91 tasks. Of 69
positive requests, orbit b172 was blocked by the preceding failure and had
no playback. The other 68 and all 22 negative controls have timelines.

## Facts in the journals

**No pre-end dispatch report, observed postcondition or external early effect
in any of the 90 played tasks.** The terminal series also recorded zero early
movements with its separate sampling method. Of 68 positives, 43 had a timed
external change at some point, 39 started with the judge's intended transition
and 32 passed completely. Nineteen controls passed. One control (b142) had an
unwanted tab change after speech. Failures are retained.

Counts by positive task. Early means strictly before the synthetic speech end.
A pair is defined below. A later plan may also have an earlier counterpart.

| Journal | Played | Any early plan | First class matches early | Pair | Matches at/after end | Correct first external transition | Full pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Native](../native_holdout/evidence/trial-1798442736925000000.jsonl) | 11 | 1 | 0 | 0 | 7 | 7 | 6 |
| [Terminal](../terminal_holdout/evidence/trial-1798444716210181700.jsonl) | 13 | 1 | 1 | 0 | 7 | 7 | 6 |
| [Session](../session_holdout/evidence/trial-1798446304712389600.jsonl) | 15 | 4 | 2 | 1 | 8 | 8 | 6 |
| [Link](../link_holdout/evidence/trial-1798447900681267100.jsonl) | 15 | 2 | 2 | 1 | 10 | 9 | 9 |
| [Orbit](../orbit_holdout/evidence/trial-1798450297911468300.jsonl) | 14 | 0 | 0 | 0 | 10 | 8 | 5 |
| Total | 68 | 8 | 5 | 2 | 42 | 39 | 32 |

The independent judge supplies the first transition, never a keyword, target
number, model judgment or achieved outcome. A destination in the initial
browser order implies an existing tab (37), allowing tab, relative or absolute
selection and history return for this coarse count. Open, switch and new are
different classes even if a later scope check could reinterpret them.
The other browser transitions require down (7), bottom for end (4) or
read/find for fact (8). Native signed state changes require check (7) or
uncheck (3). An unsigned native route requires selection (2). The first raw
operation alone is scored, so an incorrect destination or a subsequent Wait
can still receive class credit. Forty-three positives had such a match at
any time. The median first match in those 43 was **804 ms after speech**.
Among 48 tab or motion requests it was 1046 ms after speech on 24 matches.
These medians omit never-matching requests.

A pair requires two consecutive completed plans reporting the same matching
first operation with a distinct newly published text between them. The middle
plan may be shared. Both q148 and q168 have a pair with a literal text extension.
Only q168 has two pairs. Its three check proposals precede the final corrected
target. No positive had four matching plans for two disjoint pairs. The two
cases are checkbox requests. No tab or movement case produced such a pair.

## How long was left?

Maximum time per case in ms. Headroom runs from a matching plan report to
speech end. Current stops earlier at changed text or a contradictory plan.
Paired starts at the second agreeing report and uses that same earlier cutoff.
Identical adjacent text publications do not reset the clock.

| Task | Matching reports | Pairs | Headroom | Current | Paired |
| --- | ---: | ---: | ---: | ---: | ---: |
| b115 | 1 | 0 | 1747.32 | 53.23 | — |
| q148 | 2 | 1 | 1124.00 | 352.56 | 44.71 |
| q149 | 1 | 0 | 205.67 | 186.94 | — |
| q167 | 1 | 0 | 158.81 | 123.87 | — |
| q168 | 3 | 2 | 1934.06 | 194.85 | 46.13 |

A negative control q105 (quotation) also had three check reports, with
203.94 ms left following a pair. Four controls had some early action proposal.
Repetition alone is unsafe. Even a perfectly recognized first class says
nothing about intent to act, a live target, quoting, corrections or consent.

### Counterfactual availability

Each cell counts cases with **strictly more** than the hypothesized delay
before the relevant cutoff, out of 68 positives / 48 tab or motion positives.
The first three rows measure available time after logged plans. Subsequent
rows optimistically assume correct reasoning from incomplete text. None
predicts successful actions.

| Starting event and conditions | 100 ms | 300 ms | 500 ms |
| --- | ---: | ---: | ---: |
| Matching plan, only speech end matters | 5 / 1 | 3 / 1 | 3 / 1 |
| Matching plan, current text interval | 4 / 0 | 1 / 0 | 0 / 0 |
| Paired matching plans, current interval | 0 / 0 | 0 / 0 | 0 / 0 |
| Any usable unsealed text publication | 68 / 48 | 66 / 47 | 31 / 24 |
| Extension with an earlier witness assumed free | 66 / 47 | 59 / 42 | 25 / 19 |
| Extension and earlier witness each fit that delay | 66 / 47 | 51 / 37 | 5 / 4 |
| Extension with a retrospectively lasting lexical prefix | 64 / 46 | 57 / 41 | 25 / 19 |
| Whole normalized final transcript already available | 0 / 0 | 0 / 0 | 0 / 0 |

An ASR interval runs to the next distinct text or speech end. The five-character
floor follows the current live planner. A later text extends an earlier one
literally with whitespace and lexical growth. The earlier witness can be any
previous usable text. A lasting prefix additionally requires all of its current
word tokens to remain the leading tokens of every later publication through
seal, ignoring punctuation, case and the Russian e/yo distinction. Even that
prefix may be a fragment or the superseded side of a correction. The test
cannot infer where the first request was semantically complete.

Across 756 usable positive intervals, median duration was 163.13 ms. Only
715, 162 and 37 intervals respectively survived the three delays. Negative
controls also supply many apparent opportunities, with two slots in 22, 18
and 1 of 22 cases respectively. A long interval somewhere in an utterance
is weak evidence of useful time at the intended decision.

## Interpretation and priority

Plan events report completed arrays. The scorer did not log streamed
first-tool times, source revision IDs, acoustic epochs, target readiness,
withdrawals, pending approvals or every veto. A plan may already have been
superseded when reported. Conversely, an earlier partial proposal could
exist without a completed plan. The exact-text cutoff is a conservative
scheduling diagnostic for visibility. An already authorized native dispatch
can finish after a revision. The independent journal cannot resolve that
counterfactual. Speech end uses the stimulus clock, with no word alignment
inside these single-take positives. Pooling five changing builds does not
estimate one release's performance.

**Prioritize a revision-bound lane for the first reversible operation.**
Compute the candidate and independent target evidence concurrently as new
text arrives, yield superseded work before decoding the tail and record
first-candidate, binding, veto and dispatch times against the revision.
Retain two genuine witnesses, exact current validation and every safety check.
The measurable question is whether a correct, fully checked candidate
survives the next revision. The existing full-plan records cannot separate
model delay, losing a witness and a necessary veto.
