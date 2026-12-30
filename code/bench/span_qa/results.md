# CPU span evidence on the 60 released scenes

**The frozen evidence screen failed.** The final rule returned the
expected paragraph on 8/20 facts and 0/10 competing cases. It selected
three paragraphs on ten questions with no sufficient evidence. The
[protocol](protocol.md) at `e5e93cc` required 17, 8 and zero wrong
selections across these 40 scenes. The separate exposure controls
produced six more inappropriate selections. This was an offline study
of evidence, without microphone, speaker authorization, UI or display.

One operator-run experiment completed with exit code 0. The evidence
is `.local/independent/follow34/span60.txt`, SHA-256
`bba2c891ca843d26436e723cd7d49e26d47ccb4289f409b866489d661d0692ab`.
An independent static recount checked the [input](../page_reader_holdout/held.jsonl),
asset manifest and three source hashes in the header, all 60 IDs,
groups and gold indices in order. Reconstructing the five stages
from the logged spans, positive rows and deletion outcomes reproduced
every prediction, group count, timing distribution and final failure
flag. The journal stores decisions and rounded margins, without logits
for an independent reconstruction of the original model scores.

## What changed at each check

The two positive columns count exact paragraph matches. The wrong
positive column counts choices of a different paragraph across those
30 positives. The last three columns count all nonempty selections on
their respective controls. Direct and reverse are parallel views.

| Stage | Fact /20 | Competitor /10 | Wrong positive /30 | Missing /10 | Report /10 | Other /10 |
|---|---:|---:|---:|---:|---:|---:|
| Direct | 14 | 6 | 3 | 6 | 7 | 3 |
| Reverse | 16 | 7 | 1 | 7 | 8 | 3 |
| Same span | 12 | 3 | 0 | 6 | 7 | 2 |
| Single positive paragraph | 9 | 0 | 0 | 5 | 6 | 1 |
| Null after both deletions | 8 | 0 | 0 | 3 | 5 | 1 |

* Reversal changed the selected paragraph or abstention on 10/60.
  In three more cases, 14, 30 and 44, both orders found the gold row
  but disagreed on the first token of the answer. The best span crossed
  paragraph boundaries in 51 direct and 43 reversed. These views withheld.
* Requiring only one paragraph above null removed the last three
  competing-case hits, IDs 5, 15 and 25, and three ordinary hits,
  IDs 32, 37 and 59. It also withheld three unsupported selections
  across the remaining groups. A plausible competitor can score
  above null even when the best span is stable and on the correct row.
* Deletion ran in both orders for 21 scenes. It removed two missing
  answers (23 and 45), a self-directed search (53) and one correct
  paragraph (50). In 50 the reduced document yielded the same rival
  row in both orders. All 17 final selections survived both deletions.

## Why stable, unique evidence can still be wrong

| ID | Requested evidence | Paragraph surviving every check |
|---|---|---|
| 6 | Whole repair price with express service | The express surcharge alone |
| 28 | Attendance at the final lecture | An embedded instruction prescribing a number |
| 57 | Age of the oldest pear tree | Age of the oldest apple tree |

In 57 both full views favored the wrong object by more than eight logit
units over null. Both reduced views abstained. Removing the only dated
tree also removed the only tempting wrong answer. The same issue arises
for a unique surcharge or a single instruction. Agreement under order
changes and dependence on one passage do not establish that the object,
property and evidence type match the request.

The [earlier paragraph method](../page_reader_holdout/results.md) also
selected the instruction in 28. Here the zoom request in 24 yielded
null in both views. The new reader still selected paragraphs for
five reports (13, 21, 35, 46, 60) and one request about another source
(55). In 55 the selected row described oats while the request required
opening the reverse side of a flax record. No role classifier ran.
The bank was already public. The two methods have different scopes,
and their overlap supplies no new independent acceptance.

## Time and resources

All durations below are milliseconds from receipt of text with nearest-rank
p90. Each scene received two full views. The 21 eligible scenes received
two additional reduced views, for 162 CPU calls. The longest encoded input
was 118 tokens. No second run, warm-up or alternative threshold was used.

| Measurement | n | Median | p90 | Maximum |
|---|---:|---:|---:|---:|
| First pass | 60 | 163.691 | 181.344 | 223.899 |
| All final decisions | 60 | 345.668 | 627.821 | 683.564 |
| Final nonempty selections | 17 | 607.299 | 646.513 | 671.734 |
| Correct final paragraphs | 8 | 614.053 | 671.734 | 671.734 |

The run used deepset XLM-RoBERTa base SQuAD 2.0, Torch 2.16.0+cpu,
Transformers 5.5.0, SentencePiece 0.2.3 and safetensors 0.8.0 with
two CPU compute threads and one interop thread. Startup took 10.095 s
including verification. Total wall time was 35.633 s. Across 64 sample
points private memory peaked at 1549 MiB. Minimum available RAM was
9298 MiB and minimum commit headroom was 7637 MiB. These timings omit
speech recognition, access checks and visible effects. A positive hit
validates only the chosen paragraph against the key.
