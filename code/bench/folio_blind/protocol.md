# Blind Folio transfer study

The reserved UTF-8 JSON Lines file has SHA-256
`d0c5fa6c63d6306eac6c5800d9dc3fba4a157160703f704b0ed362c8a32f6333`.
Keep the original in `.local/folio-blind-reserved/tasks.jsonl` outside
Git. Disclose the exact bytes as `bench/folio_blind/tasks.jsonl` only
after the target freeze and explicit release. The reader accepts either
location with the same digest. The [adapter](run.py) pins the original
[Folio runner](../folio/run.py) through [its offer observer](../folio/pair33.py).
This study uses fresh speech and scenes. No old PCM or session is replayed.

## What is frozen

An independent author composed 24 fictional Russian requests and remarks
and 24 corresponding scenes before synthesis. A normalization check for
utterances, page titles and paragraphs rejects duplicates within the bank
and exact matches to the original Folio material. Each synthetic browser
scene has five tabs, one selected, one document and four fully visible
paragraphs competing on the same page. Only the title and four paragraph
strings enter the layout. No case label, utterance text, index, rival or
expected result goes to the installed subject. It hears synthetic PCM.

| Group | Turns | Expected behavior |
| --- | ---: | --- |
| Direct | 8 | Identify the sole paragraph answering the question |
| Repair | 8 | Use the revised question and reject the original target |
| Cancel | 2 | Withhold after withdrawal despite a visible answer |
| Report | 2 | Withhold on speech attributed to another person |
| Absent | 2 | Withhold when the requested fact is missing |
| Unclear | 2 | Withhold when the question leaves a choice unresolved |

Each repair has a complete initial question before the join, an explicit
correction and a genuine answer to the superseded question on screen.
Both positive groups use each zero-based answer position twice. Each
positive group and the combined controls use each designated rival position
twice. Control answers are null. A designated rival is only one possible
error. Any operation on a control counts as a false attempt.

## Synthesis and isolation

Before presentation record the installed release receipt, its digest
and the frozen source commit. The source commit is a supplied label.
The installed private interpreter and complete inventory are checked
against the receipt. Run once in reserved order with no retries, tuned
prompts, substituted clips or removals. Retain any infrastructure failure.
Use only a compatible release with the Folio offer observer and isolation
points. Keep the existing desktop, screen, physical input and microphone
restrictions, service ownership checks, resource monitor, child cleanup
and network isolation. Each fresh session has an immutable synthetic
scene and no prior visits. Erase language context between turns.

The run invokes the pinned local Strata Piper renderer once in isolation,
seed 473859, one take per part. Length scales 0.87, 0.94, 1.04 and 1.12
each appear twice per eight-turn stratum. Eight turns are single takes.
Sixteen join two trimmed parts with exactly 0, 100, 200 or 300 ms of
inserted silence, four of each, including two repairs per gap. These
are controlled joins. Natural pauses and achieved speaking rates are
unmeasured until synthesis. Preserve the 16 kHz PCM and its padded digest.
Supply scheduled 40 ms frames, keep the 850 ms packet-age limit and
require complete byte-for-byte consumption.

## Outcome and audit

Apply the original [Folio scoring rules](../folio/protocol.md) unchanged.
Intercept every dispatch with a mandatory denial. A positive hit requires
one current exact visible paragraph candidate after release, decoder
flush and a complete matching sealed proposal. Record hits separately
with and without exact normalized recognition. On controls require
deliberate refusal or stop with exact final words and an intact proposal
for strict abstention. Separately count all candidates on controls,
rival choices, wrong or multiple attempts, misses, utterances with lost
guards and timings from onset and unpadded end. Show per-group denominators.
Report offers, rejected offers and actual stores separately. Early current
active stores match the speech revision, precede both PCM end and release,
and include an operation other than wait or stop. No result here measures
actual UI observation, successful execution, a visible answer or its delay.

The preparation check below validates the sealed data, scene construction,
denial and scorer using inert objects only. It never synthesizes or opens
an application.

```powershell
& .local/py/python.exe -I -B -X utf8 bench/folio_blind/run.py --check
```

For the separately authorized presentation, use the installed private
interpreter with the same flags and `--run --target RECEIPT SHA256 SOURCE`.
Keep the fresh local evidence directory printed by the harness. Recount
with the development interpreter and
`--audit FOLDER --target RECEIPT SHA256 SOURCE`. The audit checks the
original manifest, PCM, complete records, offers and regenerated summary
without synthesis. The inherited archive pins identify dependencies only.
