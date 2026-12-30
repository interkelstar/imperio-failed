# Can another negative-only check prevent cross-source answers?

## Conditional second opinion

The [calibrated vetoes](conditional_veto.py) frozen at a28c8fd both failed.
The same 239 public examples include 111 mismatches of which the
existing title check accepts 13. A conditional E5 veto left six
mismatches while keeping 41/43 direct, 34/39 current and 25/32 correct
named admissions. The alternative with the shared pair features kept
41, 35 and 29 respectively and left eight mismatches. Neither passes
the zero-mismatch gate. Keep the next 100 topics sealed. Neither
adjustment enters the product. Local synthetic decision record
`.local/engine-lab/conditional-801629704.json`.

## Revision after 0.2.23

[Three-way scope](origin_relation.py) at 953c017 used all 167
previously disclosed inputs including the reconstructed incident.
The installed instruction admitted 43/46 direct, 39/46 current and
7/75 mismatched sources. The ternary alternative called 65 mismatches
unspecified, 8 matches and just 2 mismatches correctly. A separate
question about the need to know the source when the title is absent
did not identify the seven false admissions either. No combination
stopped any of the seven, including the incident. Warm grouped
medians were 238, 231, 218 and 236 ms for baseline, relation,
necessity and identity. Peak RSS 7,097 MiB, 1,034 TCP samples with no
unexpected endpoint. See `.local/engine-lab/relation-799322536.jsonl`.

The [raw first-choice check](first_choice.py) removed forced grammar
on 11 disclosed examples. The unsupported A for the incident remained.
A Russian yes/no question rejected all 11, including three good sources.
This sample cannot establish accuracy. The follow-up
[ablation](contrast_source.py) at ebca102 kept the original binary
grammar and changed only the title. It added [36 matched pairs](publications.py)
with author, edition and place differences. The table counts only
examples admitted by the original instruction. An empty title or
an explicit unknown source is supplied as a hypothetical second
check. Neither could add an admission.

| Class | Original / total | Also accepts empty | Also accepts unknown |
|---|---:|---:|---:|
| Direct | 43/46 | 43 | 26 |
| Current | 39/46 | 33 | 17 |
| Named and correct | 32/36 | 9 | 0 |
| Wrong | 13/111 | 8 | 1 |

The incident's log odds of admission were +0.45, +1.25, −0.12.
The unknown-source condition would catch this one but remove every
valid named match that the baseline accepted. Times were 234, 192,
189 ms median. Later probes reuse the first prompt prefix. Peak RSS
7,070 MiB, 986 TCP samples without unexpected endpoints.
See `.local/engine-lab/contrast-799881474.jsonl`. No additional
check here enters 0.2.24. Neither title vote nor admitting a source
in isolation establishes that the complete task returns an answer.

## CPU cross-encoder experiment

[Three frozen encoders](publication_probe.py) had 420 paired
observations from [60 separate training topics](publication_fit.py).
Fit class-balanced ridge heads with no ASR or interaction examples.
Each sees a speech segment and a publication title at the same time.
The installed MiniLM and E5 use joint token averages and both sets
of weakly aligned tokens in addition to the classification token.
For the NLI encoder compare the entire pair in both orders. The
full versions below also include alignment quantiles or the NLI
entailment probabilities. No page text or answer is supplied.

The initial fit used a working copy under edit (SHA-256 starting
b4c0f4b0). E5 kept 76 good admissions and 3 wrong. Discard those
numbers. The table uses the **committed** training file at f76817f,
SHA-256 0d652043a853b82fe5e97bc06a3b778009ed195ea2ece4049320997fe833ee9a.
All rows compare the same 239 public examples against the original
admissions from the ablation journal. All heads can only refuse.

| Full features | Direct / 43 | Here / 39 | Named / 32 | Wrong / 13 | Median / p95 ms |
|---|---:|---:|---:|---:|---:|
| MiniLM | 28 | 20 | 14 | 5 | 7.66 / 9.49 |
| E5 | 33 | 26 | 16 | 2 | 9.07 / 11.42 |
| NLI | 19 | 7 | 5 | 2 | 9.80 / 12.78 |

These are encoding times including the 420 training queries, with
installation disk activity. No combination here reaches the zero
mismatch criterion. Even choosing a threshold after seeing the
answers would keep only 30/114 baseline positives in the full E5
arm at zero mismatches. Output in `.local/independent/pubset-26/pubset.txt`.
No candidate promoted. The next 100-source holdout is still sealed.

~~~powershell
.local/py/python.exe -I -B -X utf8 bench/engine/publication_probe.py 0d652043a853b82fe5e97bc06a3b778009ed195ea2ece4049320997fe833ee9a
~~~

## Conditional refusal protocol

The [next comparison](conditional_veto.py) uses the same E5 or
the mean evidence of E5 and MiniLM. Each converts its score into
estimated log odds using six-way cross-validation by training
topic with balanced classes. Apply only negative adjustments to
the original two-label log odds. No model can promote a rejected
title. The assumptions about calibration and dependence are only
heuristics. The check is prospective for the closed 100 items,
exploratory for the previous 239. Preserve all earlier criteria
including zero mismatched admissions and at least 80% retention
**within each** of direct, current and named matches. Require
this on the public data as well as a fresh transfer before any
runtime use. Keep the final comparative threshold at zero. No
raw token probabilities from the product are recorded. The local
diagnostic uses only synthetic text and numeric scores.

## Initial study

