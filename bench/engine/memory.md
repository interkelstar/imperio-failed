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
| table | 20,480 | 12,288 | runtime default | UTF-8 bytes |
| u128 / u64 | 20,480 | 12,288 | 128 / 64 | UTF-8 bytes |
| bytes | 17,408 | 9,216 | 128 | UTF-8 bytes |
| compact | 14,336 | 6,144 | 128 | tokenized public prefixes |
| small | 12,288 | 4,096 | 128 | tokenized public prefixes |
| q8 | 20,480 | 12,288 | 128 | UTF-8 bytes |
| compact-q8 | 14,336 | 6,144 | 128 | tokenized public prefixes |

Only the last two arms request Q8_0 K and V caches and Flash Attention
on. They are separate exploratory comparisons. An unsupported
combination must fail without replacing the worker or backend.
The separate table arm requests only
`--override-tensor ^per_layer_token_embd[.]weight$=CPU` on top of
control. The second GGUF shard contains just this 2,205 MiB tensor.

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

## Measurements on the 0.2.25 development payload

The private signed b13219 worker was measured alone. The planned runs
were interrupted by the memory guard. The complete observations and
partial runs below account for all attempts. A separate live control
was skipped when system headroom was 9,064 MiB. Its resulting Job cap
of 7,016 MiB was below the installed trace's observed 7,238 MiB.
For timing and equality use the pinned earlier signed control from
the same 50 calls. The concurrent installed trace is a separate
memory reference. Neither is a randomized simultaneous control.

Every completed worker returned the same 50 answers as the original.
This tests output stability on the fixed workload. It does not score
task success against new targets. Median active, reset and total
times use the original eight tasks. Medians need not add up.

| Arm | Answers | Load + prime ms | Median TTFT ms | Active / reset / total ms | Scratch calls | Cached tokens |
|---|---:|---:|---:|---:|---:|---:|
| Earlier signed control | 50/50 | 4,508 + 5,309 | 202 | 1,884 / 515 / 2,462 | 0 | 6,230 |
| compact | 50/50 | 2,982 + 5,760 | 207 | 1,914 / 515 / 2,387 | 2 | 6,049 |
| small | 50/50 | 3,062 + 5,483 | 200 | 2,109 / 448 / 2,553 | 10 | 5,227 |
| bytes | 50/50 | 2,696 + 5,610 | 206.5 | 1,964 / 507 / 2,384 | 3 | 5,925 |
| compact-q8 | 50/50 | 9,909 + 6,557 | 230.5 | 2,045 / 543 / 2,585 | 2 | 6,049 |
| q8 | 50/50 | 3,356 + 5,746 | 213 | 2,021 / 473 / 2,438 | 0 | 6,230 |

| Arm | Peak pagefile / sampled private MiB | Peak RSS MiB | System commit growth MiB | Minimum free RAM / commit MiB | Endpoint polls |
|---|---:|---:|---:|---:|---:|
| compact | 6,740 / 6,734 | 6,653 | 6,839 | 5,670 / 2,618 | 231 |
| small | 6,623 / 6,623 | 6,491 | 6,852 | 5,699 / 2,671 | 229 |
| bytes | 6,909 / 6,909 | 6,776 | 7,012 | 5,414 / 2,435 | 219 |
| compact-q8 | 6,526 / 6,520 | 6,409 | 6,717 | 4,907 / 2,433 | 304 |
| q8 | 6,579 / 6,578 | 6,433 | 6,589 | 4,870 / 2,380 | 224 |

The compact static ledger used 1,718 units instead of 8,301 across
the same 13 public prefixes. The compact arm's sampled private peak
was 504 MiB below the separate installed observation. Reducing total
capacity by a further 2,048 saved 117 MiB of worker peak pagefile
use, lost 822 cached tokens and increased median active time by
195 ms. System commit growth did not improve. Q8 kept all 6,230
cached tokens at the original capacity. Its median TTFT rose 11 ms
and median active time rose 137 ms relative to the archived control.
The additional 53 MiB worker peak saving from compact-q8 came with
slower startup and two scratch calls. No repeated run establishes
whether first-use compilation contributed to that startup cost.

For a low-change experiment the bytes option preserves the original
reservation method and full precision. It only needs a 17,408 total
KV size, a 9,216 check budget and a 128 microbatch limit. Compact
requires validating the new tokenized ledger. Q8 is promising on
memory but needs broad semantic retesting of safety checks because
its approximate state could change close decisions. No arm here
establishes sufficient system margin at concurrent installed startup.

### Interruptions and remaining checks

