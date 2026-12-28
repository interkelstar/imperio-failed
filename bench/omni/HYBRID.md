# Does a fresh text check overlap the audio proposal?

Run from the repository root in PowerShell. The first command verifies the
published sources, checks the scheduler with fake results and computes timing
bounds. The second additionally runs local CPU inference. Both require the
original `.local/d1-audio/grounded.txt` pinned by SHA-256 in
[hybrid.py](hybrid.py). See [the audio study](README.md) for its provenance.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\omni\hybrid.py
& .\.local\py\python.exe -I -B -X utf8 bench\omni\hybrid.py --measure
```

No D1 server, microphone, UI observations, input or downloads. CPU mode
requires the existing desktop MiniLM and E5 weights and the verified
MiniLMv2 NLI checkpoint in `.local/nli-lab/mini`. The output is JSON lines
with synthetic IDs, counts and timings. Missing counters mean zero.

## What the overlap means

The reference is the first requested change to an inactive tab in the
original observed order. It covers all 71 complete clips and the same 29
streaming clips as the audio study. Nothing here assesses subsequent lookup,
page contents, scrolling, focus, successful dispatch or visible effects.
An active-page task counts as staying. Relative references remain in the
denominator even though the text head targets explicit topic selection.

* Each recorded D1 top choice is only a candidate, usable from reply time
  until the next 320 ms cut or speech end, whichever comes first. The
  `joint` variant requires the original D1 confidence and veto checks too.
  `same_cut_revision` additionally requires unchanged text publication from
  audio cut to overlap. Other variants allow the *candidate* to lag the
  transcript. It can only remove matches from independent CPU evidence.
* A single simulated CPU lane starts a new index for every strip at time
  zero. Each ASR publication triggers fresh serial intent and operand
  inference independently of D1. A waiting revision superseded before the
  lane frees is dropped. An in-flight job still occupies the lane, but a
  late result cannot start or maintain a chain. Every publication, even
  identical text, expires the previous result. The currently available
  text and the candidate have to overlap strictly before both deadlines.
  CPU comparisons use identical timings, including both encodings even
  when ablating intent.
* Intent uses the final CLS of the six-layer MiniLMv2 NLI encoder with a
  fixed Russian role description, without any titles or D1 signal. Fit a
  balanced ridge head as in [paired_probe.py](../safety/paired_probe.py)
  on the 282 independently written and truncated views returned by
  [study.training](../spans/study.py). The label is whether the annotated
  initial topic request is present. Use score above zero. The stricter
  comparator must also exceed every negative score on the 32 complete
  development calibration texts. The evaluation cases provide no labels
  for fitting or threshold selection.
* Grounding uses Desktop's `TabIndex` and `Agreement` on all available
  titles, including competitors and the active tab. The `pair` check needs
  a prior matching revision among eight consecutive agreements with a
  word boundary and further text. A rejected or superseded check breaks
  the chain. For `guarded`, also break on Desktop's published-text vetoes
  for caution, embedded text, quotation, questions or presentation. The
  journals omit some raw quote, epoch and revision metadata. This proxy
  cannot certify the live guards. The final comparison uses fresh primary
  title evidence and the last sealed transcript, without pair or live
  veto requirements.

Compare **cpu_pair_guarded** against **top_cpu_pair_guarded**, then inspect
the same-revision, joint and strict controls. `title` and `title_pair`
isolate whether the operand was even available. Count any wrong window
as exposure, even if a later one recovers. A future withdrawal can make
a once reasonable match hazardous. Only two split repairs have an annotated
second-clip onset. `risk_after_repair_onset` tests the proposed decision
time against that boundary. No such annotations enter the decisions.

For trials with a correct window and no wrong window, `first_lead_ms` is
the remaining speech, `first_text_ms` the time before text expires, and
`first_overlap_ms` the time before **either** signal expires at the first
match. `any_room_N` counts those trials with any such window lasting at
least N ms. `also_right_on_sealed` additionally requires the corresponding
final destination. `after_end` takes the later of the two serial lanes'
projected final arrivals.

## Timing audit without CPU inference

There are 471 unsealed publications before speech end. Requiring only two
growing texts and a timely D1 top choice gives the following diagnostic.
No text meaning or title evidence has been established at this point.

| Candidate timing | Any right / 13 | Right only / 13 | Wrong tab / 13 | False switch / 16 | Median first overlap on right-only trials |
|---|---:|---:|---:|---:|---:|
| Current ASR can advance | 9 | 8 | 3 | 6 | 38.58 ms |
| Same ASR since D1 cut | 7 | 7 | 2 | 5 | 40.08 ms |

With advancing ASR the eight clean trials had median lead 3,914.21 ms,
yet none had a 100 ms overlap. Risks included three changed targets,
four withdrawals and two prohibitions. Both annotated repairs still had
wrong windows after the correction began. The count with *any* correct
window is an optimistic timing bound. Filtering can increase the smaller
clean count by removing a wrong window.

These are separate historical ASR, D1 and CPU clocks. The encoders share
model families and can agree on the same error. D1 alone used 546.83 CPU
seconds over 104.56 s in the audio study. Concurrent resource contention,
scene validation, speech age and effect latency need separate measurement.
The benchmark has no execution authority.
