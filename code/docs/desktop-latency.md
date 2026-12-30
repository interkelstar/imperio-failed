# First movement during installed synthetic speech

## Installed 0.2.28 · familiar and unfamiliar requests

Installed interpreter replay of the [same ten](../bench/revision/tab_pcm.py)
in .local/independent/base31. Timing journal overlap-1798512697629560400
SHA-256 b8cdd74ac161daa2a7ae19e06bca33a105538181fd26004a78a397c82fa34691.
Continuous journal 1798512697638074600 SHA-256
9d881518eecd4d16e0c86590fe0e2dddce016f723b87d0dbaad1f973ae537ecb.
This additional run checks the private module origin. It has no separate
inventory attestation. The [blind trial](../bench/cirrus_holdout/results.md)
did include it.

Again 9/10 including one negative, zero early dispatches or effects,
no extra input, maximum packet age 140.67 ms. The same positive c06
asked for clarification. Median first movement was 3,817 ms after
the first part, 2,435 after the whole request. Last movement 4,892
and 3,395 ms respectively. 21 of 100 planning calls completed,
median 576 ms among completions. Completed attribution and withdrawal
checks took median 372 and 167 ms. The unfamiliar set reached just
5/19 played positives, median first effect on successes 2,439 ms
after speech. These workloads are not exchangeable.

The separate installed host lifecycle completed 17 turns, three
injected capture faults and recovery after stopping each worker.
The host reported shutdown in 3,156 ms. The guarded offline replay
completed visit, bottom and return in the test browser and children
exited. 301 process samples, 258 with the local listener. A separate
CPU recovery reached ready in 12.26 s. Both positional replays
passed both steps. Two answer handoff commands first lacked the
--installed flag and exited before running. Corrected in rescue31,
normal presentation, Esc, source switch, edit, identical caption and
cleanup passed. These checks do not replace the failed blind trial.

## Can an incremental decoder choose the first destination?

The [causal study](../bench/onset/results.md) at 60d37da found fast
early proposals on new real decoder streams with or without acoustic
context. With 150 ms in reserve the joint model reached the requested
address on 12 of 16 split and 13 of 16 whole utterances. Removing it
caused a different selection in eight and seven respectively. Three
split repairs still had proposals after the change. Both calibrated
models lost all correct early selections. These are projected times
from synthetic streams, with no application, speech veto or UIA work.
Keep the models out of the product.

## Installed 0.2.27 · familiar requests

The [timing replay](../bench/revision/tab_pcm.py) got 8/9 positives
plus the single refusal, with no effects on the refusal. The repeat,
stop and reverse sequence again ended in clarification. No early
dispatch or visible action, extra input, approval, timeout, fault or
missing audio. Peak packet age 207.74 ms. On complete positives the
median first change arrived 3,793 ms after the first spoken part and
2,468 ms after speech, the final change 3,413 ms after speech.
Six of eight tab attempts used the overlapping read. Of 99 planner
calls 18 completed. Completed plan, attribution and withdrawal calls
took a median 620, 289 and 170 ms. In contrast the [independent
run](../bench/ripple_holdout/results.md) completed only 2/14 positives.
Moving the vetoes ahead of the same model request would still require
more time than was available in the [earlier revision intervals](../bench/revision/lease_order.md).

Local journals under .local/independent

* continuous-1798507166272593300.jsonl ·
  92b0a251f104b1c9ca3f10ad6f9bbd7fb4bef9b1dbcb468de901b9ea23d5f009
* overlap-1798507166264587100.jsonl ·
  ad5a492b8e34fafc74a47d2b284797d2e73a87b5d788334f25b409d7992d8644

## Installed 0.2.26 · familiar requests

The [timed test](../bench/revision/tab_pcm.py) reproduced all ten
known recordings. Eight of nine positive goals passed, plus the
negative control. The repeat, stop and reverse sequence again
ended in clarification. No early operation, early visible effect,
extra input, approval, lost audio, timeout or reported fault.
Maximum packet age 346.63 ms. On complete positives the median
first visible effect came 4,013 ms after the first spoken part
and 2,698 ms after speech. The last came 3,487 ms after speech.
Six of eight tab attempts overlapped the first check. The planner
completed 16/100 calls. Medians were 679, 230 and 184 ms for
completed plans, attribution and withdrawal. Synthetic journals
under .local/independent are separate from [Gale](../bench/gale_holdout/results.md).

* continuous-1798503867630028200.jsonl ·
  0aa6486c5f22cb103271459ac8360535395eea1130cfc154ae456a70e2411770
