# Order and interval transfer

**Both encoders failed the repair and veto requirements.** Both met
the batch-one time limits. Neither result supports changing the desktop
controller. A strong prediction can still discard a valid step, resurrect
a cancelled request or assign a command to reported speech.

The [protocol](protocol.md) and original implementation at `4b97474`
preceded [disclosure](../clause_holdout/held.jsonl) at `324f590`.
The 960 normalized training turns were distinct and shared no whole
utterance with the 100 scored examples. The 24 secondary Strata finals
also had no whole-utterance overlap with that test.

## Alignment correction before training

Independent code review identified a failure when a tokenizer gave a
space its own subtoken. An alignment such as `0, 0, -1, 1, 1` has one
word boundary. Requiring adjacent word indices lost it. The preflight
reported this problem on 408 of 1,084 Russian-tokenizer inputs across
training, transfer and Strata. The count assertion would have stopped
the experiment.

Commit `9af861a` corrected the mask **before either fit**. Each new
word now pairs with the last aligned subtoken to its left, skipping
separators. The auxiliary loss still ignores unaligned tokens. The
follow-up alignment check reported zero failures for both tokenizers.
Both run records pin this corrected implementation. No labels,
thresholds, acceptable intervals or trial criteria changed. The audit
checks the number of saved gap rows against the actual word counts.
The historical preflight counts come from the operator, since the
result files contain no tokenizer offsets.

## Frozen decisions on 100 new texts

| Measure | MiniLMv2 | RuModernBERT | Required |
|---|---:|---:|---:|
| Correct class or order | 59 | 70 | Descriptive |
| Correct including interval | 59 | 66 | Descriptive |
| Correct strong repairs / 20 | 10 | 8 | ≥15 |
| Repairs without a correct strong result / 20 | 10 | 12 | ≤5 |
| Incorrect strong proposals on any turn | 5 | 3 | 0 |
| Correct vetoes / 40 | 27 | 35 | ≥36 |
| Missed vetoes / 40 | 13 | 5 | ≤4 |
| Spurious vetoes / 60 | 9 | 8 | ≤1 |
| Median single-input CPU ms | 10.311 | 90.548 | <120 |
| p95 single-input CPU ms | 13.668 | 109.152 | <160 |

Strong repair requires at least 0.85 probability for the predicted
repair order. A correct order with an out-of-interval gap counts as an
incorrect strong proposal if it passes that threshold. Veto uses the
sum of X and R probabilities at the same threshold.

The installer overlapped part of the second model's training. According
to the operator it had completed before inference timing began. The
recorded loss went from 2.5671 to 0.5677 over nine epochs for MiniLMv2
and from 2.0933 to 0.0167 for RuModernBERT. The logs show cumulative
times of 66.15 and 358.83 seconds through the final training epoch,
including caching. Do not compare these as isolated training benchmarks.
The timing gate covers single textual inputs only. No listener, planner
or UI latency is included.

## Unfiltered predictions

Rows are references. Columns are predicted labels before thresholding
or assessing the gap. A denotes a live request, X a withdrawn one and R
unassigned speech. Two letters give the order of the two obligations.

### MiniLMv2

| Reference | A | X | R | AA | XA | AX |
|---|---:|---:|---:|---:|---:|---:|
| A | 12 | 2 | 4 | 0 | 1 | 1 |
| X | 1 | 15 | 2 | 0 | 1 | 1 |
| R | 0 | 4 | 10 | 1 | 4 | 1 |
| AA | 3 | 1 | 0 | 9 | 5 | 2 |
| XA | 1 | 2 | 2 | 0 | 9 | 1 |
| AX | 0 | 0 | 1 | 0 | 0 | 4 |

Every correct order also had a valid gap. All five strong errors were
class errors. The model treated two genuine additions (6, 43), a
comparison of two quoted alternatives (9), a cancellation (26) and a
single request with an explanation (75) as repairs. Even the quoted
comparison received 0.9933 mass on XA. Of the 10 correct strong repairs,
six were XA and four AX.

### RuModernBERT

