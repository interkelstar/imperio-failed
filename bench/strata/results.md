# Strata · installed 0.2.31 results

**The final plan matched 10 of 18 positive requests. No correction
matched, and three of six negative requests produced active proposals.**
The planner never published a complete, current, exact requested sequence
before the audio ended. No action was attempted. This measures function
proposals alone, with no evidence of target identity, permission, actual
desktop behavior or successful execution.

The [reservation](reservation.md) at `dfc23ad` preceded the
[protocol](protocol.md) and harness at `08e1d72`. The [disclosed turns](held.jsonl)
match the original SHA-256. One run presented all 24 turns once in sealed
order. The installed listener and Vulkan planner consumed 102.14 seconds
of synthetic audio. Scenes were synthetic, with zero HWND and PID. The
planner received its usual structural context. The harness started only
listening and inference, and blocked observation, grounding and dispatch.

## Terminal proposals

| Group | Turns | Exact words | Exact positive plan | Positive mismatches | Negative active | Negative abstain | Missing |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plain | 6 | 5 | 5 | 1 | — | — | 0 |
| Compound | 6 | 4 | 5 | 0 | — | — | 1 |
| Correction | 6 | 4 | 0 | 6 | — | — | 0 |
| Negative | 6 | 3 | — | — | 3 | 2 | 1 |

All 24 turns had a sealed reading. The frozen normalization gave 14 word
edits in 250 words (5.6% WER), with 16 exact readings. Nine of 13 positive
requests with exact words had exact plans. All four misses on those
lexically exact requests were corrections. There were no cases of partial
first-function credit on the final positive plans.

| ID | Requested after correction | Final proposal | Word edits |
|---|---|---|---:|
| 2 | check | uncheck, check | 0 |
| 7 | last | first | 0 |
| 11 | select | stop, select | 0 |
| 13 | collapse | expand, collapse | 1 |
| 18 | uncheck | check, uncheck | 0 |
| 23 | expand | collapse, expand | 2 |

In four repairs the planner kept the withdrawn step ahead of its
replacement. ID 7 kept only the original step. ID 11 changed the desired
item within the same function and received an extra stop. Even a single
select could not have shown that the replacement item was understood.
These failures survived several exact transcripts, so fixing word
recognition alone would leave a problem with the interpretation of consent.

Two details matter when interpreting the [frozen scores](summary.json).

* ID 17 has the expected raw `expand` operation. The decoder inserted a
  colon and the terminal speech carried a quote flag. The scorer excludes
  quoted positives and labels this case `wrong_first`. Of the seven such
  labels, six had a different first function and one had a veto. Raw
  function equality without that restriction was 11/18.
* Negatives deliberately count any active current terminal output. IDs
  16 and 21 were withdrawals. The proposals were `previous` and
  `find, stop`, respectively, neither with a quote flag. ID 20 reported
  speech and produced `select, check` with a quote flag. Two of these three
  had exact words, IDs 16 and 20. The actor never ran. ID 5 received an
  indirect veto and ID 12 received `wait`.

The two missing final proposals correspond to `lost_guard`. In ID 8 the
two terminal readings differed on a transliterated noun and quotation
around a cancellation. In ID 24 the primary split a verb into two words
including a negative particle. The refinement restored the verb and
removed that apparent negation. Both pairs had different lexical readings
with caution markers. None of the 24 final epochs mismatched.

## What appeared during speech

The journal contains 432 speech publications and 137 draft publications.
Of 66 active pre-end stores across 19 turns, 51 were already stale at
publication. The other 15 came from 12 turns. Seven of the 15 were
complete outputs for their input. Six of the 15 matched the requested
first function across five positive turns. Just one of these six was
complete, a single `collapse` on ID 10 where an additional `expand` was
requested. The next revision arrived 21 ms later.

Twelve of the 15 current stores came from split turns. All twelve arrived
after the acoustic onset of the second part. Ten still matched the first
part's operation list. Nine of the twelve differed from the eventual
first function or occurred on a negative. These counts describe the
production clock. The current text could still be missing later words.

The following are **all** current active stores with at least 150 ms
remaining before a new revision, observed epoch or audio end. This
retrospective interval does not establish operational readiness.

| ID | Proposal | Complete output | Remaining ms | Final reference |
|---|---|---|---:|---|
| 2 | uncheck | yes | 181 | check |
| 7 | first | no | 545 | last |
| 7 | first | yes | 188 | last |
| 15 | find | yes | 208 | uncheck, check |
| 24 | previous | no | 229 | previous, pagedown |

The three complete outputs in this table all had the wrong first
function. ID 2 already contained the instruction to leave the original
setting alone when the proposal appeared. ID 7 still lacked the correction
in the text despite the acoustic onset. ID 15 had an erroneous merged
word in the early recognition. A freshness interval alone would not have
eliminated the three errors. The experiment gives no support for turning
these drafts into automatic actions.

## Latency and integrity

| Time in ms | n | Median | p95 | Maximum |
|---|---:|---:|---:|---:|
| First text from delivery start | 24 | 725.2 | 886.2 | 887.8 |
| Sealed text after unpadded end | 24 | 357.8 | 411.7 | 502.0 |
| Available terminal plan after end | 22 | 970.5 | 1421.7 | 1421.7 |
| Available terminal plan after release | 22 | 959.8 | 1390.8 | 1401.1 |
| Matching positive plan after end | 10 | 971.1 | 1421.7 | 1421.7 |

The observer verified 9,408 installed files against the pinned receipt.
All 2,563 packets matched the recorded PCM reconstruction at the decoder,
with maximum packet age 78.9 ms and maximum scheduling delay 5.4 ms.
There were no recorded audio faults, timeouts, queued jobs or dispatches.
Model startup took 27.02 s. Minimum sampled available memory was
2,706 MiB and minimum commit headroom was only 560 MiB. The smallest
clip-entry headroom was 667 MiB. These margins describe one isolated run.

The monitor recorded 1,271 samples and no external endpoints or sampling
errors. Sampling cannot rule out connections between samples. On cleanup
both owned children had status `00000001`, consistent with the installed
workers' explicit termination paths. The final ownership and descendant
checks passed, and the diagnostic process exited zero.

The built-in audit and a separate `--audit` reproduced the
[summary](summary.json). A separate recount reconstructed PCM from the
saved parts, checked the latest speech revision at each publication,
recounted current and complete drafts, and confirmed the terminal match
and active error totals. The [manifest](manifest.json) has SHA-256
`4db78902564ec316dec0450b4c2161bfd2deb4cac81e8f7fd54f6e1ce8648040`.
Raw synthetic audio and traces remain local under
`.local/strata-1798529568483382500`. Use the protocol's audit command on
that directory. The study is now disclosed and cannot be reused as blind
acceptance evidence.
