# Cost of dedicated E4B policy prefixes

This is a local text microbenchmark for the development tree on Windows.
It has no input owner, live observation, ASR or action execution. It does
reserve the ordinary Imperio mutex to keep the application out of the run.
Use an idle machine with Imperio and other inference workers closed.

From the repository root in PowerShell, check the pinned fixtures and
source symbols using only the standard library.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\revision\slot_cost.py --check
```

Measure with the local Vulkan E4B server and the local MiniLM and E5 CPU
encoders. Capture JSON lines, including any output from incomplete runs.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\revision\slot_cost.py --measure | Tee-Object -FilePath .local\slot-cost.txt
if ($LASTEXITCODE -ne 0) { throw 'Incomplete slot comparison' }
```

The default runs ABD followed by DBA. For a shorter exploratory run add
`--order ABD` or `--order DBA`. The two orders use the same eight chains
in the same order within each arm. Compare them separately before combining
anything. A large repeat drift or a reversal in the sign of a latency
change warrants another run under stable load and power. The mirror order
balances a linear trend. It cannot remove thermal throttling or control OS
file caching. No clock or power settings are changed.

## What varies

| Arm | Contexts of 4096 tokens each | visit_goal | scroll_here |
|---|---:|---|---|
| A | 3 | slot 1, shared with catalog | slot 2, shared with scope |
| B | 4 | slot 3, AFTER_VISIT | slot 2, shared with scope |
| D | 5 | slot 3, AFTER_VISIT | slot 4, SCROLL_SOURCE |

Each arm starts its own authenticated local server with the production
Vulkan flags, full sliding-window cache, disabled host prompt cache and
unchanged serialization lock. The launcher changes only context count
and total capacity. Workers are closed and reaped between arms. The
benchmark checks for another llama-server.exe or flm.exe before launch,
after startup, between chains and after shutdown. It never terminates
another worker. Those checks cannot exclude a short unrelated load
entirely between samples.

The benchmark redirects only the two exact public prefix families at
the transport boundary. All other prompts, speech, grammar, sampler and
generation limits are unchanged. Public instructions alone are primed at
startup. One unrelated synthetic catalog and planning warm-up ends in a
full reset before the first case. Each chain, including the last, pays
for the ordinary forget operation plus restoring every additional context
touched by that chain. The extra restores run under the same lease after
the reader drains. An incomplete restore invalidates the run. There is no
disk prompt store or reuse of earlier trial transcripts.

## Fixed work

The fixtures are LF-normalized and pinned by SHA-256 in the script. The
zero-based keys are from [pages.py](../postconditions/pages.py). Both
paths prepare the observed titles and request a complete browser plan.

* **Visit** uses rows 16–19, the first four explicit visits followed by
  motion. Each replays a fixed two-operation proposal through the real
  tab resolver, including its conditional title checks, then asks
  `visit_goal`. The separate proposal keeps the workload measurable
  even on a different model plan or a refused target. The original plan,
  refusal, chosen index, expected target and expected motion class stay
  visible in the output.
* **Source** uses rows 0, 32, 1 and 33. Two motions require another page
  and two belong here. Each probes `scroll_here` on a hypothetical single
  movement. A HERE decision runs the existing `rival_source` check with
  both CPU encoders and any consequent model checks. A veto ends this
  path. Compare `here` and `combined_here` with `expected_here`.

The chains alternate. The script never applies either proposal. In
particular, timings after a refusal describe a controlled question
schedule. They give no evidence of a successful visit, authorized
movement or completion of the full request.

## Reading the results

All durations are in milliseconds. Use B−A for the incremental visit
change and D−B for the incremental source change. D−A covers both.
Each comparison reports per-path median paired differences, the total
cycle difference and the keys with changed logical requests or answers.
Hashes include the original logical slot and exclude the experimental
physical remapping. Check `changed` in both passes and in the repeat
comparisons. A changed answer, plan, target or downstream call invalidates
a claim of equivalent work even if both arms appeared equally fast.

* `query` times the individual policy question. `fresh`, `cached` and
  `prompt_ms` are its server counters. Per-call records show TTFT, total
  model time, actual slot, token counts and hashes.
* `active` starts before planning and ends after the last applicable
  check. `cycle` adds serial catalog preparation and the complete reset.
  `next_ttft` sums that reset, the next catalog preparation and the
  next plan's first-token latency. It excludes process polling and has
  seven transitions per arm. There is no invented final transition.
* Compare `total_cycles`, `total_reset`, `cycles_plus_prime`, the maximum
  cycle and peak child working set. Model load and sacrificial warm-up
  are separate. Child RSS omits the CPU encoders and is an incomplete
  measure of GPU memory. Four cases per path cannot establish a tail
  latency or reliability bound.

The screening target is at least 200 ms lower paired median cycle time
on the affected path in both orders, matching decisions and no material
regression in the other path or following request. Inspect startup,
memory and individual outliers before considering further tests.
A pass only justifies a subsequent integrated experiment. This probe
cannot measure live cancellation, the 850 ms packet-age limit, true
speech revision lifetimes, or time to a visible change.