| Arm | Starting headroom / cap MiB | Peak pagefile MiB | Minimum headroom MiB | Outcome |
|---|---:|---:|---:|---|
| u128 | 9,226 / 7,178 | 7,143 | 2,047 | Watchdog stopped during prime |
| u64 | 9,068 / 7,020 | 6,977 | 2,045 | Watchdog stopped during prime |
| u64 retry | 9,146 / 7,098 | 6,968 | 2,035 | Watchdog stopped during prime |
| table | 9,080 / 7,032 | 7,061 | 2,109 | Worker exited 1 before readiness |

The sampled guard can detect a breach only at the next poll, up to
13 MiB below its threshold here. The resulting loopback disconnects
were expected after watchdog termination. The table trial failed
before the two-window edge probe. Its sampled private peak was
6,890 MiB. This gives no evidence that the large table moved out of
committed memory. No worker diagnostics were enabled, so its early
exit has no proven cause. Every complete run advertised 15 slots
of 4,096. Simultaneous near-limit cache retention remains unverified.
There were no unexpected endpoints sampled in any of the nine runs.
On successful trials the owner terminated its private worker after
the checks, resulting in Windows exit code 1 on normal cleanup.

One separate process-local observation is relevant to host memory.
In clean development Python processes, importing `signed_worker`
and its dependencies raised private memory from 19 to 390 MiB.
With `OPENBLAS_NUM_THREADS=1` before imports the corresponding values
were 18 and 36 MiB. The u64 retry, Q8 pair and table variant used
this setting in the parent harness only. The signed worker receives
the normal filtered environment. No Windows variables or product
settings were changed. Check this separately against the real host
and speech worker before assigning a saving to either one.

```powershell
& $py -I -B -X utf8 -c "import os,runpy; os.environ['OPENBLAS_NUM_THREADS']='1'; runpy.run_path('bench/engine/memory.py',run_name='__main__')" --live compact-q8 q8
```

### Local synthetic records

Each name below is relative to `.local/engine-lab` and contains
`report.json`. These hashes identify the original reports.

| Directory | SHA-256 |
|---|---|
| memory-u128-7s20cm4v | `a681d20d0442cc49d26a0213cd0e91c50f9c18ad8a276e0a2e2df53357358e68` |
| memory-compact-p84l_es9 | `d8b1388285b51a229f30f779f5649a5155505dfd9f96e223aa09dde82166eba5` |
| memory-small-jf5416mo | `cf715a63b8ff3a2839fd60408677e9fbaec97f2625a15ac0446eb355bd8b0eac` |
| memory-bytes-r82rw2c4 | `e5cdf185b0367c1a83d9ca5c9715134eefc127ae781908ee942c2c294ec04cd5` |
| memory-u64-plf4wt1v | `7680beb231ae0d0445733f5d4a8ff7ffb044733b5e27c47bf647fef07081990d` |
| memory-u64-xbhsgopp | `6c0ca178a139fb4b62decfda1d0d52d05aeb276e271673620de8c063c5baac7b` |
| memory-compact-q8-t5c1_hu3 | `8d77cc89810bbb61f87962d3e78945b96649683b0dbc20a0b5cc0d731f75e8cb` |
| memory-q8-am4m8siz | `6ddd3a48d8ec35067c93e48ccc62673b9bb6fddacfe56065bbbd15b02b566dad` |
| memory-table-4a_7dm_4 | `431fe9f4fe1ed84d69a208f9eef9d8e976c14601f011ce61623368dc01f5f542` |

### Subsequent compact edge attempt

The separate run `memory-compact-c7xbqu_4/report.json` (SHA-256
`e5b9ac453094109bc2d9638ed5a43fd7521ae53f13c8896012e5133916e8c932`)
used one OpenBLAS thread in the harness. All 50 responses matched.
The host then started the edge phase at approximately 32,905 ms.
At 36,661 ms the watchdog observed 2,036 MiB free commit and stopped
the worker. It started with 9,025 MiB free commit and a 6,977 MiB
Job cap. Peak pagefile use was 6,763 MiB. The 288 endpoint polls
detected no unexpected sockets. The incomplete edge phase provides
no proof that both long prompts stayed cached.

The separate [runtime-only edge check](memory_edge.py) uses the
revised engine's own compact parameters. It rejects a different
allocation before launching the worker. The original comparison
driver targets the earlier 20,480-token baseline. Keep its threshold
and test inputs unchanged. This narrower probe retains the same
Job, mutex, memory guard, network polling, model and executable
hashes, public prefix accounting checks and two-window edge function.
It imports only the public intent constants with an inert placeholder
for Order. It excludes the 50-call workload, desktop dependencies and
NumPy. Four individual response counters are logged so a partial
failure still reports how far the probe got. Run with exclusive access.

```powershell
& .local/py/python.exe -I -B -X utf8 bench/engine/memory_edge.py --live
```
