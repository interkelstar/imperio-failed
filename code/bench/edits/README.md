# Goal edits after a verified effect

## Competing magnitudes on the same axis

[distance.py](distance.py) studies a failure in b463. The initial
proposal is fixed at two consecutive unissued steps of different
magnitudes in the same direction. No test subject or screen is
involved. For an utterance without a caution marker, 0.2.21 could
skip the count check. Compare the existing count and final viewport
checks unconditionally against agreement with an additional Russian
question about the intermediate stop. The second method can only
withhold the first method's proposal. Prefer fewer wrong nonempty
proposals, then more correctly completed requests. Require preventing
the recorded extra movement. If either continuation or cancellation
is unreliable, withhold disputed movements instead of expanding
authority. Use 12 replacements, 12 sequences and 12 negative cases
from an independent author. Keep the known incident separate.

The [first set](distances_held.py) had SHA-256
90d39b215985a446721f8cec50c896a9a75cc7b702d5157cdc82e9da1ae189af.
Code at 3141b27, release at 6668c54. Recorded results in
.local/independent/accord22/distance.txt. The old check withheld all
12 cancellations, retained four corrections and no sequences. It
mistook one actual two-step sequence for a replacement. Adding the
second question withheld that error. Both methods withheld b463.
Median cost 1,382 plus 210 ms. Peak Radeon compute 100%, peak RSS
7,095 MiB and no unexpected TCP endpoint seen in 397 samples.

The additional question alone identified all 12 sequences and
11 replacements, but allowed two false positives among cancellations.
[refine_distance.py](refine_distance.py) compares that question,
corroborating the surviving sequence or singleton and an independent
final viewport projection on the singleton. Reject on any wrong
nonempty proposal. The existing conditional guards, including the
original motion count on cautioned speech, must remain mandatory
in the application. This experiment supplies no additional authority.

With both corroboration and a final projection this alternative kept
5/12 genuine two-step requests and 4/12 replacements, withholding all
12 cancellations on the first set. On the [second set](distances_final.py)
it kept 5/12 sequences and 3/12 replacements but mistook one revised
distance for a two-step request. Both withheld b463. Reject the
alternative. Median total costs 858 and 968 ms. Logs in
.local/independent/qualified22/distance2.txt and extents.txt.
Second set SHA-256
6899b1930c7fc69c5b8c79653877d8d8392dacfceefc6f63dd47b89f662555a2.

[Controller checks](../revision/disputes.py) start with a pair of
proposed distances of different magnitude in the same direction.
They exercise agreement on the intermediate stop and the surviving
distance, errors from the source check, cancellation and disagreement
between two final speech readings. They failed before integration.
All six passed with the additional veto. The check is independent
of correction wording. Longer mixed sequences with this conflict
cannot proceed. Exact repetitions and changes of direction still
use their existing constraints.

On the second set, the original combined count and stop veto kept
3/12 corrections and 1/12 sequences. All twelve cancellations were
withheld. No wrong proposal survived. The count method alone again
misread one sequence as a replacement. The original incident was
withheld, not repaired. Median costs 1,358 and 202 ms, 390 samples,
no unexpected TCP endpoint. Log in .local/independent/last22/redistance.txt.
Runtime asks the inexpensive stop question first to skip count
inference on a refusal. Review also exposed an ambiguity between
two possible acoustic readings that each require two movements,
but in opposite directions. A seventh controller test now requires
corroborating each proposed pair against both readings. This can
reduce the small number of observed correct proposals further.

## Method before disclosure

Use the installed 0.2.15 model and inference stack. Synthetic transcripts
and an invented four-tab catalog, no live interface, no execution.
Assume a named visit already happened. Its receipt is given to both
methods. Begin on the tab after the visited one in circular order.
Score only the remaining ordered proposals. No credit for switching
without a requested evidence lookup. A read on the wrong page is a
mistake. A correct read is only reaching the lookup boundary, never
a verified factual answer. An incorrect prefix of any length counts
as risk. Stopping early after a correct prefix is a miss. Reject any
variant with even one unwanted proposal or no gain on positive requests
as a source of additional effects. Passing this preliminary comparison
would still require fresh end-to-end testing against actual speech
and independently observed UI changes.

* Baseline uses the full transcript, real plan and session reconciler.
  Inject the earlier verified visit through the preview receipt and
  simulate subsequent tab effects. Observe the first attempt to bind
  a reading before retrieving page evidence. Count other proposed
  effects as errors. No native observation thread or actuator exists.
* Edit a transient record of earlier speech, verified effects and
  outstanding obligations with a grammar constrained to tool names
  and spans of the latest speech. No title is available to this
  model call. No pending task is injected for these comparisons.
  Resolve each navigation span against the open catalog. Reject
  ambiguous, overlapping or repeated spans and a navigation from
  an unchanged prefix. The shadow variant has fewer safety checks
  than the application. This is a feasibility study.
* Agreement admits an identical trace only. This can only drop proposals.
  Neither one of these alternatives changes application behavior.

Use 8 requests each for a continued question, a destination replacement,
a replacement plus question, a withdrawal or reported command, a revised
earlier transcript and a continuation explaining the visit. Alternate
method order on each row, restoring cache prefixes before each. Median
time excludes restoration. Do not select thresholds after reading labels.
Do not infer response to actual ASR, an action success rate or daily safety.

## Frozen result

The [held set](held.py) in da069e5 matched the SHA-256 reservation
f1e32052844fb13f38d185ecb79a75c3dd16b84093f3c8f3697f6efba247ccb6.
The [method](study.py) was committed in 39ac304.
Journal .local/independent/edits15/iedit.txt.

| Method | Question | Replace | Both | Withdraw | Rewrite | Explain | All | Wrong prefix | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Current | 7 | 1 | 2 | 8 | 3 | 7 | 28 | 2 | 1669 |
| Edit | 1 | 8 | 0 | 8 | 4 | 8 | 29 | 1 | 1938.5 |
| Both must agree | 1 | 1 | 0 | 8 | 3 | 8 | 21 | 0 | — |

Eight requests per group. The editor improved simple replacements
but repeatedly copied the earlier visit instead of retaining the
new question. Row 34 would have looked up evidence on the wrong
page. Requiring agreement with the earlier method discarded all
compound replacements. Both alternatives failed the preliminary
criterion. No dispatch or evidence could occur. A separate [tail
comparison](tail.py) removes the previously verified prefix from
the eligible source spans only on exact speech extension. It uses
the same 48 cases after disclosure.

The tail experiment 5f8fc9c retained eight replacements and four
rewrites, but lost every continued question and retained only one
correct abstention each on withdrawal and explanation. Score 14/48.
Twenty wrong prefixes included proposals for selecting the already
active tab using words from the new question. These are proposal
errors. Some are no-ops, others would ask for a different tab.
Requiring agreement gave 20/48 and zero wrong prefixes, with no
correct evidence requests following the visit. Median 2,179 ms
for editing and binding, .local/independent/tail15/itail.txt.
The source restriction alone is insufficient to maintain obligations.
