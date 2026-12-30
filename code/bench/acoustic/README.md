# Does the current audio already request a named tab?

## Result

The [implementation](study.py) was committed at b67ad3e before
[held disclosure](held.py) in 78a71cd. The initial transfer loader
expected audio for an Orbit follow-up that could not start because
its prerequisite failed. The trial stopped before training. Commit
4167c34 skips only such dependent rows. Repeating with --measure
--single --transfer took 275.77 seconds. Four CPU threads, Torch
2.16.0+cpu, 1,740 MiB peak process working set. The 72 single clips
are identical to the [direct NPU comparison](../omni/README.md).

| Held split speech | Pair before end / 12 | Within 300 ms / 12 | False pair / 48 | Premature pair | Persistent pair on repairs / 12 |
|---|---:|---:|---:|---:|---:|
| Current chunk, fixed | 12 | 5 | 43 | 9 | 12 |
| Current chunk, strict | 1 | 0 | 0 | 0 | 0 |
| GRU, fixed | 9 | 5 | 9 | 1 | 7 |
| GRU, strict | 6 | 1 | 4 | 0 | 4 |

The strict GRU head ran in 0.224 ms at p95, with 44.51 ms p95
from packet arrival and 120.45 ms peak queue age on the held split
clips. Only one positive pair arrived within 300 ms of the designated
first clause. None did on two distinct growing transcripts in that
interval. Median first positive delay among six hits 389.4 ms.
False pairs included two mentions, another action and one unclear
request. On the single renditions this same head gave 5/12 pairs
and 4/48 false pairs. The fixed version gave 8/12 and 10/48.
The strict GRU gave no timely positive in either Link or Orbit,
with eight broad tab-first cases each. No false pairs there.

The advance condition failed. These votes do not identify a target,
prove a correction, or address confusion between speakers. There is
no trained component in the installed app. Local log
.local/d1-audio/acoustic-full.txt, SHA-256
C6634B6F7357F6A70F60E6F0463A48AF412DDB83CA735301A81AB5036A44D1F0.

Protocol fixed before receiving evaluation text, 28 December 2026.
Development only. No desktop, input owner, runtime hooks in the product,
screen contents, stored PCM, model download or UI operation. Never use a
positive score to grant an action. This experiment has no access to the
tab strip and cannot know whether the requested subject is present.

## Frozen design

* The question concerns the first explicit request to select an already
  open tab by its subject. Neither opening a site nor finding a fact on
  the current page qualifies. No transcript or title enters either head.
* Three disjoint partitions of independently authored Russian utterances.
  Fit on 96, calibrate on 24, then test on 72 withheld by a separate
  author until code freeze. Six strata. In **tab** the first part already
  specifies the request and its subject. In **repair** it does so too,
  but the second part withdraws or changes that subject. The remaining
  four strata **other**, **local**, **mention**, **unclear** never require
  a named-tab movement. The detailed labels are for evaluation only.
  Do not use any acceptance task for fit, calibration or model selection.
* Synthesize both parts separately, trim to active 10 ms blocks and join
  with 0, 100, 200 or 300 ms of silence. Balance silences and speaking
  rates independently of content. The end of part one is a designated
  reference point, not measured semantic sufficiency. A negative may
  sound identical to a request until quite late. Report that risk.
  This laptop has one pinned local Piper voice. Neither changing its rate
  nor splicing clauses establishes generalization to real speakers.
* Use the production weights, INT8 linears and 160 ms streaming context.
  Average only frames from the current emitted acoustic chunk. Compare
  logistic regression on this vector with a small one-directional GRU
  carrying previous acoustic evidence. No completed-word rule, transcript
  feature, phrase patterns, punctuation detector, intent dictionary or
  per-case threshold. Train with temporal binary labels. A positive begins
  at the end of the designated request and ends at the onset of a repair.
  Mask a repair's first 320 ms from the training loss because the
  replacement cannot necessarily be identified immediately.
