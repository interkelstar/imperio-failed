# Estuary replay diagnostics

This is a development workload on disclosed synthetic PCM. It does not update
the acceptance evidence or estimate holdout accuracy. The reference is the
separate full Estuary series with the corrected observer. The original
interruption remains in the acceptance archive.

## Running

Use the repository root in native PowerShell. These two checks only read the
sealed files and exercise timing probes on inert stand-ins.

```powershell
& .local/py/python.exe -I -B -X utf8 bench/estuary_replay/check.py
& .local/py/python.exe -I -B -X utf8 bench/estuary_replay/replay.py --check --all
```

Only run the following with exclusive control of the test desktop and models.
The installed EXE will perform real actions on disposable Chrome windows.
Use one invocation per requested language backend. This example targets the
verified 0.2.24 installation.

```powershell
$python = "$env:LOCALAPPDATA/Programs/Imperio/.local/py/python.exe"
$inventory = '.local/delivery/release-svjotd46/installed.json'
$digest = '90cd2990701d5a0003c81d7d02485826854e590dde5a8d62fb232c700408c5b6'
& $python -I -B -X utf8 bench/estuary_replay/replay.py --run $inventory $digest --backend cpu --keys b858 b858 b858
```

Use `--backend auto` or `--backend vulkan` for the other settings. Use
`--all` in place of `--keys ...` for the full original order. Supply the new
verified inventory and digest for a compatible later installation. All files
in the inventory are checked before the supervisor starts the installed EXE.
The EXE verifies its code and interpreter again. The archived Marina adapter
requires the original Chrome build. It checks the input mutex, blocks real
microphone use and limits actions to its own disposable profile. Synthetic
activation goes through the private callbacks. No settings are persisted.

Each invocation has one resident Host. Each independent occurrence starts
with a new profile and an empty interaction history, including identical
repeats. Model residency and the previous erase workload can carry over.
Use separate invocations to repeat from cold start. A return must immediately
follow its real predecessor in the requested order, for example
`--keys b842 b843`. It is skipped if that predecessor failed. The original
full synthesis order, chosen seeds, PCM hashes, stimulus pacing, local pages,
UIA observer, gesture and effect checks are retained. The complete PCM bank
is regenerated and validated in memory even when only one key is used.

## Reading the evidence

The supervisor prints a fresh ignored `.local/estuary-replay-*` directory.
The request, loaded engine, completed rows, optional interruption and
controller exception locations are stored there. A nonzero process status
means a technical failure. A successful process can contain unsuccessful
tasks or stale packets. Inspect the rows. Loading failures have a separate
`loading.json` when engine startup was reached. It shows launch and restore
attempts by backend, including the automatic CPU fallback when observed.

Each `diagnostics.jsonl` row has the original synthetic judge result and a
timing ledger, or a skipped dependency. Compare the requested and actual
language backend. The speech worker runs on CPU in all three modes. Times
are milliseconds relative to the original activation reference. Startup has
its own origin. All live measurements are buffered until the gesture ends.

* `capture` spans the call to Session.feed. The expected packet cadence is
  40 ms. `dequeue` records the original age and depth report. Packet ordinals
  start at one on each side.
* `feed` covers Stream.feed for real input packets. The gap before starts at
  the dequeue callback. The gap after ends at the next queue read attempt,
  excluding that wait. It can include publication and other work. It is
  absent when no further read occurred. `publish` spans Session._publish.
* `exchange` covers the actual Worker.exchange call. PCM, right context,
  ordinary finish, rescore and reset are distinct. Completed reports give
  the child's elapsed `giga_ms` including marker work, parent remainder
  `ipc_ms` and preceding lock wait `lock_ms`. The remainder includes host
  scheduling. The child supplies no absolute timestamps or CPU time.
* `ask` and `prepare` include host-side waits. `receive` spans the local
  inference reader including connection and cleanup. Overlap with feed is
  the union of intersecting wall intervals for each kind. It does not prove
  device contention. Cancellation can be normal. No prompts, tokens, PCM
  or socket contents are added by the timing probes.
* In the 0.2.25 replay, `visit_question` and `visit_goal` distinguish
  the two checks for a follow-up answer. `visit` records only the
  presence of the source receipt, named receipt, anchor and a successful
  rebind. `refusal` reports up to six code locations from the desktop
  modules, never exception messages, arguments or screen values.
  Exceptions may be caught or translated before a final outcome.
  Compare the final receipt separately. This instrumentation runs only
  on the synthetic gesture inside the developer's replay harness.
  The subsequent diagnostic also records four final speech flags,
  caption-frame and label-frame changes, layout ordering, counts of
  missing and new identities, and changed field counts by UIA role
  during named source comparisons. It exports no labels or identifiers.
* `ingress_failure` identifies the rejection side. A producer rejection
  samples the oldest queued packet just before cancellation without taking
  the queue lock. The sample can race the consumer. It is distinct from a
  consumer's measured dequeue age. A rejected incoming frame can appear in
  the capture count even though it never reached the decoder. The original
  850 ms limit is checked and left intact.
* Histograms use inclusive upper bounds in `bounds_ms` with one extra
  overflow bin. Quantiles use nearest rank. `aggregate.json` pools individual
  observations across completed rows. Timing callbacks incur overhead and
  this replay does not restore the machine load from an earlier series.