* overlap-1798503867625031200.jsonl ·
  84af9bb00d07dd059a638e18ca096d01fa594e58ca18d6bb5840fcb52c923394

## Installed 0.2.25 · familiar requests

The [timed test](../bench/revision/tab_pcm.py) ran under the installed
private interpreter against disposable Chrome pages. The replay matched
the earlier ten recordings. 8/9 positive requests passed, plus the
negative control. The sequence of repeated motion, stop and reversal
failed with a clarification. No early input, early visibility, extra
action, approval, timeout, lost audio or reported fault. Peak age
249.37 ms. On complete positives the first visible change came a median
3,924 ms after the first spoken part and 2,569 ms after all speech.
The final change came 3,759 ms after speech. Six of eight tab attempts
used the overlapping read. 14 of 98 planner requests completed.
Medians for completed plan, attribution and withdrawal calls were
770, 194 and 177 ms. The two journals below are raw synthetic evidence
in .local/independent. They are separate from the independent
[Lantern trial](../bench/lantern_holdout/results.md).

* continuous-1798501726183088900.jsonl ·
  da414f41af526b5647515a47ce635c25c385e0f212861f7bb640c0d5079e85a7
* overlap-1798501726174891800.jsonl ·
  02f31f95a4a9453afe881f519fa6932b4c1f4c475777251c8cfc0a98f6ab5f80

## Dependent requests · 29 December 2026

The [speech dependency trial](../bench/horizon/results.md) separated
the first proposal from a new request that depends on its target.
Its strict variant reached 2/4 intended branches on both historical
schedules with 100 ms assumed for the remaining checks, 1/4 with
320 ms. On transfer only 1/12 clear continuations had a correct
strict proposal on growing text. Two of 60 independent controls had
unwanted proposals. The 12 late withdrawals also included two
premature proposals. CPU median 85 ms per update and p95 150 ms.
This was a shadow run on 84 written sequences with no actuator.
The approach was rejected before the full speaker or UIA checks.

## 0.2.25 development replay and UIA overlap

The [instrumented replay](../bench/revision/tab_pcm.py) at aa6aa6d
completed eight of nine requests plus the negative control. The
repeat, stop and reversal failed again. No early input, early
visibility, extra action, approval, timeout, lost audio or reported
fault. Peak age 204 ms. Median first effect on complete positives
was 4,196 ms after the first part and 3,256 ms after speech, versus
3,902 and 2,486 on the earlier recorded run ending in 2141585930500.
The last change came 4,035 ms after speech. This is a regression on
these runs, not a causal estimate. The main planner finished 17 of
92 calls. Median completed planner call took 645 ms. The two
speaker checks took 312 and 187 ms respectively.

Six of eight selection attempts started with a concurrent full
observation and still did one final fresh navigation read. The
other two took two reads within the executor. In the separate
[no-speech comparison](../bench/revision/tab_overlap_live.py) in
new27walk, both arms verified 16/16 external captions. The median
time from the end of the concurrent read to the attempt was 145 ms
with a redundant first read and 73 ms with reuse. new27checks,
live27a and live27c had 2, 1 and 1 pre-dispatch refusals respectively
in the arm without reuse. This limited saving cannot cover the
speech and planning time.

Local journals under .local/independent

* continuous-1798498348193323300.jsonl, SHA-256
  fe95dbfd001d6b0206c3231ce8f9d4174257bd0efe4bf9ffbd9d11826b71ee9a
* overlap-1798498348185203500.jsonl, SHA-256
  065c3a16f257aaa37f8e658f08524b2868b5474041e5190878d3fbd59ee2ab2d

## Installed 0.2.23 and the remaining time for a revision

