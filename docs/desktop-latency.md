# First movement during installed synthetic speech

The six published installed studies through 0.2.7 recorded **zero
pre-end attempts and zero pre-end external changes**. Among 24 successful
requests with visible changes only nine had a separate, unretracted
browser movement at the start of a longer task. In those nine the
first clause appeared a median 2,635 ms before the audio ended.
The median lifetime of a later distinct transcript that extended an
earlier one was **164 ms**. Total remaining speech is a poor estimate of
how much time is available to check one exact revision.

Run from the repository root with the development Python. Add
`--detail` for episode timings without text. The [analyzer](../bench/latency/windows.py)
uses the standard library and six explicit SHA-256 pins, checking the
manifest, packaged flag, completion and ordered case list. It does not
load an application, a model or a screen.

```powershell
.local\py\python.exe -I -B -X utf8 bench\latency\windows.py
```

## What actually happened

These are the first completed installed runs under their original
external evaluators. The source trial, reused regressions and launches
that did not reach audio are excluded. There was no separate 0.2.5
first-exposure series in this comparison. Only the last series used
the native host. Builds, evaluators and tasks varied. Pooling here
describes the available episodes and cannot establish a release trend.

| Study | Reached audio | Required change | Passed with change | Any visible change | Attempts | Episodes with a pre-end plan event | Peak age ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| [0.2.1](desktop-portability.md) | 9 | 6 | 3 | 4 | 5 | 8 | 342 |
| [0.2.2](desktop-conversation.md) | 12 | 8 | 5 | 6 | 7 | 12 | 91 |
| [0.2.3](desktop-continuity-holdout.md) | 12 | 8 | 3 | 4 | 6 | 4 | 270 |
| [0.2.4](desktop-flow-holdout.md) | 12 | 9 | 1 | 3 | 5 | 3 | 141 |
| [0.2.6](desktop-transfer-holdout.md) | 12 | 8 | 6 | 7 | 9 | 2 | 181 |
| [0.2.7](desktop-native-holdout.md) | 15 | 11 | 6 | 8 | 13 | 2 | 237 |

One additional scored action request, b12, depended on a failed
predecessor and never ran. Of 72 exposed episodes, 22 required no effect.
Any visible change includes errors and partial results. A successful
navigation followed by a failed lookup earns no full success. A
`sent` event records a pre-dispatch observation. Independent effect
samples can miss a short-lived state. A `plan` event includes waits
and does not identify a target or timestamp the first streamed tool.
Only b19 of the 20 compound movements logged a plan between the first
clause and the end. Absence of that event cannot establish idle time.
All runs stayed below the 850 ms packet-age limit. The journals do not
measure device saturation or the age of a particular semantic decision.

| Successful goals | N | End to last sealed ASR | Seal to next plan | Plan to first attempt | Attempt to observed change | End to change |
|---|---:|---:|---:|---:|---:|---:|
| Compound browser movement | 9 | 149 | 1,077 | 974 | 22 | 2,318 |
| Single or repaired movement | 5 | 242 | 616 | 935 | 28 | 1,876 |
| Current-page lookup | 4 | 222 | 546 | 2,411 | 212 | 3,333 |
| Qt control with scripted consent | 6 | 131 | 1,457 | 829 | 8 | 2,486 |

These are separate medians in milliseconds. Durations include queueing
and checks between events. The logs do not attribute all time to model
service. End means the evaluator's end of voiced audio. Word-onset
timestamps for the last word are unavailable. A before-end interval
can include some or all of that word.

## How much room was there?

Of the 50 exposed requests for change, 12 were Qt controls and five
were page-only lookups. The first clip of b18 merely identifies a
source. For 12 single or repaired browser movements the analysis
requires the whole final wording, including corrections. None of those
12 full transcripts appeared before audio ended. The rule can miss a
semantically sufficient shorter request. For example, the last words
of b71 and b72 arrived late, and the same initial requests were
subsequently withdrawn in b77 and b78.

For each remaining compound request, hand annotations give the word
counts up to the first standalone movement in the stimulus and in
final ASR. The analysis uses the first appearance of the final ASR
prefix that was never subsequently revised. It ignores case,
punctuation and the Russian e/yo distinction for alignment only.
Seven first clauses differ even then, including lost or fused words.
The exact rows require agreement with the synthetic stimulus. No
ground truth, future text or annotations are available to a live agent.

A pair needs two different unsealed texts before audio ends. An earlier
text in the preceding seven distinct updates must extend into the current
one at a word boundary. Repeated identical text gives no new vote.
The interval closes at the next changed text or end of audio. The
comparison cannot check epochs, quote changes, uninterrupted ranking,
candidate identity or what the model would actually say.

| Retrospective sample | Episodes | Median audio left ms | Intervals | Intervals over 228 ms | First pair fits | Some pair fits |
|---|---:|---:|---:|---:|---:|---:|
| Compound first movement | 20 | 2,833 | 218 | 58 | 3 | 19 |
| Exact first clause | 13 | 3,051 | 150 | 44 | 3 | 12 |
| Successful compound | 9 | 2,635 | 77 | 21 | 0 | 8 |
| Successful and exact | 5 | 2,218 | 41 | 12 | 0 | 4 |
| Withdrawn initial movement, negative control | 7 | 2,604 | 66 | 22 | 3 | 7 |