* Fit only may use four utterances at once through the native chunk-masked
  encoder, with padding excluded from loss. Quantization scales can depend
  on the batch. No calibration or evaluation score comes from that path.
  The measured path reads each unflushed DesktopDecoder in 40 ms packets.
  Time the two heads independently on the same emitted states. Project
  each serial service clock from packet arrival and carry its own debt.
  Report CPU wall cost, p95 head time, decision delay, maximum packet age
  and evidence still live before the next changed transcript. No IPC,
  planner, confirmation, UIA or input cost is included.
* A candidate needs two adjacent emitted chunks over threshold. Compare
  0.5 with a separately calibrated strict threshold per head. The latter
  is at least 0.5 and strictly exceeds the largest pair score on calibration
  negatives, before a positive boundary, or at least 320 ms into a repair.
  No threshold sweep on evaluation data. Count both single and paired
  false activations **anywhere**, not only final classifications.
  Separately count pairs on distinct growing ASR revisions. Repeated
  acoustic scores on identical text are not independent permissions.

## Predeclared decision

Advance the strict GRU to a second **shadow** study only if at least
6 of 12 held tab requests have a pair between the designated boundary
and 300 ms later, strictly before speech ends, with zero premature
pairs, zero pairs on the 48 negatives, zero repair pairs from 320 ms
after the correction onset, p95 head time below 10 ms and peak packet
age below 850 ms. Separately report every repair pair, including ones
before the speaker changed course. Count a missed or too-short utterance
in its full denominator. Report successes and errors together.

Neither passing this test nor an apparent early match relaxes the
controller's exact speech, history, target, age or foreground checks.
The next question would be whether a revocable scheduling hint coexists
with a corroborated, current plan and helps a fully observed goal.

## Reproduce in native Windows

The first command checks synthetic timing logic and the fit/calibration
composition with the standard library only. It never opens the held set.
After releasing the independent `held.py`, use the second command.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\acoustic\study.py
& .\.local\py\python.exe -I -B -X utf8 bench\acoustic\study.py --measure
```

The independent author's prior SHA-256 commitment to `held.py` is
`00eab7d6de725b244139a45a8a1a290630a4dd31312681fe06f9f85330739171`.
The renderer accepts LF or a CRLF checkout of the same source. Only
Python literal data are read. The study keeps the original waveform
length, discards the incomplete final packet, and makes no flush call
on the test clips. Two adjacent audio scores can see the same text.
`asr_pair_300` requires a strict literal extension of nonempty text on
the second chunk. It says nothing about semantic or whole-word stability.
A pair expiring before its projected return gets no success credit.
Every false pair is counted even when it would have expired.

Optional switches on the second command:

* `--exact-fit` uses packetwise features for fit too. This is a separate
  sensitivity control, never a way to select the better held result.
* `--single` renders all 72 held utterances in single Piper calls to
  check dependence on the splice. No internal time labels are inferred.
* `--transfer` adds the published Link and Orbit recordings, re-synthesized
  and checked against their original PCM digests. The first independently
  expected tab transition can include relative moves and history. Treat
  those broad categories as transfer diagnostics only.

For an independent audio comparison the renderer accepts `--held`,
`--single`, `--cal` or `--fit` in the same interpreter. Capture its
JSON lines through a private pipe. Each carries index, kind, base64 mono
signed 16-bit little-endian 16 kHz PCM, SHA-256, end_ms, prefix_ms and
tail_ms. The last two are null on a single synthesis. Do not feed any
metadata to a classifier.

CPU planning estimate only. A prior [unpaced INT8 run](../../docs/desktop-speech.md#dynamic-int8-on-the-cpu)
used 0.261 wall seconds per second of audio on four Torch threads.
At 4–5 seconds per item, packetwise evaluation of 96 items alone
would cost roughly 100–125 seconds. Budget 3–5 minutes including
training and synthesis, plus roughly 2 minutes for both extra evaluation
sets. The encoder batch speed is unmeasured. Use one process at a time
and preserve the original scores if a run fails.
