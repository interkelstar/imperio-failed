# Repeating an activation after cancelling a signed E4B request

This is a development benchmark with synthetic text only. It never imports
the desktop, recorder, UI Automation or input stack. A uses the pinned
Engine unchanged. B compiles five methods of that same source in an
in-memory subclass. Review the proposed change with `--check --diff`.
No application, package or installed files are modified.

## Why test this

Resident.erase fences the next caller of Resident.need until all queued
erases finish, even if a new gesture is already capturing. Engine.forget
currently posts two public completions to slots 0 and 2 even when neither
slot received any data. This includes a rapid second cancellation. For the
first CPU activation, slot 2 may still be cold by design. Avoiding that
prefill could make the next plan appear sooner but move the same cost to
the next attribution check. Report both milestones. Skipping two posts
cannot help an activation which used both slots.

## Candidate invariant

* Eligibility needs a completed public PRIME on this same running child
  under policy caching. A freshly launched child starts without evidence.
  Initial prime, CPU startup policy and public-prefix changes retain the
  original ordering. No checks are cached across workers.
* Track physical 0 and 2 **after** the shared-capacity routing decision
  and **before** starting the native reader, under the existing lease.
  Leave scratch 1 and the per-policy set untouched. Cancellation, even
  before a token, keeps every touched slot dirty. No authorization follows
  from a clean slot.
* Keep the original socket interruption, reader join, serialization, KV
  high-water limits, startup fallback and public-only erase requests.
  A reader failure outside cancellation, inference failure or lost child
  identity forces restoration of all slots. A failed reset still retires
  the worker. Only a fully successful prime clears the bookkeeping.
  The proposal does not merge or postpone queued erases.
* This verifies the actual replacement POSTs and their successful responses.
  It does not inspect device memory or claim physical zeroization.

## Reproduction

Use the private development interpreter on native Windows. The check runs
without a model, process launch, audio, socket or UI. It pins the sources,
tests the ledger, both routing modes, spill, failed reader and truncated
erase, and drives the comparison code with in-memory responses.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\retire_slots\run.py --check --diff
```

Only run live with exclusive access to an idle machine. Run one command at
a time. Use `--order AB` for a first pair or ABBA to check order drift.
Keep the same pinned tree for A and B. Worker startup, prefix loading and
the first CPU cold activation are recorded separately.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\retire_slots\run.py --live --backend vulkan --order ABBA
& .\.local\py\python.exe -I -B -X utf8 bench\retire_slots\run.py --live --backend cpu --order ABBA
```

Both use the exact signed local executable and four pinned model shards,
the ordinary owner mutex and one child at a time. The existing transport
observer validates the actual accepted loopback connection against the
owned PID before sending credentials, enforces offline isolation, disposable
directories and a one-process job with the same memory cap and stop limits
(2,048 MiB free commit, 3,072 MiB available RAM). No retry, asset download,
remote service, persistent cache, prompt or raw answer log is used.

## Fixed schedule and decision

Each child handles the following sequence twice, first with immediate
reactivation and then with a 500 ms pause. The pause starts at cancellation,
overlaps the real erase and keeps the same model resident. One short
browser plan and attribution follow every erase. The next plan never
starts before the preceding reset and reader drain finish.

| Preceding turn | Cancellation | A restores | B restores |
|---|---|---|---|
| Empty | Before any request | 0, 2 | none |
| Synthetic menu | After scratch preparation | 1, 0, 2 | 1 |
| Plan | Immediately after HTTP send | 0, 2 | 0 |
| Plan | First streamed content | 0, 2 | 0 |
| Attribution | First streamed content | 0, 2 | 2 |
| Withdrawal | First streamed content | 0, 2, 5 | 5 |
| Plan, attribution, withdrawal | Ordinary completion | 0, 2, 5 | 0, 2, 5 |

The send and first-content hooks call Engine.cancel synchronously in the
reader. Any cancelled result returned or missing physical reset fails the
run. The harness independently derives the expected erase list from the
actual POST slots. Request and completed answer hashes must match across
each pair. A mismatch makes the process exit with status 2. Compare the
reversed pair separately, including the complete-turn control.

Read `summary.json` in the printed ignored directory. Negative B minus A
means faster. The main medians group only the four in-flight cases, with
both gaps separate. `reset_ms` is blocking forget time. `fence_ms` is the
part of cleanup remaining at scheduled reactivation, including cancellation
return. `first_ms` ends at receipt of the next plan's first token by its
caller. `answer_ms` ends after the next attribution. Both start at scheduled
reactivation. Each profile also retains child startup, public prime, drain,
per-request timings, memory, process and endpoint checks.

Do not adopt on fewer HTTP requests alone. Require identical outcomes,
successful cleanup, a reproducible immediate-reactivation gain through
attribution and no material regression after the warm pause or on the
complete-turn control. This is a model-service bound. It does not measure
Resident queue scheduling, ASR packet age, a rendered effect or acceptance.
