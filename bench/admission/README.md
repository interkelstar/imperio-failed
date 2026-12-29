# Can the first action clear two live revisions?

**Keep this design out of dispatch.** The [calculation](results.md)
finds room on some clocks under an optimistic model of historical native
inference. It finds none at the measured signed worker costs. Even a very
fast decision would have to reject plausible openings that the speaker
then corrects. No control, application, recognizer or model ran here.

## Proposed experiment

For one ordinary browser visit, start one cancellable computation on the
latest speech as soon as the first complete words are available. In a
private research worker, issue the existing planner, attribution and
withdrawal projections in one batch with separate sequences. Keep their
original instructions, grammar, calibrated biases and isolation. Only
the plan may use verified history. Screen data cannot supply authority.
This differs from [coissue](../batched/coissue.md), where the joint call
waited for a timely preceding GPU tool and had no withdrawal sequence.

A fork of the live recognizer could prepare exact input tokens from
already captured samples. An incompatible forecast can revoke work.
A match only saves computation after the ordinary stream independently
publishes the identical request. A forecast never counts as a vote.
Keep one running job and one replaceable pending input. Revoke on any
speech change, stale acoustic epoch, decoder lag, release, interruption,
focus loss, physical input or session change. Do not delay cancellation
until an accelerator call returns. Track that occupancy separately.

Require corroboration on two real growing readings, uninterrupted
agreement on one unselected target by immutable identity, the ordinary
speech vetoes on the actual current revision and fresh UIA checks.
Keep the plan tail live through the last guard so a stop or conflicting
operation can still veto dispatch. A single verified movement would
require replanning from the observed result. An eventual experiment
would stop at a disabled provider boundary, preserving the 850 ms
packet limit and measuring preflight and cancellation directly.

## Decision from the archived data

* At zero cost, seven of eleven played [Cirrus](../cirrus_holdout/results.md)
  first tab requests have two anchored growing texts. Charging 150 ms for
  UIA leaves six, only two with exact normalized first clauses. No useful
  opening appears on four turns before their distinguishing words arrive.
  A short request can be complete only at the final acoustic flush.
