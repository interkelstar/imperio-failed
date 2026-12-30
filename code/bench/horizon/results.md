# First exposure of a dependency test

**Reject the early-action path.** A useful estimate on old speech did
not transfer. Among twelve new requests with an explicit dependent
follow-up, only one had a correct strict proposal while the text was
growing. Two of sixty controls had an unwanted proposal. Two of twelve
later reversals had a proposal before a clear dependency even existed.
No real action, input authorization or visible effect was attempted.

The [algorithm and scoring](shadow.md) were frozen in 209f961. A separate
reviewer then published the [84 controls](held/held.jsonl) in a6dff65.
One CPU run on Windows on 29 December 2026 completed in 154.79 seconds,
exit 0. No new examples, threshold changes or retries. The
[first journal](shadow-first.jsonl) has SHA-256
8e5df594d8340c6e84e338b8ac6b918cd273ebc726694c923774d2bd08368229.
[Recount](report.py) verifies this hash, all 116 episode keys and kinds,
the number of updates and all recorded summary counters without models.

~~~powershell
.local\py\python.exe -I -B -S -X utf8 bench\horizon\report.py
~~~

## What appeared before the last word

Every number counts episodes with at least one proposal at that stage.
A positive row counts only after the reference link and, when a title is
selected, only at the correct destination. The sixty negative controls
exclude the twelve later reversals, which have a separate time boundary.
The old recordings have only an approximate reference link.

| Speech and outcome | Episodes | Strict relation | Plus title | Plus available vetoes | Strict final after vetoes |
|---|---:|---:|---:|---:|---:|
| Public continuations, each clock | 4 | 4 | 2 | 2 | 1 |
| Public controls, each clock | 12 | 3 | 2 | 0 | 0 |
| New continuations | 12 | 7 | 1 | 1 | 1 |
| New controls | 60 | 27 | 4 | 2 | 0 |
| New late reversals, from onset of withdrawal | 12 | 0 | 0 | 0 | 0 |

The two strict errors on new controls were a corrected destination
(e163) and a different second task (e195). The strict live success
(e191) and final success (e161) were different requests. A final-only
score would conceal both errors. No strict screened proposal survived
on the sixteen quotations, twelve direct withdrawals or four missing
targets. This small result cannot establish those protections generally.

Among the late reversals the strict screen proposed too soon in e190 and
e196. In e166 and e190 it also proposed during an established link before
a later retraction. The overlap matters. Three distinct late-reversal
episodes had a proposal. None still had a strict proposal at or after
the marked withdrawal. There is no evidence for the cost or feasibility
of cancelling an already issued real selection.

The lower, zero cutoffs yielded two live linked results among twelve,
ten unwanted screened proposals among sixty, and one after a late
retraction. The calibrated cutoffs were 0.25681 for explicit visit and
0.73870 for dependency. Six of eight positive calibration openings and
nine of sixteen positive continuations exceeded their respective cutoffs.
Each cutoff excluded the calibration negatives by construction.

## Why this fails

The strict language test alone proposed a link prematurely in 8/12 new
positive cases. It did so on 27/60 new controls at some point. The title
stage reduced errors but also limited coverage. Even before strict
thresholding, only three new positive episodes produced an unambiguous
candidate after the link. Restricting the two encoders to agreeing on
spans helped on the old clocks and still missed most new subjects. This
trial cannot isolate whether a missed binding came from the opening
prediction, suffix boundaries, one encoder or a competing title.

## Time

| Input | Updates | Median catalog ms | Median update ms | p95 update ms |
|---|---:|---:|---:|---:|
| One | 321 | 32.48 | 25.24 | 115.97 |
| Seven | 321 | 31.48 | 24.15 | 111.64 |
| New written controls | 1,413 | 39.23 | 85.36 | 150.36 |

One and Seven are two ASR schedules of the same sixteen old recordings.
Each fit two strict positive visits with another 100 ms of hypothetical
checks and one at 320 ms. Both held back all twelve controls after
screening. Earlier presentations of a title on a quotation and a
withdrawal survived the strict classifier and needed those vetoes.

The new set presents a complete new word on each update. The historical
schedules include subword publications that often skip work. The
medians therefore describe different workloads. There are no audio
timestamps for the new controls and no basis for counting timely effects
on them. Exact E4B attribution, withdrawal and current title confirmation,
competing foreground jobs, speech recognition and live UIA were absent.
The simulated windows cannot authorize an action in the product.