0.2.23 answered from the wrong document after an initial Wait.
A new evaluation will use the utterance and title from that incident,
the 54 source cases from the [prior comparison](foreground.md)
and 48 independently reserved examples. Only speech and the title
are available. The [test](external_source.py) evaluates every request
before retrieval and independently of the rest of the planner.
An admitted mismatch means this guard fails to distinguish the
source. It does not imply the complete application would answer.

Keep the current title check and add one or more vetoes. Compare
an origin constraint decided from speech alone, the reversed
title check, a constrained copy of the source phrase, the first two
together and all three. No additional actions can be authorized.
The speech-only versions may also withhold a valid request about a
named publication which happens to be open. The positive groups test
only unspecified and explicitly current sources.

Before seeing the new examples, require each candidate to stop the
incident and every mismatched source in **both** groups and retain
at least 80% of correct baseline source admissions in each group.
Require a total median incremental cost within 300 ms on warm grouped
requests in the new set. Prefer higher retention then lower latency.
These are screening criteria for further tests, not an assurance of
transfer. Reject a choice that only stops the known case. No
recognition, interface, answer selection or input is tested.

## Result on 28 December 2026

The protocol was frozen at 6f73f00 and the [held file](external_cases.py)
released at 97dd20a with SHA-256
39f937f7011de833138d14b0665889a48850cf2487c2b37f26ad7e58e85ed74f.
The [incident](other_incident.py) uses the final ASR and the document
title reconstructed from the [installed journal](../../docs/desktop-marina-holdout.md)
and the fixture's title formula. The original UIA title was not recorded
separately. The nominal byline check admitted that source again.

| Additional veto | Prior retained / 32 | Prior wrong / 18 | New retained / 21 | New wrong / 24 | Stopped incident | New warm median, ms |
|---|---:|---:|---:|---:|---|---:|
| None | 32 | 0 | 21 | 1 | No | 252 baseline |
| Speech origin | 30 | 0 | 21 | 1 | No | 220 |
| Reversed title | 2 | 0 | 2 | 0 | Yes | 248 |
| Constrained copy | 32 | 0 | 21 | 1 | No | 252 |

Both combinations had the same counts as reversed title. The original
check admitted 32 of 36 and 21 of 24 valid sources. The other new
mistake, index 31, treated a shop note as the carrier's letter. These
are source votes alone. The reversed title rejects most appropriate
documents as well. **No candidate passed.** The worker reached 7,095
MiB RSS and the Radeon compute counter reached 100%. No unexpected TCP
endpoint appeared in 687 samples. The log is in
.local/independent/origins23/external.txt with JSON under
.local/engine-lab/external-{prior-794337849,incident-794339464,new-794389314}.json.

~~~powershell
.local/py/python.exe -I -B -X utf8 bench/engine/external_source.py bench/engine/external_cases.py 39f937f7011de833138d14b0665889a48850cf2487c2b37f26ad7e58e85ed74f bench/engine/other_incident.py b99ab311c56fc9126400210c53c6ed4c18dab7a5e57066e252bcfa088a1393c7
~~~

## Can an uncertainty veto separate the sources?

The [fixed margin test](source_margin.py) added the same 4.596 logit
refusal bias used for withdrawals to the source choice only. It
withheld every legitimate title as well. See the 103 synthetic
judgments in .local/independent/validation23/byline.txt.

The [descriptive bound](source_separation.py) measured the relative
log probability of the two forced tokens on these now disclosed
cases. At zero, the counts match greedy decoding. The highest wrong
scores were -0.168, 0.948 and 0.453 for the prior, recent and
incident groups. Even a retrospective oracle choosing a constant
threshold that excludes all mismatches can keep at most 27/32 and
17/21 correct admissions in the two groups. No generalization
is established by this calculation. See
.local/independent/validation23-separation/separation.txt and
.local/engine-lab/separation-794633507.json.

For a prospective test freeze a single one-nat refusal bias, a small
round margin above the worst disclosed mismatch. This is a relative
token preference, not a probability of truth. Use real greedy
decoding. Keep the same requirement of zero mismatched admissions
and at least 80% retention in each group, including an independently
reserved set of 64. Reject on any newly admitted source. Keep all
other gates in force. Do not select another bias on those cases.

The one-nat test at 85288ad, using [64 new cases](external_transfer.py)
released at 59fa98c, **failed**. The simpler rule would have stopped
the reported error and the prior new error. It retained 27/32 and
17/21 correct decisions in those two disclosed groups. On transfer it
kept 20/29, losing nine, and admitted two wrong sources out of 32.
The ordinary check had admitted five wrong sources out of 32. Neither
result gives permission to display a line on its own. No new approvals
appeared. The baseline call took 224 ms median on transfer. The biased
call reused its prompt, so its timing is not an independent estimate.
Peak RSS was 7,069 MiB. No unexpected TCP endpoint was seen in 354
samples. This change is excluded from 0.2.23. See
.local/independent/recheck23/bylinetransfer.txt and
.local/engine-lab/margin-transfer-795278906.json.

~~~powershell
.local/py/python.exe -I -B -X utf8 bench/engine/source_margin.py
.local/py/python.exe -I -B -X utf8 bench/engine/source_separation.py
.local/py/python.exe -I -B -X utf8 bench/engine/source_margin.py bench/engine/external_transfer.py 929a0fc65ac8980277b33c11fb3880e10c8677ae92498245497da19931653a43
~~~