* The fastest sampled signed plan with both vetoes already exceeds the
  longest eligible second revision, even if the earlier vote were free.
  Granting the installed median a perfect 205 ms saving **on every vote**
  also yields zero. This uses the median lead on matching forecasts in a
  [different study](../../docs/desktop-latency.md#speculative-acoustic-endings).
  Misses, forecast compute and overlapping jobs are free in that row.
* At the historical **two**-sequence C ABI median, b2109, b2114, b2115 and
  b2120 have time on an idle worker. b2109 has a distorted name, b2115
  retains a revision guard, and b2114's only pre-end full plan was an
  application open. b2120 has 4.39 ms of spare time. None establishes a
  valid target. With retirement charged from deadline only one exact
  Cirrus pair survives at the median exit cost.
* On the [dry recordings](../batched/witness_desktop.md), only the same
  one of four continuations fits the 250 ms design budget under both
  schedules. Neither schedule actually had an accepted CPU address.
  Adding the separately timed withdrawal cost removes even that timing
  opportunity at the C ABI median. The schedules repeat the same speech.
* In the matched native comparison a projected earlier check leaves
  47.03 ms after UI on b74 but also 44.58 ms on b77, where the opening
  was revoked. In the actual b77 log the second tool and attribution
  were ready about 296 ms after corrective audio began. Its predecessor
  lacked timely attribution. No observed pair met both checks. An ASR
  revision can outlive the speaker's intention. The capture epoch only
  advances after sufficient quiet and a decoder that has consumed the
  packets can still be lexically behind.
* The [native study](../batched/coissue.md) had a control decision
  difference, slower cancellation and no working three-sequence timing
  measurement. Nothing here qualifies a replacement for the signed
  backend. Even a hypothetical 100 ms method admits raw windows on all
  other dry turns. A faster scheduler needs independent evidence for
  target identity and cancellation before any trial with effects.

## Reproduce

From the repository root in PowerShell, with the archived local synthetic
journals from [0.2.28](../../docs/desktop-latency.md#installed-0228--familiar-and-unfamiliar-requests)
and [development arm C](../retire/results.md) still present.

~~~powershell
& .\.local\py\python.exe -I -B -S -X utf8 bench/admission/report.py
~~~

[report.py](report.py) only reads explicitly named files with SHA-256
pins. It requires the four local continuous and overlap journals. They
are not copied into Git. Embedded checks cover exact deadline expiry,
duplicate and sealed text, broken extension chains, subword growth and
skipping an update while the previous call retires.

## Clock and annotation rules

Each revision expires at the next different text, seal, recorded release
or unpadded speech end, whichever comes first. Identical text contributes
no extra vote. Look back at most seven distinct publications through an
unbroken prefix chain. The later text must add a word boundary and at
least one alphanumeric character after the earlier text. Both votes
must finish strictly before their own expiry. Only the second pays
preflight. For a common cost per vote the best budget is the maximum,
over annotated pairs, of the smaller of the first width and the second
width less preflight. A negative budget allows no such pair. The best
pair uses hindsight. It is an upper bound under the stated constraints.

The one-worker sensitivity attempts each available publication of at
least five characters, with no case label, future text or timing oracle
to choose work. If the lease is occupied until after expiry, skip that
revision. Otherwise start when the lease is available. If still running
at expiry, make the next lease available at **deadline plus retirement**.
Use the median and nearest-rank p95 of canceled minus deadline across
the 51 timed unsealed joint-policy cancellations, including serial
branches. These are separate fixed-cost scenarios. The other rows
assume idle admission. The UI budget is a sensitivity charge outside
that lease. No real provider queue, contention, paint or postcondition
is simulated. Scoring searches all pairs after scheduling. It does not
simulate stopping at the first mistaken suggestion.

The declared Cirrus anchors mark the first recognizable target-bearing
phrase, even if the words were damaged. The exact column additionally
requires the corresponding stimulus prefix on both readings, folding
case, punctuation and the Russian e/yo distinction. b2116 uses the
corrected ordinal through its directional adjective. The six other
browser requests include a history return, local questions and controls.
The six native forms and unplayed b2107 are out of scope. For the dry
continuations require a complete opening after the first clip and a
second reading distinguishable from the other final readings with
identical first audio, as in [retention](../batched/retention.md).
One and Seven identify recorded clocks. The same seven-publication
scoring rule applies to both. The other twelve turns per clock are
controls for retaining the original visit. All other-turn columns use
raw growth from the start to expose even pre-anchor opportunities.
No such timing window implies a wrong gesture occurred.

## Cost evidence

The signed rows pair c01, c02, c04 and c09 by PCM across two builds.
These are the tab attempts whose only calls from seal to attempt were
the plan and both vetoes. Use elapsed time from plan entry through
withdrawal return to avoid double counting speaker wait inside the
plan. Columns are separate medians. These post-seal costs are proxies
for another workload. They do not measure a new live implementation.

The C ABI proxy uses the median of 23 unsealed, uninterrupted tab and
speaker completions on b74 and b77. The separate veto sensitivity adds
the installed median withdrawal to both votes. No timing for the
proposed simultaneous third lane is available. The final table instead
aligns the exact [native log](../batched/evidence/coissue-full.jsonl)
indices and deadlines with the original published ASR clocks. b74 and
b97 start at their first complete movement. b77 includes every pair,
even before the initial target is complete. Require the intended tool,
a timely speaker A on both revisions and HERE for scrolling. For a
joint call use the later of tool with source check and speaker callback.
For serial calls wait for the collected verdict.

Observed uses actual timed results. Idle starts the matching uninterrupted
joint control at publication. Recorded starts uses that control's
duration at the actual admission time, excluding skipped revisions.
This last scenario keeps historical waits even though changing work
could change them. The final deduction adds a separate withdrawal only
to the second vote. Its cost comes from the signed worker. No projected
pair has a measured title match, authorization, dispatch or visible effect.
