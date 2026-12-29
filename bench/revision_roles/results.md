# Speech revision results

**Both encoders failed both [predefined tests](protocol.md).** Neither
proposed a single exact correction at the required confidence. The only
proposal, from Russian, discarded the first of two requested actions.
Removing the confidence requirement recovers just one exact correction
across the two runs. Keep these detectors out of execution and retain
the existing safeguards.

## Independent check

The [reservation](../revision_role_holdout/reservation.md) at `cc0ff61`
preceded [scoring](tag.py) at `77ab8bd`, training sets `9e624b1` and
`05da5e3`, and [disclosure](../revision_role_holdout/held.jsonl) at
`ea1b292`. Each run used 480 training utterances and the same 100 unseen
utterances, 20 per class. I checked the input and result digests, matched
IDs to both references, reconstructed word labels from the held markup
and recomputed the counts and timings from the two result files without
running either model. Both logs agree with the recount.

| Test | Required | Mini | Russian |
| --- | ---: | ---: | ---: |
| Exact corrections proposed | ≥15/20 | 0/20 | 0/20 |
| Other correction proposals | 0 | 0 | 1 |
| Withdrawals and reported speech vetoed | ≥36/40 | 30/40 | 32/40 |
| Live requests vetoed | ≤1/60 | 9/60 | 10/60 |

A veto means predicted count zero or predicted class cancel or report.
Mini missed five cancellations and five reports. Russian missed one
cancellation and seven reports. A missed veto here means only that this
detector remained silent. No action was attempted.

## Class predictions

Rows are reference classes and columns are predicted classes before any
filter. The last three columns count utterances in each row with exact
word labels, a withdrawn word labeled live, or a veto, respectively.

| Encoder | Reference | Plain | Add | Repair | Cancel | Report | Exact | Withdrawn as live | Veto |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mini | Plain | 15 | 0 | 3 | 1 | 1 | 1 | 0 | 2 |
| Mini | Add | 2 | 14 | 3 | 0 | 1 | 1 | 0 | 1 |
| Mini | Repair | 3 | 2 | 10 | 3 | 2 | 0 | 13 | 6 |
| Mini | Cancel | 3 | 2 | 1 | 9 | 5 | 4 | 4 | 15 |
| Mini | Report | 1 | 2 | 4 | 5 | 8 | 0 | 0 | 15 |
| Russian | Plain | 10 | 2 | 7 | 1 | 0 | 7 | 0 | 2 |
| Russian | Add | 3 | 8 | 7 | 1 | 1 | 6 | 0 | 4 |
| Russian | Repair | 1 | 0 | 16 | 3 | 0 | 1 | 10 | 4 |
| Russian | Cancel | 0 | 0 | 1 | 18 | 1 | 8 | 2 | 19 |
| Russian | Report | 1 | 0 | 6 | 1 | 12 | 9 | 0 | 13 |

Mini classified 56/100 turns correctly and matched all word labels on
6/100. Russian scored 64/100 and 31/100. The predicted live count matched
73/100 and 72/100 respectively. On 14 Mini turns and nine Russian turns
a withdrawn word was labeled live without a veto. Those included three
full withdrawals for Mini and one for Russian.

## Where the corrections failed

Each row below applies the preceding requirements as well. The denominator
is the 20 actual corrections throughout.

| Requirement | Mini | Russian |
| --- | ---: | ---: |
| Predicted repair | 10 | 16 |
| Predicted one live request | 9 | 15 |
| Valid labels with one live and one withdrawn span | 0 | 3 |
| Exact word labels, ignoring confidence | 0 | 1 |
| Both global probabilities at least 0.80 | 0 | 0 |

Both encoders produced invalid label sequences on 13/20 repairs. Across
all classes, 67 Mini and 44 Russian sequences contained an inside label
without a contiguous span of that type. Even scoring only the live word
labels, independently of class and confidence, gives 0/20 and 2/20
exact matches. Neither model matched both spans on any of the five
corrections where the live request came first.

Removing only the 0.80 requirement yields no Mini proposals and four
Russian proposals. ID 46 is exact. ID 79 misses one leading live word
and ID 92 drops the final word of each span. ID 57, the only proposal
that also passed the confidence check, marks the first live request as
withdrawn despite an explicit reaffirmation. The results store the
combined `strong` flag and the winning classes, without probabilities.
The structural requirements and the outcome with no confidence floor
can be reconstructed independently. The 0.80 comparison itself relies
on the recorded flag, and intermediate thresholds cannot be evaluated.

## Timings and secondary replay

The recorded single-turn median and nearest-rank p95 were 9.6025 and
13.232 ms for Mini, 88.4725 and 104.647 ms for Russian. These times cover
prediction and classification on normalized text, excluding training,
speech recognition, observation and execution.

On the 24 previously released [Strata](../strata/results.md) final
transcripts, Mini labeled 4/6 corrections as repairs and proposed one
(ID 13). Russian labeled 5/6 and proposed none. Mini vetoed 4/6 negatives,
missing IDs 5 and 16, and rejected positive ID 17. Russian vetoed 6/6
negatives and rejected positive ID 18. These development cases have no
word-span reference in this evaluation. They establish neither exact
repairs nor performance during speech.

## SHA-256 records

The logs are under `.local/independent/revision35b/`. Each log identifies
its run directory under `.local/`. Digests cover the original file bytes.

| File | SHA-256 |
| --- | --- |
| `rolemini.txt` | `5a815b21c5d10629a2cb59b428aa799714bc67add469a37e56c8ed15da076586` |
| `edit-roles-xppa7cbp/result.json` | `4daa6a639f2668f478745a284b7ab7ac4b45852ca197b02205a5d64cb1d52ede` |
| `roleru.txt` | `9e0322167ac089765df4c04c15844e21b2caa57217433ebab1b8680b6317637a` |
| `edit-roles-rn5ovcg7/result.json` | `85099b570e038ba85af317d6294b38721a135fabfcb55adc42b16e95ca9041fd` |
| `revision_role_holdout/held.jsonl` | `4384a72a274840df6d8317ca92cbd2d5ad75891a411b5dce8da279caced7b256` |
| `train_a.jsonl` | `cd9b02244676287c798d37bf79768263033e6b6229cfc4182f1d7888e616f537` |
| `train_b.jsonl` | `70d6b6adb30c1b085598c9f4a57eb822a569e6e931aca76daa10a800195d774b` |
| `tag.py` | `94a9e5029dcfd6ba202027807e5845c9010f9a7eb5c14acf123c3d76fac71e62` |
| `actors/roles.py` | `ae81dd6a32f54b705a3acb13a51dc1bba3a3372db398792a209e2f040ce1aeb2` |
| `strata/held.jsonl` | `3981dd69c1015c2f7efb0593c0a3b769af45809a94b8ae74994141b237142a33` |
| `strata-1798529568483382500/rows.jsonl` | `906ec745d1d8c63a276b1907dd5c56b8cbe738c6f71e4472f7f5477ab171ab22` |
