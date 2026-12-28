# Signed Vulkan worker memory study

Developer-only experiment for the prepared Windows machine. No desktop,
ASR, microphone, input devices, model CLI discovery, downloads or
installer changes. The worker is launched only with `--live` after the
exclusive model handoff. `--check` exercises the reservation arithmetic
and verifies 50 recorded input and answer digest pairs without starting
a subprocess or importing the desktop actions.

## Motivation

The installed 0.2.25 resident launch in
`.local/startup-trace-1798499378074019800.jsonl` began with 9,555 MiB
system commit headroom. It reached 355 MiB at 16,107 ms. Worker, host
and speech private bytes were 7,238, 1,506 and 784 MiB respectively.
That trace's commit limit subsequently rose from 35,130 to 37,203 MiB.
At readiness 937 MiB remained. Counting headroom alone would obscure
the increase in system commit. Record the limit, used commit and
worker allocations independently.

The development experiment runs only the same signed worker and the
published synthetic [signed comparison](signed_worker.py). No model
output reaches an actuator. The previous signed run
`.local/engine-lab/signed-804824359.jsonl` and the original pool control
are pinned. When an arm changes slot routing, compare request digests
with their **logical** slot from the caller. Every other request field
must remain identical. Compare answer digests for every call and report
the number of matches. Equality on these inputs does not establish
general semantic equivalence, especially for cache quantization.

## Arms

All configurations retain 15 explicit slots, `--swa-full`, unified
KV, a 4,096-token cap per slot, no context shifting and no disk prompt
cache. The model, grammar, logit biases and number of checks stay
unchanged. Only experiment-local objects and arguments change.

| Arm | Total KV | Check budget | Physical microbatch | Static reserve |
|---|---:|---:|---:|---|
| control | 20,480 | 12,288 | runtime default | UTF-8 bytes |
| u128 / u64 | 20,480 | 12,288 | 128 / 64 | UTF-8 bytes |
| bytes | 17,408 | 9,216 | 128 | UTF-8 bytes |
| compact | 14,336 | 6,144 | 128 | tokenized public prefixes |
| small | 12,288 | 4,096 | 128 | tokenized public prefixes |
| q8 | 20,480 | 12,288 | 128 | UTF-8 bytes |
| compact-q8 | 14,336 | 6,144 | 128 | tokenized public prefixes |

Only the last two arms request Q8_0 K and V caches and Flash Attention
on. They are separate exploratory comparisons. An unsupported
combination must fail without replacing the worker or backend.

Always reserve two complete dynamic windows, one each for the planner
and scratch slot. The thirteen policy slots reserve 8,301 units for
public prefixes in the existing byte-based scheme. A drop in total
capacity to 16,384 would leave only 8,192 for those slots. The
compact arms ask the same authenticated private worker to count the
**public instructions only** via `/tokenize`, add 32 tokens per slot
and check restoration against the actual completion counts. Dynamic
requests retain the full original UTF-8 upper bound, added generation
allowance and margin. Never subtract a tokenized prefix from the
charge for a dynamic string. The production routing code retains
high-water marks through cancellation and can send a full request
to scratch on overflow. Reclaim a dynamic suffix only after the
normal successful public reset. Assert the reset and reservation
state after every task.

## Running

From the repository root in PowerShell, with bytecode writes and
non-isolated imports disabled.

```powershell
$py = '.local/py/python.exe'
& $py -I -B -X utf8 bench/engine/memory.py --check
# Exclusive worker window only
& $py -I -B -X utf8 bench/engine/memory.py --live u128 compact small bytes u64 control
& $py -I -B -X utf8 bench/engine/memory.py --live q8 compact-q8
& $py -I -B -X utf8 bench/engine/memory.py --live compact --edge
```

The warm and cold order is explicit. Repeat finalists in reverse
order before interpreting small timing differences. `--edge` appends
two distinct 4,094-token synthetic prompts alongside the public
prefixes. Request one generated token, allow one spare cell, then
repeat both and require at least 4,092 cached tokens each. It checks
the authenticated slot and the absence of truncation, resets both
windows and excludes this extra workload from the primary comparison.
The advertised size alone cannot prove simultaneous retention.

The live command requires the same private owner mutex, server digest,
four model shard digests, loopback authentication, disabled activity
outside local inference and a new scratch directory per arm. The
worker keeps the production kill-on-close Job. Hard-limit it to one
process and no more than 7,808 MiB of commit. Reserve at least
2,048 MiB of system commit and 3,072 MiB of RAM at launch and stop
on a sampled breach. Refuse an available cap below 6,400 MiB.
Do not lower the safety reserve or modify Windows to force a result.
PID-scoped endpoint monitoring includes startup. Stop on an observed
external connection or unexpected listener. Windows process and GPU
sampling are observations with gaps between polls.

Each arm writes a fresh local `report.json` in the printed directory.
The summary distinguishes worker peak pagefile usage, sampled
private bytes, peak working set and system-wide commit growth.
All memory units are MiB. All times are milliseconds. The median
active, reset and total durations cover eight tasks. Per-call median
TTFT covers 50 calls. Status 2 means at least one changed answer.
Any invalid input, truncation, monitor failure or worker failure
stops the run. A worker-only gain needs validation under the complete
installed application's concurrent startup load.
