# First public prefill on the signed Vulkan worker

Freeze this protocol before the first live run. The question is whether
priming three policy contexts first saves time through the first checked
requests while preserving every recorded reply. The subject is the
development engine at `d4e3dcd1a7ec3aa44ed49147e1165ef0a8573ad5`.
The code pins LF-normalized source and benchmark SHA-256 values.
No installed files, GUI, microphone, speech models, user input, action
executor, desktop observer or private data enter this study.

## Run from the repository root

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\demand_prime\run.py --check --diff
& .\.local\py\python.exe -I -B -X utf8 bench\demand_prime\run.py --live
```

The first command uses in-memory doubles and the public development
records only. It checks all 50 historical logical request hashes, both
reset paths, cancellation, deliberate parity failure, policy overflow,
failure on truncated erasure, an empty probe, and no cold exception
after a prior request, cancellation or uncertain state. It opens no
socket or worker. The second command runs one complete **ABBA**, with
fresh processes and no preliminary model call. Use an exclusive window
with Imperio closed.

The printed directory is `.local/engine-lab/demand-prime-<random>`.
Expect `0-A/profile.json`, `1-B/profile.json`, `2-B/profile.json`,
`3-A/profile.json` and `summary.json`. Profiles retain hashes, numeric
resource samples, timings, physical slots, reservation vectors and
synthetic recipe labels. No token, prompt or answer text is logged.
Exit 2 indicates a mismatch with the other arm, its own repetition or
the historical signed reference. Inspect both `parity` and
`legacy_match`. A structural or safety failure aborts immediately.
Do not treat an interrupted profile as a pass or splice repetitions.

## One intervention

A runs the unchanged engine. B changes only the local set iterated in
`Engine._restore` on a fresh, live, pristine Vulkan worker with the exact
standard PRIME object, all expected checks, no epoch advance and no
previous baseline, public state, screen activity, dynamic mark or
uncertainty. The in-memory patch digest is
`3099a4daf7c5daea57e4dc8780cb3acb345f592ecf8b6c0f0495edd52cb9e2da`.
The public startup writes go to 0, 2 and 5 for planning, attribution and
withdrawal. The other 11 contexts receive their original full prompts
on first demand. No timer, extra thread, retry, deferred batch or change
to the placement algorithm. Keep 15 slots, 14,336 shared KV tokens,
4,096 per slot, microbatch 128 and all 13 upfront public token counts,
including the unprimed entries. Two 4,096 windows remain reserved and
checks retain their original 6,144 budget and scratch fallback.

Use the [transport](../engine/transport.py) owner, authenticated socket
witness, signed b13219 binary and E4B shard pins. Each child has its own
temporary environment and kill-on-close single-process job. The original
[monitor](../engine/memory.py) requires a 6,400–7,808 MiB adaptive commit
cap, 2,048 MiB spare system commit and 3,072 MiB available RAM. Require
observed GPU activity, no unexpected endpoint in the samples, reader
drain and process exit before starting another arm. Sampling cannot
exclude transient endpoints between observations.

## Order and equivalence

The schedule SHA-256 is
`72fd8479e85e9a8152b6e397cbdf44ce1d3b8e31c798e97b7488fd9fff46bdcd`.

1. Replay [slot_pool](../engine/slot_pool.py)'s four alternating action
   and reading pairs. Match the first 50 logical request and answer hashes
   in `.local/engine-lab/signed-804824359.jsonl`, SHA-256
   `04dc2237da1cc6a1dfb707f4a92e0d455737edf760acd0f89dfcbaf13d7b6112`.
   Keep both question checks where present in that record. Every body is
   preselected and a model answer never chooses the next call.
2. Replay the published [b2717 chain](../residency/protocol.md) including
   one catalog preparation and 13 calls. Its purpose result previously
   changed across cache layouts. Then run one independent visit-goal
   request so slot 3 is exercised even after a scratch spill.
3. Cancel the first scroll-source request to slot 4 synchronously after
   the client sends the body, before any response is consumed. This
   tests a possible prefilling worker. It cannot prove GPU work began.
   Require interruption, no returned answer, a drained reader, and an
   actual public restore on slot 4. Issue a different request to that
   slot. Cancel another at its first content before handoff, erase again
   and check a fourth independent request. Finish with empty retirement
   and a health check.

Per arm this yields 66 completed requests, two interrupted requests and
one catalog preparation. Require identical dynamic HTTP body hashes
including physical slot, original logical slot, independently reconstructed
reservation high-water and spill, terminal slot, raw concatenated model
content and returned answer hashes for all completed calls. The preparation
also checks terminal slot and content. For interruptions compare sent
requests and cancellation outcome only. Derive erasure order from the
actual sent physical slots, check public reset bodies, response slot,
termination, truncation and the clean ledger. Empty retirement must still
probe 0 and 2. Compare both mirrored pairs and repeats of each arm.

## Interpret before adoption

Report both B minus A contrasts. Separate launch through static sizing,
public prime, readiness, first token, active time through the first
checked action chain, reset and the first subsequent reading chain.
Times from startup add readiness to the relevant measured intervals
and omit diagnostic capacity and health probes. Inspect per-call TTFT,
prompt and cache counts, all cycle differences, cancellation and reset
tails, peak commit and minimum reserves. Flag any first action or reading
cycle slowed by more than 250 ms in both directions. Require unchanged
signatures, lower time through the first checked chain in both directions
and no increase in total prime plus all measured cycles in either pair
before recommending an integrated follow-up. Report any shifted cost
even when the total improves.

This study isolates a text worker. The real cold launch overlaps speech
startup and may save less. Waking a released language service, screen
grounding, packet age, first visible effect and cancellation by real input
require separate tests. Four sequential workers cannot characterize the
system's latency distribution or prove equivalence on unseen inputs.