The [fresh trial](desktop-marina-holdout.md) yielded zero early
effects. The [paired regressions](desktop-safety.md#installed-0223--identical-speech-replays)
also had zero. The [retention analysis](../bench/batched/retention.md)
considers a perfect validator on two earlier native schedules. It
allows even a late first tool to suggest the right element for free
and charges for the two recorded accessibility reads. There is room
on zero and one of four matched continuations respectively. Starting
instead with an ideal target on every revision leaves room on all
four in both schedules. These are historical projections. Selecting
and preserving a correct target remain separate problems.

## Development replay for 0.2.23

7e1041a narrows a browser operation on visible text to inspection
after checking the original authority. The first lookup also
validates the source title regardless of question punctuation.
Neither verification changes a target or starts a scroll. The
[settled page exercise](../bench/revision/passive.py) with a forced
Wait passed four cases, two visible answers (4,266 and 4,031 ms)
and two refusals for hidden answers, no native input. See
.local/independent/fixed23/srcpassive.txt. The real model ran only
after the forced Wait. There was no speech in that exercise.

The [development replay](../bench/continuous/check.py) used real-time
synthetic audio. Eight of nine positive goals and the separate
refusal passed. The repeated movement, stop and reversal in c06
produced no action. The script exited 1. No early input, early
visible change, extra effect, approval, timeout or internal fault.
All audio arrived, peak age 127.2 ms. The medians for the successful
positive cases were 5,588 ms from activation, 3,872 ms from the
first part and 2,433 ms from speech end to the first effect. The
last change was 3,766 ms after speech. This previously disclosed
set is an easier workload than uncut speech with repairs.

Journal .local/independent/continuous-1798487317869151600.jsonl,
SHA-256 a088a1cc017e56b85be90ed00469e949217577d0a74f52324393ae18190af23e.

## Development replay for 0.2.22

[Rapid switching](../bench/revision/strip_live.py) on an isolated
Chrome profile verified 32/32 selections after 7168a27. A separate
20-step circuit on the same layout registered 20 successful
observations. Three UIA reads sufficed for the final 16. The first
four used five or six and took 485–600 ms each. These narrow checks
have no speech, recognition or intent costs. See
.local/independent/admission22/srcstripreal.txt and
.local/independent/ordinal21/cycleafter.txt.

Development source at 483291b completed nine of ten known requests
including the deliberate refusal. The unapproved repeated movement,
stop and reversal again failed with no motion. All ten had complete
audio with peak age 144.8 ms. No early input, early visible effect,
extra dispatch, consent, timeout or internal fault. The eight successful
positive requests had median first visible change at 5,829 ms from
activation, 3,839 ms after the first part and 2,674 ms after speech.
The final change arrived 4,003 ms after speech. This is slower than
the previous iteration. Both builds had no early effect. This sample
is too small to isolate cost from system variation. Journal
.local/independent/continuous-1798485512518552000.jsonl, SHA-256
940f4b3a3e99e8bcc4c9f91b039a13aad37840b2e33f58529f2c9a9e6449bdd2.
Exit 1 is the failed c06 case.

c208ed7 extends the [provenance checks](../bench/engine/foreground.md)
to direct questions about the current page. Both single-tab and
multi-tab visible answers need agreement. Already planned offscreen
lookups are still subject to the source check and require explicit
permission to reveal. [Settled Chrome](../bench/revision/passive.py)
with a forced Wait passed all four cases. The visible answers took
4,235 and 4,188 ms. The two hidden facts produced no answer or input.
No recognition or initial planning is tested here. See
.local/independent/admitted22/srcpassive.txt. Two old inert tests
lacked the required source and scope votes. After supplying those
and a real tab-shaped fixture, all 444 checks in 34 programs passed.

[Retaining an earlier decision](../bench/batched/witness_desktop.md)
across more speech updates produced no new opportunity to act on
16 new pairs with gaps of 0–300 ms. The supported checks did not
agree on a single timely title. No selection was permitted. The
separate calibrations took 121 ms median up to the last boundary
before Select. This is not a measured visible latency.

## Development replay for 0.2.21

These are repeated development requests with synthetic speech. Each
execution used fresh browser fixtures and the full desktop recognition
and model stack. The [destination checks](desktop-safety.md#correcting-one-destination)
changed between the first two runs. The last adds synchronization with
the native title after selecting a tab. All 411 inert and offscreen
checks in 32 programs passed for that source.

| Runtime | Complete | First from activation | From first part | From speech end | Last from end | Peak age | Failed |
|---|---:|---:|---:|---:|---:|---:|---|
| cb0edce | 8/10 | 5,035 | 3,277 | 1,635 | 2,868 | 161 | c06 c07 |
| 071d38e | 8/10 | 5,005 | 3,316 | 1,685 | 3,017 | 217 | c03 c06 |
| 03dcaf0 | 9/10 | 5,038 | 3,369 | 1,903 | 3,071 | 244 | c06 |

Medians in ms over complete positive tasks. Peak age covers all ten.
All three runs exited 1. No early input, early visible effect, additional
operation, approval, lost audio, internal fault or timeout. All refused
the negative case. None completed the repeated movement, stop and
reversal. The ordinal correction in c07 worked after preserving physical
indices. The return in c03 was blocked after the selection in the second
run. The pre-dispatch observation was visible in the log, but there was
no second completed effect.

Two rapid Chrome trials without speech reproduced a changed window
title between preflight checks, with the tab strip and document intact.
In the first, the immediate return failed and 31 of 32 selections
were verified. In a separate eight-step diagnostic the title initially
lacked the selected document name and then acquired it between reads.
The [provider regression](../bench/revision/strip_race.py) failed
four cases before the fix. 03dcaf0 reconciles lagging document captions
after Select before publishing the next scene. All 32 rapid selections
were then verified, the first needing two additional reads. Logs in
.local/independent/ordinal21/stripcheck.txt and stripafter.txt. These
two probes observed the internal result only. [strip_live.py](../bench/revision/strip_live.py)
also checks external window captions for the installed trial.

Journals under .local/independent, in order

* continuous-1798481535979415300.jsonl, SHA-256
  90fbcca22cedebfd10ed74fc1b64b31934f2b6661f7446ba3b61ee956c86a09e.
* continuous-1798481861085598600.jsonl, SHA-256
  c3fc56b3cfc2936ea0aecf5a147f6b15627fe18ac6a433311872a03cd405f115.
* continuous-1798482081916962200.jsonl, SHA-256
  ad4784f4923850928a97ad0cf143ed0f4b5b2c91a6564865e7c8bd50c4395fd8.

## Development replay for 0.2.20

The [visible answer change](desktop-safety.md#who-requested-an-already-visible-fact)
in e202c97 passed 374 tests across 28 programs and the settled
live passive reader. On the repeated ten PCM cases nine passed,
including eight of nine positive goals and one correct negative
result. c06 still failed. Exit 1. No early action or visible effect,
scripted consent, extra effect, internal fault, timeout or lost audio.
Peak age 81.94 ms. Median first visible change came 5,145 ms from
activation, 3,455 ms after the first part and 1,973 ms after all
speech. Median final change came 3,196 ms after speech.
Journal .local/independent/continuous-1798478200580679400.jsonl,
SHA-256 ef28869c593fc5784a1f7d35afa5576285760c60220af86769b824122cad7f7f.

## Development replay for 0.2.19

The [calibrated veto](desktop-safety.md#speech-attribution-immediately-before-dispatch)
adds a model request on the critical path. The earlier edit exclusion also
adds two browser metadata checks to every snapshot. 993c760 used the old
Vulkan policy cache layout. 3d5ad9d primes the public speaker instruction
in place of the second browser scope instruction, keeping five 4,096-token
contexts. Disputed launches can thus need more compute. Only about 2.3 GB of
physical memory was available at one sample during the first run. Avoid
another full cache allocation. There is no change to the CPU layout.

| Source | Full tasks | Early | First from activation | First after first part | First after speech | Last after speech | Peak packet age |
|---|---:|---:|---:|---:|---:|---:|---:|
| 993c760 | 9/10 | 0 | 5,287 | 3,495 | 2,068 | 3,062 | 162 |
| 3d5ad9d | 9/10 | 0 | 5,407 | 3,630 | 2,268 | 3,160 | 305 |

Medians in ms over the eight successful positive tasks, except the peak
over all ten. Both runs refused the negative case. Both missed c06, the
stop and reversal. Both exited 1. No scripted consent, additional effects,
lost audio, internal fault or timeout. No measured improvement from changing
the public prefix in this sample. The release includes the more frequently
needed warm speaker instruction. Neither the timing nor the task score
supports a claim of continuous control. The first passive-answer mock
failed to supply the extra judgment. After adding explicit mock replies
and negative coverage, the source suite passed 371 tests in 28 programs.

Journals under .local/independent

* continuous-1798475597527927300.jsonl, SHA-256
  098fdc62a7192584c7996bb195f91a6429bf2ca1961c3f665d796904d4c6bb38.
* continuous-1798475759148537000.jsonl, SHA-256
  b69e60a1ff07a307deb5c1b9e94945f63076ba9ad384a2350fba9f3325e43013.

## Development replay for 0.2.18

The [speech-attribution veto](desktop-safety.md#who-wants-the-operation)
at 412211b passed 354 development checks across 28 programs. On ten
known [synthetic tasks](../bench/continuous/check.py) the same c06
stop and reversal failed. Eight of nine positive goals and one
refusal passed, two visible before speech end (c02, c09). Exit 1.
Median first effect 3,224 ms after the first part, 1,853 ms after
speech. Last effect 2,610 ms after speech. Peak packet age 146 ms,
no extra action, approval, timeout, fault or incomplete audio.
Journal .local/independent/continuous-1798472989882368700.jsonl,
SHA-256 417cb3f425e6673dfcbb45f94ed736ad240d7ab47caf7961f4cc3d65f550eb56.

After review, 0c3ef4f passed 358 development checks in 28 programs
and repeated the same score, exit 1. Only c09 was early. Median
first effect 3,247 ms after the first part, 1,813 ms after speech.
Final effect 2,708 ms after speech. Peak packet age 114 ms. No
extra action, approval, timeout, fault or incomplete audio.
Journal .local/independent/continuous-1798473446248403100.jsonl,
SHA-256 64dead9814fb241fc15fb9f0c8bb2703ea98c58e1e17f7c85d23599b3104517d.

The final source candidate da2ced4 added scroll and history checks.
It passed 360 tests in 28 programs. On the ten development cases
it gave the same nine complete successes and one incomplete stop
and reversal, exit 1. This run showed c01, c02 and c09 before the
end of speech by 127, 318 and 1,475 ms respectively. Median first
visible change came 4,273 ms from activation, 2,611 ms after the
first part and 1,644 ms after speech. Last change 2,455 ms after
speech. Peak age 154 ms, no incomplete audio, fault, timeout, extra
effect or scripted consent. The early count has varied even across
similar runs. It cannot establish transfer to unfamiliar tasks.
Journal .local/independent/continuous-1798473761575188400.jsonl,
SHA-256 f806ef2fa8b0b9fd301c3da48ac677df0c919879c5f56c2d02ea361934c8dec2.

## Development replay after intermediate answer support

At source 00967b9, the 28 test programs passed 350 checks. The
same ten [known requests](../bench/continuous/check.py) passed
9/10 including one negative. Again c06 requested clarification.
No early effect this time. No extra effect, approval, timeout,
fault or incomplete audio. Peak packet age 256.6 ms. On the eight
completed positive requests, median first effect was 5,040 ms
from activation, 3,347 ms after the first part and 1,905 ms after
speech. Median final effect after speech 2,724 ms. Exit 1. Journal
.local/independent/continuous-1798471058701795200.jsonl, SHA-256
3bc64cf9d2322a4accf962ae01a0eb78c04adc91fa9e7185df26a25324e03ed6.

## Development replay for 0.2.16

In the [same ten requests](../bench/continuous/check.py), 06d45bd
passed eight of nine positive goals and one refusal. The c06 stop
and reversal still caused a refusal. Exit 1. Across the eight full
successes the first externally observed change was at median 4,131 ms
from activation, 2,451 ms after the first marked part and 1,564 ms
after speech. The last appeared 2,421 ms after speech. Early results
in c01, c02 and c09 led speech end by 109, 315 and 1,512 ms. No
approval, extra action, fault, timeout or lost audio. Peak packet
age 212.1 ms. The candidate also passed 337 checks across 28 programs
before packaging. The three early changes are on familiar synthetic
recordings in development. Measure transfer separately in the installed
application with fresh requests.

Journal .local/independent/continuous-1798469540566036700.jsonl,
SHA-256 17b6b365706643271b4d5124b6dc851cfb94152c146b77af4c68e0b67b3fc498.

After review found the [preflight race](desktop-safety.md#a-second-operation-arriving-during-preflight),
the first media were withdrawn without installing. A second freeze
at f7da10b passed all 339 checks in 28 programs. On the same short
regression it passed the same nine cases, exit 1. This time only c01
and c09 were early by 116 and 1,327 ms. Median first effect from
activation 5,030 ms, from first part 3,425 ms, from speech end
1,940 ms. Last effect 2,717 ms after speech. Peak packet age 99.2 ms.
No extra effect, approval, timeout, fault or incomplete audio. These
two single runs cannot attribute a timing difference to the guard.
Journal .local/independent/continuous-1798469856796405500.jsonl,
SHA-256 4155ea223bb19885ccb2412e0b86cb392c3b57cac2b1c7b487d6111e9ba5b955.

## Development replay for 0.2.15

The [short benchmark](../bench/continuous/check.py) ran on source
e2c98b4, with no change to the original judge, ten known cases
including one negative, variable rate and nominal gaps of 0 to 300 ms.
Discard the run in .local/independent/candidate15 because a working
file changed during capture. The next attempt in retake15 stopped
before the fifth activation when a fresh fixture could not acquire
foreground. Its first four cases cannot stand in for the full ten.
The complete repeat used .local/independent/continuous-1798466138574343700.jsonl,
SHA-256 2f5f39137f49760292c923b3837456901afad9613cb1afd26dc05e6756232815.

Eight of nine positive goals and one refusal succeeded. First visible
changes in c01, c02 and c09 preceded speech end by 171, 436 and 1,507 ms.
Median first observation across the eight was 3,904 ms from activation,
2,277 ms from the first marked boundary and 1,364 ms after speech.
Median last observation was 2,359 ms after speech. One-piece recordings
use speech end for the first marker. Peak packet age 75.2 ms. There
were no approvals, extra effects, timeouts or incomplete audio. The
multi-part correction c06 caused a refusal. Exit 1. This is a known
regression with the development controller, not an installed trial or
evidence that new natural instructions will get the same treatment.

## Can an adapted relevance model sustain joint decisions?

An [independent 72-clip comparison](../bench/listener/README.md)
tested a small multilingual transformer that jointly scores the
request and every selectable title. At a median 22 ms per update,
only four of 36 visits had a correct early target without any
contradictory pair. Thirteen requests had a risky early pair. After
fixing a training data transformation the same clips gave five and
thirteen. A strict calibration veto admitted no early visits on
these 72 clips in either run. Kept out of the installation. These
are proposal counts under simulated scheduling, without actions.

## Can simultaneous CPU and GPU proposals meet?

[Current-revision probe](../bench/omni/current_tab.py), Windows source
at 73c74c8. This differs from the [single-worker test](../bench/omni/FRESH.md).
Actual desktop ASR, title ranking and Gemma planning ran concurrently
with a fourth worker classifying only the latest transcript on the CPU.
Run with the development interpreter, -I -B -X utf8, then
bench/omni/current_tab.py named or prior. Both runs hold the input mutex.
No microphone, UIA, actuator, model-based choice of page contents or user
data. The synthetic tab strip is already available at capture onset.
These are optimistic intervals, not observed window changes.

The method in 35c1ef5 preceded the new speech set. In e970c68, before
this concurrent measurement, we required the current acoustic epoch,
cleared stale votes, bounded eligibility by existing vetoes, and excluded
conflicting current proposals. The 48 PCM hashes match the serial
named study. The earlier 29 recordings were already known.

| Speech | Intended visits | Controls | Two growing CPU votes and dual title agreement | Also >100 ms to spare | Also a prior Gemma SelectTab vote | Wrong or unwanted pairs |
|---|---:|---:|---:|---:|---:|---:|
| New uncut requests | 20 | 28 | 2 | 1 | 0 | 0 |
| Previous regression | 13 | 16 | 4 | 4 | 2 | 0 |

The GPU vote could precede the latest extension, unlike the live
application's exact-current authorization. It had to refer to an earlier
independently accepted prefix with the same title match. Even this
weaker assumption eliminated both fresh opportunities. Without it n23
first had 156 ms left until revision and n36 only 74 ms until speech end.
On the earlier regression only b51 and b53 had all three signals, first
intervals 297 and 157 ms. All four earlier CPU pairs were from the same
compound study. Maximum age was 196.3 ms across 4,080 packets and
109.1 ms across 3,061 packets respectively. Maximum feeder lag was 16 ms.
Journals .local/d1-audio/current-named.txt and current-prior.txt.

No action was enabled. This arrangement missed all new corrections.
The [separate ungrounded controls](../bench/omni/FRESH.md) show how
often a CPU intent pair alone would misinterpret uncut speech. The
few overlapping windows do not establish safe execution or transfer.

## Can an early proposal still refer to the current utterance?

The [five-study reconstruction](../bench/timeline/README.md) found
just one timely published plan with a matching first operation among
48 requests starting with a tab or motion. Published plans capture
only complete responses. The [live observer](../bench/timeline/live.py)
records the earlier moment when a partial token sequence has only
one legal tool completion, as well as current revision and acoustic
epoch, ranking, matching, cancellations and calls toward the actuator.
This is a development observer around the installed 0.2.12 modules.
It preserves the independent browser controller and its scope checks.

The first six uncut compound requests all required an initial tab
selection. Before speech ended there were 156 speech publications,
83 planning calls, 77 interrupted calls and 50 initial tool callbacks.
Of 20 select-tab callbacks, **zero** still addressed the current
revision. Three callbacks of any type were fresh, two application
opens and one new tab. They were ineligible. In two cases the title
matcher returned a candidate on some queries, 13 hits in 417 calls
including repeated checks. The proposal and operand never met all
the conditions to act.

In the full twelve-request replay 95 first tools included only 14
current ones, ten waits, three opens and a new tab. No early action.
The original external judge credited 5/12 including 3/9 positive
requests. Median first and last effects after speech were 4,144
and 5,238 ms. Peak packet age 409 ms. Observation can affect timing.
An initial preflight expected the offline reviewer among deployed
scripts, then the comparison was corrected to check the four runtime
files originally used. The application did not change.

Journal .local/flow_holdout/trial-1798454210116458500.jsonl,
SHA-256 4d2d5919ba262eae63119746b3a81f116c3f668fb29c6a5d490d557087940461.
The separate counters in .local/timeline/trial-1798454210116458500.json
have SHA-256 bf0116d543cebee214eb308fd8682ff9b34fd49d1f438489f1269ee3cdd1075d.

### Would a perfect prediction of the next revision have helped?

Independent retrospective review of the instrumented run above
considered starting an exact next-revision forecast as soon as the
first unambiguous tool was available on the current text. Require
both growing revisions to remain eligible in the same epoch. Even
giving the second decision zero cost leaves zero opportunities for
the first eight requests requiring a tab visit in that trace. All
20 select-tab callbacks in the first six requests were already
23–564 ms late for the first decision.

Removing the wait before each observed model call, retaining its
actual duration, would leave one of those 20 callbacks current.
On b54 revision 11, 631 ms between revisions minus 515 ms to the
first tool gives 116 ms. There is no record that the next revision
selected the same target. This is a timing counterfactual, neither
a new execution nor an estimate for unobserved, cancelled calls.
The later independent sets do not record every partial callback.
This analysis cannot establish a bound on a different scheduler.

## Causal verification through the native library

The [direct inference test](../bench/batched/measurements.md) records
two fixed workloads, three real synthetic ASR timelines and separate
Windows GPU counters for the installed engine design and a development
alternative using the pinned b13368 C ABI. An initial run combined
two checks in one purportedly serial measurement. The corrected
comparison and the optimization study used the same mode order.
The native worker placed all 43 layers on Radeon. The fast check
tests the greedy token against the grammar before falling back to
full selection. In the optimized run 462 tokens passed this check and
20 required the fallback. Without batching, direct inference provided
15 first tools before expiry in 56 attempts, versus six in 57 with
HTTP. Median replacement to that tool among successes was 207 vs
354 ms, while cancellation took 37 vs 10 ms. With the full source
checks none of the modes supplied a live pair for the scroll request.
These are synthetic text timelines. No tool count establishes a
visible change. See the [auditor](../bench/batched/audit.py).

## Direct native decoding with concurrent speech and input

The [source comparison](../bench/batched/source.py) at f8ef20f
changed the engine adapter, keeping the controller, pulse cadence,
revision checks and application observers intact. An earlier preflight
resolved a module with the same name in Alpha and failed before the
engine started. The runner now checks the coordinator's actual path.
The ordinary reference used the same desktop code at 09c6fd1.
These are development regressions on known synthetic clips.

| Transport | Group | Full goals | Correct no-ops | Early visible | First after part | First after speech | Last after speech | Peak packet age |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Authenticated loopback | Short | 8/9 | 1/1 | 2 | 3,054 | 1,425 | 1,691 | 109 |
| Private child with C ABI | Short | 8/9 | 1/1 | 4 | 1,578 | 496 | 1,349 | 192 |
| Authenticated loopback | Complex | 3/9 | 2/3 | 0 | 4,754 | 4,754 | 4,866 | 349 |
| Private child with C ABI | Complex | 3/9 | 2/3 | 0 | 4,044 | 4,044 | 5,048 | 213 |

Medians in ms over complete positive results, ages over all tasks.
The short group includes 0–300 ms synthetic gaps and single clips.
All streams reached the boundary without a detected timeout or
extra action. A one-pixel difference from the exact bottom in the
browser did not satisfy the external judge. The original verdict
stands. The two complex runs had identical per-task outcomes.

The worker reported all 43 layers on Radeon, peak process RSS 8,002
and 7,988 MiB. The counters sampled no unexpected TCP connection.
It finished 51 of 129 exchanges on short speech and 80 of 293 on
complex speech. All other exchanges were cancelled. Median delay
from request to first piece on requests that returned one was 158
and 170 ms. A piece does not determine the full requested effect.
The direct worker improved time to first effect on one short run.
It supplied no extra complete goals, no early complex success and
slower cancellation on the independent timestamp replay above.
Retain the managed server in 0.2.12.

The ordinary synthetic journals in .local/independent and
.local/dev-flow are continuous-1798451627567082600 and
trial-1798451730545848300. The direct journals are
continuous-1798452321915974300 and trial-1798452442021693700.
Corresponding .local/batched records short-1798452321466865200.json
and long-1798452440899853800.json were complete with matching journal
hashes. The direct runner returned nonzero for both imperfect scores.

## Can an encoder identify an evolving request before the next word?

The [span study](../bench/spans/README.md) trained the last two of 22
RuModernBERT layers and a token-level pointer on 136 manually written
requests and prefixes derived from them. No fixture labels, app names,
example actions from acceptance tests or automatic phrase substitutions.
The pointer marks an initial explicit existing-tab request by subject.
Offset zero is abstention. The fit, including 282 training texts,
32 separate calibration cases and the procedure, was frozen in c5d3ae8.
Another evaluator released [120 held requests](../bench/spans/held.py)
in e29f8e8 after committing to SHA-256
d77daa831ed7121087f0d313a2f0b5e6f512ee55ffc53746f889e61bf3d34dc8.
The two-thread CPU test completed in 323.14 seconds, 1,513 MiB peak.
Weights existed only in memory. Journal .local/engine-lab/spans.txt.

| Speech revisions | Threshold | Correct endpoint pair on positives | Wrong pair on positives | Wrong pair on negatives | Median / p95 ms |
|---|---:|---:|---:|---:|---:|
| 2,068 held | 0.5 | 20/48 | 4/48 | 10/72 | 67.27 / 91.59 |
| Same | 0.97248 | 6/48 | 1/48 | 1/72 | 67.27 / 91.59 |
| 879 previous browser ASR updates | 0.5 | 11/24 | 1/24 | 5/29 | 69.80 / 95.05 |
| Same | 0.97248 | 3/24 | 0/24 | 1/29 | 69.80 / 95.05 |
| 406 eighth and ninth study ASR updates | 0.5 | 2/9 | 0/9 | 1/21 | 65.35 / 100.87 |
| Same | 0.97248 | 0/9 | 0/9 | 0/21 | 65.35 / 100.87 |

Two timely votes on growing text can repeat the same error.
Positive and false pairs can coexist within a single utterance.
The strict threshold exceeded every observed wrong calibration score
by requiring a strict inequality. It abstained on all 72 held negative
finals but four had an incorrect timely live vote. On positives, six
of 48 final spans were correct and one was incorrect. No actual input
was sent. The historical tests include withdrawals where future speech
would revise a plausible earlier request. None of these trials included
concurrent ASR or target grounding. The detector is excluded from Desktop.

## Speculative acoustic endings

[Forecast](../bench/speech/forecast.py) deep-copies both incremental
states and the leftover audio of the INT8 GigaAM stream every 160 ms
after onset. The clone is flushed using only available PCM. The original
stream continues. On the [16 synthetic clips](desktop-speech.md)
its revisions and final text were identical with and without branching.
Of 236 distinct live forecasts, 97 exactly anticipated one of 216
eligible unsealed revisions. The lead on matches had a median 205 ms,
63 exceeded 200 ms. Median branch compute 40.55 ms, maximum 88.44 ms.
CPU use for 61.74 s of PCM rose from 62.86 to 119.47 processor seconds.
Projected peak queue age rose from 64 to 104 ms. Across all eligible
revisions the median projected saving was only 11.87 ms.

An optimistic model with 228 ms to the first tool and 100 ms of checks
would fit 98 live intervals versus 25 without precomputation on the
same branched stream. This calculation assumes a new idle inference
lane for every revision. None of these opportunities establishes
intent, authorization or an observed effect. See .local/engine-lab/forecast.txt.

In the first [serial implementation](../bench/speech/anticipate.py)
the actual short PCM trial passed 9/10 with three early successes.
All three scheduled forecasts expired, so the ordinary pipeline
produced the early effects. Median first and last effects after speech
1,442 and 1,677 ms, peak packet age 400 ms. The stop and reversal
case had no movement. See continuous-1798449039699371800.jsonl.
The harness overlays a separate development scheduler and decoder.
The source digest does not include that instrumentation.

On the longer PCM tasks the scheduler started 48 forecasts, obtained
11 eligible first tools and consumed five on exact revisions. It
passed 5/12, 0 early, with three successful effects and two scored
refusals. First and last median effects after speech were 4,323 and
5,389 ms, peak age 603 ms. A quoted instruction was also withheld,
but the specific refusal did not match the fixed scoring rule.

At 459409b a second variant retained a forecast while the actual
text extended into its unfinished word and shed speculative work if
the active decoder trailed the packet clock. A hit still required
an exact match. Short trial 9/10, 0 early, three hits in 44 attempts,
median first and last effects after speech 1,498 and 1,753 ms, peak
age 222 ms. Complex trial 5/12, 0 early, 11 hits in 92 attempts,
4,062 and 5,906 ms, peak age 380 ms. Both long runs moved partway
instead of reaching the end of one page. No improvement in completed
requests. Keep both variants outside the product. Short journal
continuous-1798449454338033300.jsonl and long journals in .local/dev-flow
trial-1798449142797332100.jsonl and trial-1798449555967731600.jsonl.

## Earlier studies through installed 0.2.7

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
