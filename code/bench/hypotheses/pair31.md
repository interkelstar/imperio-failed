# Paired installed speech diagnostic · 0.2.30 and 0.2.31

Freeze this protocol and both Python files before starting 0.2.31. Use
one pass in the original Cirrus order against the published
[0.2.30 run](results.md). Its synthetic journal
`.local/hypotheses-1798524072467166600/manifest.json` must hash to
`3ad2876689cc69393daecdd27f21f4e1c48ee08adb5874e54eeaada8138b5d5d`.
This is a diagnostic of concurrent listening and semantic proposals.
It provides no independent acceptance result or action authority.

## Run

The first command audits public synthetic evidence and inert edge cases.
For the second, close Imperio and reserve exclusive access to the models.
Supply the verified inventory path and SHA-256 from the installation
receipt, plus its full 40-character build commit. The commit is a provenance
label supplied by the operator. File identity comes from the independently
pinned inventory, including the host, service and imported source hashes.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\hypotheses\pair31.py --check
$inventory = '.local\delivery\release-<id>\installed.json'
$pin = '<installed.json SHA-256 from the verified release>'
$source = '<full source commit from the build>'
& "$env:LOCALAPPDATA\Programs\Imperio\.local\py\python.exe" -I -B -X utf8 bench\hypotheses\pair31.py --run $inventory $pin $source
$journal = '.local\hypotheses-<number printed by run>'
& .\.local\py\python.exe -I -B -X utf8 bench\hypotheses\pair31.py --audit $inventory $pin $source $journal
```

Only `--run` starts the private workers and the original synthetic
renderer. It writes one new journal in the project under `.local`.
Record the printed SHA-256 values for the manifest and `paired31.json`.
The comparison file records both manifest digests. Audit requires the
same installation inventory file and reproduces the comparison in memory.
An interrupted run remains incomplete. Do not select or splice retries.

## Fixed procedure

Keep the original [protocol](protocol.md), rendering, packet deadlines,
workers, monitoring and service checks. Check the original harness against
the .30 manifest. In memory only, adjust the two installed-version
assertions and require `proposal.source.same_input(reading)` before ending
the wait for a matching final. A key alone can collide after a correction.
The archived .30 journal has no live proposal sharing a final key.
Both original and revised readiness definitions are retained for audit.

Use the installed private interpreter and installed source modules. Run
only `Session._listen` and `_infer` on a fresh synthetic scene per clip.
No GUI, microphone, input, UIA observation, decision consumer or action.
Require all 24 original clip keys in order, matching unpadded and padded
waveforms, and all 2,527 scheduled 40 ms frames decoded. Keep the 850 ms
packet limit. Reject faults, dispatch, pending jobs, timeout, inventory
drift, external connections detected by the sampler or incomplete cleanup.
Report a frame or more of delivery lag, minimum RAM and commit headroom.
Do not interpret timing as a like-for-like comparison across backends or
if a frame deadline slips by 40 ms or more.

## Frozen measurements

* The primary recognition latency is the first nonempty published text
  from clip start. Also time the first nonempty positive-size decoder reply,
  first publication with a nonzero formed boundary and final seal. Compare
  the decoder reply sequence without timestamps, all speech values except
  the new chain field, and the raw sealed text separately. Score exact
  normalized words against the published request and micro word error rate
  by unit-cost word edits over reference words. Missing seals count as
  empty text. Guarded seals still contribute to recognition quality.
* Count every draft assignment, including partials and completions.
  Active excludes only empty, wait-only, stop-only or mixed wait/stop
  output. Early requires publication before both release and the unpadded
  waveform end. Keep historical key-and-epoch counts. Require matching
  revision too for a current draft. Check that the key, words, seal and
  chain are unique per revision. Count already stale active drafts and
  stale whole-route matches, with their own denominators. A publication
  can be current and still be superseded a moment later.
* On positives, time the first current active draft with the expected
  first tool, even if partial. Exclude quoted, indirect, guarded and
  post-release unsealed drafts. Time the first complete proposal starting
  with that tool and the first complete exact ordered route separately.
  Track earlier wrong first tools. For final readiness require flush, a
  valid sealed reading in the last epoch and the latest complete proposal
  for that sealed revision. Use the latest timestamp of those three.
  Report final first-tool and whole-route matches separately. A switch
  alone never matches a request requiring a subsequent read.
* Show the 16 independent positives, four history-dependent positives,
  three reports or withdrawals and one missing source separately. Also
  group the five independent requests requiring a read. Track active
  negative publications and missing outcomes. Give neither negatives
  nor the absent source credit for a matching tool.
* For each timing retain counts, median, nearest-rank p90 and p95, and
  maximum. Subtract .30 from .31 on each common observation before
  summarizing. List newly available and lost observations by key.
  Report changes in coverage and stale exposure alongside any faster
  paired median. Never assign zero delay to absent answers.

The first suitable proposal is an optimistic semantic milestone.
Actual dispatch, consent, target identity, disambiguation, final answers,
visible latency and task completion remain unmeasured. One historical
pair cannot isolate a CPU change from scheduling or other build changes.
