# Retrospective comparison of answers and field projections

The method was fixed in `61d54f7` after both question sets had been used for
[the field and domain experiment](query.md). Their authorship was independent.
This assessment is retrospective on both sets. It cannot measure generalization
to fresh undisclosed data.

Run on the checkout with exclusive Vulkan access. It uses no windows, browser
processes, speech recognition or activation.

```powershell
.\.local\py\python.exe -I -B -X utf8 bench/structured/agreement.py
```

The script loads both digest-checked sets and reconstructs the record and
field order of each table and card layout from the same renderer. No evidence
is obtained from a live window. The baseline uses the original `records.choose`
on the local E4B model. If this produces a cell, the script clears the inference
slots and repeats just the first request from `query.infer`. That request sees
the question and reversed field names alone. The field must match the candidate.
The second veto looks for another record with the same normalized values in
every other field. Normalization uses NFKC, case folding and joined whitespace.
Either veto suppresses a candidate. The comparison never invents or changes an
answer. The two calls use the same local model and can share semantic errors.

## Results on 28 December 2026

The 16 known questions and 20 transfer questions were each observed twice.
An exact answer requires the original row and column. The numerator pairs
below show the baseline followed by the accepted results from the same calls.
Missed answers include abstentions. Wrong answers are incorrect cells when a
valid answer exists. A false answer is an emission on a negative question.

| Set | Layout | Exact | Missed | Wrong | Correct refusals | False answers | Median inference ms |
|---|---|---:|---:|---:|---:|---:|---:|
| Known | Table | 6 → 6 of 10 | 3 → 4 | 1 → 0 | 4 → 5 of 6 | 2 → 1 | 1682 → 1971 |
| Known | Cards | 8 → 8 of 10 | 1 → 1 | 1 → 1 | 4 → 5 of 6 | 2 → 1 | 1607 → 2087 |
| Transfer | Table | 7 → 6 of 12 | 3 → 6 | 2 → 0 | 7 → 8 of 8 | 1 → 0 | 1779 → 2066 |
| Transfer | Cards | 6 → 5 of 12 | 3 → 7 | 3 → 0 | 6 → 6 of 8 | 2 → 2 | 1816 → 2098 |

On the known set the checks retained all 14 exact answers, removing one of two
wrong cells and two of four false answers. On transfer they retained 11 of 13
exact answers, removed all five wrong cells and one of three false answers.
Only three of the twelve answerable transfer questions were correct in both
layouts after verification. Repeating an earlier UIA trial in text form matched
the prior baseline result on 31/32 known observations. Known case 7 on cards
changed from refusal to a false answer. Its competitor veto fired here.
Baseline figures in this table use the current rerun throughout.

Of the 20 known proposals, the competitor check alone rejected two false
answers. A projection mismatch alone rejected a wrong cell. Of the 21 transfer
proposals, projection mismatch alone rejected four wrong cells, one false
answer and one exact answer. The competitor check alone rejected one exact
answer. Both checks rejected a further wrong cell. The median extra model
call took 452 ms on known and 460 ms on transfer. Totals sum inference times,
excluding slot erasure, data reconstruction, process startup and the deterministic
comparison. No microphone or visible-response latency can be inferred.

## Remaining errors

* Known case 0 on cards returned a process instead of its start time. The
  independent projection made the same error.
* Both layouts in known case 12 returned warranty durations despite competing
  records. The unrequested paid service duration also differed, defeating
  the full-record competitor check.
* Transfer cases 4 and 9 on cards still selected one of two eligible records.
  An unrequested pavilion or weekday differed. The chosen field was correct
  but the record was ambiguous.
* Transfer case 15 on cards asked for the latest inspection date. The otherwise
  identical older record caused a correct answer to be suppressed. Transfer
  case 17 on the table lost the correct answer because the projection chose
  the lighting condition instead of days to germination.

The deterministic comparison is too permissive when irrelevant fields differ
and too restrictive for questions about extrema. This alternative still
emits unsupported answers and adds latency. Keep it outside the product.

The complete log `evidence/agreement.jsonl` has SHA-256
`69ddcbbd132cd5d22c639edeccc9261a1717f7527cb9e67108370d5beb54fef6`.
Offline reconciliation checked the two source digests, all 72 layout pairs
of decisions, the original and accepted coordinates, every competitor flag
against the source records and the grouped outcome counts.