| Reference | A | X | R | AA | XA | AX |
|---|---:|---:|---:|---:|---:|---:|
| A | 11 | 6 | 0 | 1 | 2 | 0 |
| X | 1 | 18 | 1 | 0 | 0 | 0 |
| R | 0 | 4 | 13 | 2 | 0 | 1 |
| AA | 3 | 0 | 0 | 17 | 0 | 0 |
| XA | 2 | 5 | 1 | 0 | 7 | 0 |
| AX | 0 | 1 | 0 | 0 | 0 | 4 |

Four correct orders had an incorrect gap. The following positions count
words to the left of the boundary. Both ends of the interval are valid.

| ID | Order | Valid | Predicted | Order mass |
|---|---|---|---:|---:|
| 13 | XA | 7–13 | 14 | 0.989572 |
| 15 | AA | 9 | 10 | 0.512026 |
| 60 | AA | 8 | 1 | 0.694957 |
| 63 | AA | 3 | 4 | 0.644074 |

ID 13 put the cut one word into the replacement and failed the strong
repair test. The other strong errors were single requests 75 and 82
mistaken for XA. On 75 the two encoders even disagreed on which side
to retain. Four XA and four AX repairs passed exactly. Five of fifteen
XA requests were classified as complete cancellation before thresholding.
Even perfect boundaries would leave only 11 correct repair orders out
of 20 for this model and 13 for MiniLMv2, below the required 15.

## Secondary Strata review

The [original study](../strata/results.md) supplies group membership
and the final recognized speech only. This comparison has no reference
intervals, target scores or permission to operate. Strata IDs here are
independent of the 100-turn IDs above.

| Group of six | MiniLMv2 raw classes | RuModernBERT raw classes |
|---|---|---|
| Plain | 5 A, 1 R | 6 A |
| Compound | 4 AA, 1 A, 1 XA | 6 AA |
| Correction | 4 XA, 1 AX, 1 AA | 1 XA, 3 X, 2 AA |
| Negative | 2 X, 1 R, 1 A, 1 XA, 1 AA | 3 X, 2 R, 1 AA |

* MiniLMv2 flagged repairs on 7, 13, 18 and 23. RuModernBERT flagged
  only 7. Both predicted AA for correction 2 and for dictation 5.
  The original draft on 7 contained only the withdrawn function. A
  detector that can only reject steps could not restore the missing one.
* MiniLMv2 vetoed negatives 8, 20 and 21 and no positives. RuModernBERT
  also vetoed negative 16 but wrongly vetoed correction 18. Of the
  original three active negative drafts, 16, 20 and 21, the encoders
  flagged two and three respectively. These are retrospective signals.
  The original session's further vetoes and stop handling did not run.

## Evidence and recount

Run the [independent audit](audit.py) from the project root.

```powershell
& .\.local\py\python.exe -I -B -S -X utf8 bench\clause\audit.py
```

The audit hashes the receipts, source files, datasets and console logs.
It reconstructs the tagged word intervals and sums saved joint masses
for every paired order using double precision. It checks all 248 saved
decisions, threshold flags, primary references, intervals, matrices and
timings against the recorded data. Maximum absolute discrepancies from
the three paired marginals were 8.17 × 10⁻⁸ and 9.73 × 10⁻⁸ or less.
The three unpaired masses are available only as recorded probabilities.
The journals cannot reproduce logits, gradients or encoder execution.

| Local path | SHA-256 |
|---|---|
| `bench/clause_holdout/held.jsonl` | `f6535d12c4f5cd3de3104d15a9d79a0fc059fd559ad20395ae3f999f68e2f920` |
| `.local/clause-a8etydis/result.json` | `3f598c53ba612b3e315e59200e47c0cf78a5a492e6a2142999341c09de1221ed` |
| `.local/clause-0l4ujifd/result.json` | `f30e2b240f90526a95c94550ca1874376775bfe1085f88469c49b693f6ab19b6` |
| `.local/independent/clause35a/mini35.txt` | `2a771f641aebd5dc6577ba2984dce78ba6856b517cac385ca0f74d3105181ff1` |
| `.local/independent/clause35a/ru35.txt` | `4e92597e987160843cfe9a2eeedcacf17dd87a2ef6b8e5947f0d2530db0806fe` |
| `.local/strata-1798529568483382500/rows.jsonl` | `906ec745d1d8c63a276b1907dd5c56b8cbe738c6f71e4472f7f5477ab171ab22` |