Rows overlap. The last row deliberately counts apparent opportunities
for an **incorrect** first goal, even once a correction has begun.
Lexical persistence and room for computation cannot establish consent.
All 20 compound movements had over a second of audio left. In five
of the nine successes even the observed seal-to-change cost was shorter
than that total tail. In **none of nine** did the observed seal-to-plan
duration fit a single paired interval in its own episode. Live proposals
can be shorter than a final plan.

## Scheduling sensitivity

For the last two columns, suppose an idle engine could start on the oldest
compatible earlier text, take 436 ms for its plan, then take 228 ms
to emit the first unambiguous tool on the exact new text. Both numbers
are [separate warm medians](desktop-ranking.md#scope-projection-during-live-speech)
on selected development prefixes. A pair fits if
`max(earlier + 436, current) + 228 < deadline`. Choosing the best pair
independently ignores all other work and uses hindsight.

The second simulation retains only the first witness for its eight-entry
lifetime. After the initial 436 ms, a single worker tries the latest
eligible version as soon as free. A failed attempt occupies the lane
for a fixed duration from its start. The next try drops superseded
inputs. Eligibility and a correct prior are still optimistic assumptions.

| Occupancy of a missed try | All 20 fitting at 228 ms | Successful nine fitting | Successful nine with another 100 ms of checks | Withdrawn seven fitting at 228 ms |
|---|---:|---:|---:|---:|
| 228 ms | 18 | 8 | 7 | 5 |
| 436 ms | 10 | 5 | 4 | 4 |
| 600 ms | 7 | 1 | 1 | 4 |

The extra 100 ms and occupancy values are sensitivity assumptions.
Timing phase matters. Neither table estimates an actual success rate.
The [live ranking study](desktop-ranking.md#measured-live-bottleneck)
found only four episodes with potential title pairs and all four named
proposals were late on its separate development trace.

**Follow-up design.** Replay the synthetic revision timestamps with a
single inference lease and no actuator. Measure from revocation to the
next accepted request and to its first complete tool, including reader
drain and device backlog. Compare socket cancellation against a persistent
worker that replaces its pending input at the next decode boundary and
discards the superseded suffix. Keep the same grammar, cache, proposals
and vetoes. Record whether a later fresh attempt lands before witness
eviction while the same target is still corroborated. Report misses due
to incorrect proposals separately. A short cancellation return alone
cannot establish this. Preserve the exact revision, scene, scope,
interruption and postcondition checks throughout. A missed window
provides no authority to reuse an expired result.

## Measured cancellation and replacement

The [handoff probe](../bench/latency/handoff.py) replayed nine successful
compound episodes and three withdrawals through the real E4B Vulkan
server. It ran the schedules in alternating order. No capture, ASR,
retrieval, GUI verification or dispatch. The first schedule drops the
old request on each new transcript. The second allows an already
submitted request to reach an unambiguous tool before yielding. Neither
schedule scores an expired result as current. Journal in
.local/engine-lab/handoff.txt, 133.2 s, no changes to final plans.

| Median measurement | Immediate | First tool boundary |
|---|---:|---:|
| Old revision expires to cancellation return | 8.8 ms | 76.5 ms |
| Remaining reader lifetime | 54.1 ms | 68.1 ms |
| Expiry to next live HTTP POST | 77.2 ms | 149.4 ms |
| Expiry to next live first token | 264.1 ms | 328.5 ms |
| Expiry to next live first tool | 306.5 ms | 371.3 ms |
| Expiry to next live complete plan | 458.2 ms | 689.4 ms |

These are different subsets. Under immediate cancellation only 39 of
194 consecutive live attempts produced the next tool before the next
cancellation. Under boundary switching 126 of 160 did so, including
late results. The HTTP POST follows the worker identity check. It
does not identify when device prefill began. In the 77 retrospective
windows, immediate scheduling supplied paired correct tool types in
five of nine cases and boundary scheduling in four. Four and three
respectively had 100 ms of nominal spare time. A withdrawal also had
a matching pair in the immediate schedule, with less than 100 ms left.
No inference about target, consent or successful execution follows.

The [development replay](../bench/latency/fresh.py) then applied
immediate replacement inside the real inference controller, with
the same acoustic, semantic and UI checks. The short regression
scored 9/10 with no early success. Median visible effect was 3,030 ms
after the first clip and 1,417 ms after all speech, final effect
1,689 ms after speech, peak packet age 137 ms. The more complex
uncut trials scored 5/12 including two correct refusals. Of the three
positive successes none were early. Median first visible effect after
all speech was 2,734 ms, last effect 4,852 ms. Peak age was 241 ms.
One request landed on the right page without its answer, another
scrolled partway instead of reaching the end. Immediate replacement
alone does not improve the prior results. Keep the corroborating
prefix policy. Logs in .local/independent/continuous-1798445420410387600.jsonl
and .local/dev-flow/trial-1798445522183269000.jsonl. These development
runs use the wrapper above, outside the installed application.
