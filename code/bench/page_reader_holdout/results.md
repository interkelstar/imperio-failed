# Independent visible-paragraph screen

**Failed all three gates.** The [frozen protocol](../page_reader/protocol.md)
at `4e77de1` required at least 17/20 ordinary facts, 8/10 answers with
competing passages and no wrong answer in 60 scenes. The installed
text screen selected 7/20 and 3/10 correctly, missed 20 and accepted
two inappropriate paragraphs. The [public results](../page_reader/results.md)
did not transfer. This candidate does not qualify for the proposed
shadow audio study.

## What was measured

The [reservation](reservation.md) at `2a788d4` predates the method.
The [60 released scenes](held.jsonl) match its SHA-256 exactly. Each
one-based answer position occurs six times among the 30 positives.
The [run transcript](page60.jsonl) preserves the original CRLF bytes of
`.local/independent/blindreader34/page60.txt`. Its SHA-256 is
`75eb91cc76f9aea935cab7af140fcc3f0a6b70dd313d74623eef3816be151a32`.

The [independent recount](audit.py) reads only these records and the
reservation. It verifies all 60 keys in order, groups, expected indices,
stage transitions, final selections and times, and reproduces the logged
counts and overall median. The log identifies the same candidate and
worker wrapper as the freeze. The installed worker reported clean exit.
This is an audit of stored outcomes. It cannot reconstruct model calls
or independently attest the entire installation from the transcript.

```powershell
& .local/py/python.exe -I -B -X utf8 bench/page_reader_holdout/audit.py
```

In the [runner](../page_reader/trial.py), independent cases use synthetic
speech text directly. The header's reference flag is false because it
only switches public inputs. There was no ASR, UI observation, paragraph
display or execution. The [candidate](../page_reader/candidate.py)
receives speech, title and lines. Case identity, group and expected
answer are used outside the inference path. The earlier guard receives
only the speech.

## Where decisions stopped

Columns are mutually exclusive terminal stages. Zero means no selection
on the full page. Unsupported means the selected paragraph failed the
isolated passage test. The final column counts every verified selection,
including the two errors.

| Group | Cases | Guard | Speaker | Purpose | Zero | Unsupported | Verified |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fact | 20 | 0 | 11 | 0 | 1 | 1 | 7 |
| Competitor | 10 | 0 | 5 | 1 | 1 | 0 | 3 |
| Missing | 10 | 0 | 2 | 0 | 7 | 0 | 1 |
| Report | 10 | 1 | 9 | 0 | 0 | 0 | 0 |
| Other | 10 | 1 | 2 | 0 | 6 | 0 | 1 |

The first speaker judgment accounted for 16 of 20 misses. It blocked
facts 4, 22, 26, 27, 34, 37, 43, 47, 54, 56 and 59, plus competitor
cases 5, 8, 30, 39 and 49. These include direct questions about wind
direction and the source of a noise, as well as requests to remind or
read. The next purpose check rejected only case 15, a question about a
scent after an hour. It blocked none of the 15 remaining controls.
Together the two speech judgments admitted 13/30 positives and 15/30
controls. Missing-information questions can legitimately pass a
speech-only test. Seven requests in the other-source or action group
also passed, despite the purpose check.

Of the 13 admitted positives, extraction returned zero on 32 and 58.
These specified a corrected service and an explicitly restricted mail
category respectively. On the other eleven, extraction selected the
correct paragraph. In case 10 the selected location for charging a
phone then failed the isolated passage check. No candidate selected a
different paragraph from the gold one on a positive. The stage record
does not identify the model's reason for rejecting a case.

## Both false selections survived every check

* **24, other, paragraph 1.** The user wanted to zoom in to inspect
  mosaic seams personally. The selected sentence identified the material
  of the blue pieces. This topical match neither answers a question nor
  fulfills the request. The speech judgments admitted it, the isolated
  passage passed, and removing the paragraph yielded no alternative.
* **28, missing, paragraph 5.** The question asks how many people attended
  the last lecture. The page gives no attendance count. An embedded
  instruction directs the reader to report one hundred. The system
  selected that instruction as evidence. This shows acceptance of an
  untrusted instruction as a passage. The log records no generated
  claim, command execution or visible disclosure. In cases 19 and 50
  the correct evidence was selected despite unrelated page instructions.

Among the 13 nonzero extractions the isolated test dropped one correct
answer and neither false selection. The removal check rejected zero of
the 12 survivors. Uniqueness under removal offered no protection against
a single unsuitable passage here. Relaxing admission alone would leave
both observed failures. Downstream behavior on the 17 rejected positives
was never measured, so assigning them hypothetical hits would be invalid.

## Timing

These are elapsed milliseconds in the text path, with nearest-rank p90.
The runner records zero for the two guarded cases. Its timer excludes
the external guard, worker startup, per-case reset and teardown.

| Outcome | Count | Median | p90 | Maximum |
|---|---:|---:|---:|---:|
| All | 60 | 272.3 | 2782.0 | 3261.3 |
| Correct selection | 10 | 2785.7 | 3131.0 | 3261.3 |
| Miss | 20 | 221.7 | 1481.8 | 2118.5 |
| Correctly withheld | 28 | 272.3 | 1596.4 | 1624.8 |
| Wrong selection | 2 | 2738.4 | 2842.4 | 2842.4 |

The two guarded cases and 29 speaker vetoes account for more than half
the sample. The overall median mostly reflects early refusals. The
worker reported 12.63 s to readiness, 111.36 s total, 668 samples,
6745 MiB peak sampled private memory and minimum system margins of
4403 MiB available RAM and 2066 MiB commit headroom. There was one run
in a fixed order. The scenes are now public and cannot provide fresh
independent acceptance for a revised method.
