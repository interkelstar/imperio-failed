# First destination on published Russian ASR with D1-2B

Frozen before inference. This retrospective screen cannot issue actions.
It measures selection of the first inactive tab or no switch, including
withdrawals, replacement destinations, reported speech and prohibitions.
It says nothing about a second step, a correct answer or a visible effect.

## Reproduction

Run the metadata and scheduling audit from the repository root.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\d1_text\replay.py
```

For an authorized measurement, close other model owners, keep the host
isolated and use the same command with the additional options below.
Omit --cpu to skip the separate CPU comparison.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\d1_text\replay.py --measure --cpu
```

Use the prepared [FastFlowLM D1-2B-NPU2](https://huggingface.co/FastFlowLM/D1-2B-NPU2/tree/79a934a74004c4571160408a03e3809a4bdf31c9)
under .local/d1-text/models. SHA-256 of .local/d1-text/MANIFEST.sha256
is 6bc7e0d2e7679e6e992270a6e036cbc1031f364bfed83f4927d3d173b95bb329.
Dry mode checks this digest, the pinned catalog, the eight filenames,
aggregate size and published source digests. Only measurement hashes all
model files and the existing FLM executable and d1o_npu.dll. Use the
[shared runner](../omni/runner.py) with the explicit text preset. The
stock portable FLM 1.0.17 catalog uses the shared accelerator folder name
for d1:2b. The weights and the --decision d1:2b argument are specific to
the text model. The default audio preset and pins remain unchanged.

The private process has updates disabled, an isolated profile, blocked
proxy defaults and a PID-checked loopback listener. Keep the existing
Python network audit, sampled process-tree checks and Windows job cleanup.
An error ends the run. No fallback, microphone, synthesized PCM, UI
observation, transcript correction by hand or model download. Keep the
console log and ignored .local/d1-text/replay-*.jsonl private. A complete
run prints a journal digest after the server and network checks finish.
The journal contains synthetic identifiers, clocks and decisions. CPU
details and summary statistics go to the console. Record child CPU time,
sampled RSS and PID-specific compute engine peaks as diagnostics. Peaks
alone cannot prove operator placement.

## Inputs and comparison

Reuse the [archived browser cases](../omni/grounded.py) with all five
pinned manifests, original tab order, selected tab and observed previous
tab only on linked gestures. Every case has exactly one nonempty final
publication. Score all 71 finals (41 switch, 30 stay). For the same 29
evolving cases (13 switch, 16 stay) use all 488 nonfinal publications,
471 before speech end and 17 at or after it. Maximum 559 scored calls.
The original audio cuts identify the common cohort only.

Send the exact current Russian ASR string, all six or seven titles and
the same two [questions](../omni/grounded.py) as the audio study. Send
no media, final flag, expected destination, corrected reference, case
identifier, timestamps, future text or page contents. Use a single
unscored greeting on two dummy titles to report first request cost.

Report the model choice (top) and the preselected primary rule (joint).
The active tab and explicit stay both mean no movement. Count active
choices separately. Joint retains an inactive destination only for choice
probability at least 0.5 and withholding score below 0.5 from the same
call. These outputs are correlated. Compare final counts directly with
[the audio totals](../omni/README.md). Live clocks and input exposure
differ between studies. A faster lane can see more opportunities for error.

## Clocks and risk

For each evolving case, pace D1 by the recorded publication times on a
monotonic wall clock starting at the first event. A busy call completes
and occupies the lane. When free, take only the newest waiting update.
Even nonfinal text published after speech end consumes service time.
Measure HTTP, serialization, listener checks and reply extraction. Report
queue wait, missed publications, stale calls, final delay since publication
and since annotated speech end. No ASR model runs concurrently. These are
replay times for recorded publications, with no simulation of contention.

A live vote must finish strictly before both speech end and the next
publication. A pair requires identical inactive destinations on adjacent
live revisions with strict text prefix growth. Skips, late replies, stays
and changed text break the pair. A word pair further requires a boundary
and new alphanumeric content after that prefix. The reserved pair needs
strictly more than 150 ms left after the second reply before either
deadline. This is hypothetical UIA time. No UI operation is attempted.

For each rule count every episode with any wrong live destination as
risk at that evidence level, even if a later answer is correct. Count
risks at or after known repair onset by reply time. An onset is available
only for some split recordings. Never infer one for single-take speech.
Consistent means a correct live proposal, no wrong live proposal of that
level anywhere in the case and an exact final. Also report wrong
singletons, false switches on stays, wrong destinations on moves, misses
and per-kind totals. Absent counters are zero.

The primary joint screen merits a new independent study only with at
least 21/41 correct final switches, zero wrong final destinations, zero
final false switches, at least 7/13 consistent reserved word pairs and
zero risky word pairs even without the reserve. These exploratory minimum
coverage thresholds require a majority on each positive denominator.
Never infer permission to execute from a pass. No retrospective tuning.

## Optional CPU diagnostic

After FLM exits, build a fresh [TabIndex](../../src/desk_match.py) per
case from the same titles. Use the local E5 and MiniLM CPU encoders and
ordinary ranking without cross-revision retention. This resolves names
only and cannot independently establish intent. Charge measured index
construction from case time zero and measured lookup on a projected
single latest-only CPU lane. Compare CPU alone and agreement with each
D1 rule on exactly the same publication, using the later reply time.
Reapply every deadline and adjacency check. This estimates overlap
between separate measurements. It cannot establish simultaneous latency.
