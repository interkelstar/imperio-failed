# Does preparing the first tab catalog delay the next request?

This development experiment holds slot assignment, the signed worker, the
actual planner, the later full menu and stock erasure fixed. It changes only
the schedule of scratch prefill during an active synthetic gesture. The
earlier [catalog trial](../../docs/desktop-engine.md#speculative-catalog-prefill)
showed that a fast socket cancellation could still leave device work ahead
of a new plan. A smaller global batch changes every request. Here the
foreground requests and their batching stay unchanged.

## Frozen design

The harness extracts the exact pinned Session._prepare method and the pure
desk_match.prefix, desk_ground catalog and choice functions without loading
the desktop. The initial visible surface is a synthetic immutable object.
Only one gesture is active. The evidence boundary ends the fixture. No
encoder, capture, input, window or actual screen is used. Authentication,
per-connection PID and socket checks, online memory and network monitoring,
process ownership, job limits and exact worker/model hashes are inherited
from [retire_slots](../retire_slots/protocol.md). Its baseline A retirement
policy applies to all arms. The candidate retirement patch is never built.

* **A** performs the normal Engine.prepare once. The existing call truncates
  to 600 characters and yields to Engine.ask via the normal demand counter.
* **B** skips only that prefill. The evidence boundary remains reachable.
* **C** sends cumulative literal prefixes, first the instruction line, then
  up to two more rows per request, ending at the identical 600-character
  cap. Each call independently acquires and releases the ordinary lease.
  The background thread can wait for its own previous reader to drain,
  outside the lease. First speech invalidates only this prefill callback.
  No timer, sorting, shortlist, speech hint or parallel model call is added.
  These are character cuts of two known catalogs, not a bound in tokens
  for arbitrary titles.

The published [interleave](../engine/interleave.py) labels and the first
and third positive requests supply two fixtures. Both receive the same
explicit open-tab instruction before the original phrase. The long catalog
retains all ten labels, the short one reorders five. Their lengths are 662
and 431 characters. Expected zero-based indices are 3 and 1. C's cumulative
boundaries are 177, 288, 381, 470, 558, 600 and 177, 282, 377, 431.
No target is supplied to live inference.

Each child handles 24 trials. For each of 80, 240 and 480 ms, then the
fully prepared control, run both scenes, interleaving A/B/C by successive
permutations ABC, BCA, CAB, CBA, ACB, BAC, ABC, BCA. The reverse pass
reverses all 24 trials on a new worker. Settle the one-time CPU attribution
prefill before measurement. Each trial restores all used contexts before
the next. The same worker remains resident. A final interruption control
performs a real cancellation immediately after the first warm POST in each
of A and C, requires that the call return false and checks reader drain,
scratch replacement and successful reset before reuse.

## Timing and interpretation

Start the delay at entry to the preparation callback, including on B. The
scheduled delay does not wait for HTTP send. Record actual elapsed time and
the lead from the first warm send. At the demand signal publish the words
and call desk_intent.plan in browser context immediately. Always cost a
fresh full SelectTab catalog choice next, even if the plan says something
else. This measures a possible service path. Count a matching menu index
separately from an exact one-tab proposal. Neither establishes that the
product acted or achieved an objective.

`first_ms`, `decision_ms` and `full_ms` run from demand to the first token
received by the planner, completed plan and completed menu choice.
`choice_ms` isolates the second phase. `cycle_ms` includes the preparation
interval. Warm return and reader drain are signed offsets from demand,
negative when already finished. In the ready control demand waits for
preparation to finish. Report this ideal head start separately from the six
fixed-delay pairs. Across those pairs report median B minus A and C minus
A. Negative means faster. Keep per-scene differences and actual arrival
times. A reset is timed separately.

Require complete paired request and answer hash identity, correct choices,
no stale submissions in C, successful interruption and reset, and agreement
in both orders before considering a product change. Require a reproducible
reduction in demand-to-plan without losing the saving through menu choice.
Inspect the ready controls separately for the cost on slower speech. If B
matches or beats C on both milestones, there is no evidence for the added
scheduling complexity. If the trade-off depends on the arrival time or
backend, defer a general rollout. No ASR, UIA, evidence retrieval or policy
checks intervene here. Test actual end-to-end effects, packet ages and
unintended actions separately before adoption.

## Reproduction

Use the native private interpreter. The inert check runs memory-only stream
doubles including a held prefill interrupted by real foreground demand,
complete prefixes, explicit cancellation and a deliberate hash mismatch.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\prewarm_only\probe.py --check
```

Only with exclusive access to an idle machine, run one command at a time.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\prewarm_only\probe.py --live --backend vulkan
& .\.local\py\python.exe -I -B -X utf8 bench\prewarm_only\probe.py --live --backend vulkan --reverse
& .\.local\py\python.exe -I -B -X utf8 bench\prewarm_only\probe.py --live --backend cpu
& .\.local\py\python.exe -I -B -X utf8 bench\prewarm_only\probe.py --live --backend cpu --reverse
```

The printed ignored directory holds `profile.json` and, on completion,
`summary.json`. Check the full status, plan and choice counts even on a
zero exit. Exit 2 flags within-triplet hash divergence or a warm C POST
beginning after demand. A guard failure or incomplete run is inconclusive.
