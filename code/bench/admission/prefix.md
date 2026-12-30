# Can two new votes arrive after preparing the first clause?

**There is a small timing opportunity, with no evidence of safe execution.**
On the disclosed [Course recordings](../course/results.md) at the diagnostic
threshold, preparing only the first predicted segment for 1,054 ms leaves
two new votes and 150 ms for UIA on 3/24 whole and 3/24 split positives.
Only key 36 appears in both sets. Restricting preparation to the very first
vote of the entire turn reduces split to 2/24. The calibrated threshold
leaves **zero** pairs. See [full tables](prefix-results.md).

## Interpretation

* Whole keys 3, 5 and 36 and split keys 8, 29 and 36 had exact normalized
  initial segments at the surviving pairs. Median time from the first
  qualifying maturity to audio end was 1,019 and 820 ms respectively.
  The two renditions repeat requests, with different timing and rates.
* At zero preparation cost the ordinary pairing rule reproduces Course
  with 12/24 whole and 5/24 split. At 400 ms the counts are 8/24 and 5/24.
  Whole 38 still mistakes moving the current tab for selecting the last
  tab at both costs. The absence of this error at 1,054 ms is a timing
  accident. Both lower costs leave a real false pair in the same journal.
* The first fresh diagnostic vote alone proposes a movement on six of
  eight repairs in **each** rendition and three of eight other requests
  in whole speech. Ten first votes precede the known split, counting
  both positive and repair clips. A first vote is useful at most for
  speculative computation. No split denials or other-tool controls exist.
* Even allowing the latest vote alone to arrive after preparation yields
  only 5/24 whole and 3/24 split. For whole 29 this leaves 7.7 ms to the
  next revision. A loose alternative on split 7 keeps preparation alive
  through missing votes, gets the initial text wrong and leaves 0.6 ms.
  The more permissive clocks cannot establish the continued validity
  of checks beyond their observed timestamps.

## Retrospective rules

Start the hypothetical job at the **end of the first fresh INT8 result**
strictly above the threshold, on its operation and token sequence through
the predicted endpoint. Charge zero, 400 or 1,054 ms. The latter is the
rounded [installed median](results.md) from plan entry through both
vetoes on four complete post-release requests. No E4B prefix was run.
Assume it always agrees with the proposed operation, including an error,
and that preparation never delays recognition or the next CPU vote.

On a changed operation, segment, acoustic epoch, skipped speech revision,
stale result or failed logged speech gate, immediately discard the job
and both votes. The [live gate](../course/live.py) includes quotation,
revised text, lost constraints, correction and negation vetoes, questions
and presentation. No new vocabulary is used. Missing or weak votes also
discard preparation except in Loose. A new qualifying result may start
from scratch. Cancellation and replacement are free. Only the Once row
forbids restarting after the first job is invalidated.

At every potential decision take only the last two consecutive full-input
INT8 results. Both must be timely, unsealed, above threshold, in one epoch
and agree on the same initial words and operation as the job. The later
normalized transcript must extend its immediate predecessor at a word
boundary. A missed vote always breaks the pair. Every successful pair
requires the logged live maturity check on the later reading at least
150 ms after its result, strictly before the next revision and nominal
audio end. No expired pair can be revived by completion of an older job.

* **Both** requires both result timestamps at or after job readiness.
  With zero cost the initiating result can also be the older vote.
* **Once** uses Both but allows only the first attempt per recording.
  On split 8 the initial predicted word was still incomplete. Its growth
  invalidates the first attempt. The later opportunity needs a new job.
* **Latest** requires the second result at or after readiness. The first
  still has to be its immediate agreeing predecessor.
* **Overlap** also allows readiness during the final revision. Reserve
  the full 150 ms after the later of job readiness and the second vote,
  never earlier than the logged maturity. This is optimistic when the
  last observed check predates that newly projected time.
* **Loose** uses Overlap and retains only the speculative computation
  across clean abstentions with unchanged initial words and epoch.

Each count is per episode, with overlapping flags possible. Correct means
the intended operation, Exact also requires the annotated initial text.
A different span can reflect ASR or segmentation error. Early compares
the second vote to the end of clip one. A dash indicates missing coverage
or an unknown boundary. Scoring uses gold labels only after determining
opportunities. The journal lacks a per-packet epoch timeline, complete
word markers and actual release timestamps. A fresh INT8 answer over the
entire current transcript can include an unfinished word. The experiment
cannot tell whether a future correction had already begun acoustically.

A decision about an earlier clause supplies no permission on the extended
request. The full current attribution, withdrawal, applicable scope and
source checks, actual provider preflight, cancellation during native work
and visible effect were never measured here. No runtime path changed.

## Reproduce

~~~powershell
& .\.local\py\python.exe -I -B -S -X utf8 bench/admission/prefix.py
~~~

[The script](prefix.py) uses only the standard library, the disclosed
Course annotations and the synthetic journal in the original workspace.
It checks both SHA-256 digests, graph identity, revision and packet counts,
the published zero-cost results and artificial invalidation boundaries.
The journal SHA-256 is
`37d57d4ca92193b868322704c18b8496852dacef901156ef47ca4853d20a8f88`.
