# Folio · paired 0.2.33 and 0.2.34 replay

Freeze this protocol and [adapter](replay34.py) before receiving the
0.2.34 receipt and running the candidate. This is a timing and decision
diagnostic on disclosed data. It cannot measure generalization, microphone
quality, real screen visibility, execution, display or end-to-end user latency.

## Subjects and safeguards

* Keep the [original scenes, order, timing and scoring](protocol.md) and
  the [recorded .33 subject](pair33.md). Require both prior manifests and
  the .33 comparison to verify. Use exactly the same 971 synthetic packets
  on the 40 ms schedule, including the same four uncut clips and eight
  controlled joins at 0–300 ms. Recheck decoded bytes and all scene fields.
  No synthesis, alternate take, substitution or retries of presented clips.
* Use only the private interpreter in the verified per-user 0.2.34 tree.
  Supply the new external delivery receipt, its independently recorded
  SHA-256 and full source commit after installation. The commit identifies
  the build reported by the installer operator. The file inventory binds the
  bytes actually tested. Require the exact version, installed interpreter
  and module roots, full pre-run inventory and critical post-run hashes.
* Keep exclusive ownership, the signed Vulkan worker, offline restrictions,
  endpoint sampling, the single speech child and all service ownership and
  closure checks. Require available memory above 9200 MiB and system commit
  headroom above 8500 MiB before startup. Retain the 480 MiB emergency
  threshold on both resources, the 850 ms packet guard and KV retirement
  after each clip. Preserve incomplete records on any failure. A fault,
  timeout, missing audio, unexpected endpoint or incomplete cleanup
  invalidates the run.
* Retain the original in-memory scene and deny every dispatch with a
  recorded refusal. No real UIA, input, window, microphone, confirmation,
  action, rendering or success signal. The subject gets no reference text
  or desired paragraph. Observe the installed recognition, inference and
  decision paths without calling any validity predicate from a model probe.

## Measurements fixed before replay

1. Recompute the exact paragraph and exact-ASR hit on the eight questions,
   strict abstentions on the four controls and every failed or unintended
   candidate. List gains, losses and changed final plans, assigned targets,
   refusals, recognizer revisions and decoder outputs. An intercepted
   candidate is always denied. Keep misses and differences in all reports.
2. Reuse the same [publication observer](pair33.py) on both sides. Count
   offers, accepted stores and closed attempts, check store identity and
   record exact speech freshness, revision-only conflicts, multi-cause
   closures, crossing snapshots and interrupted plans separately. Early
   requires a store before both release and unpadded PCM end. Report
   current active reading proposals separately from waits, partial drafts
   and candidates. Flag any stale or post-release unsealed store, unintended
   candidate, new control attempt or lost correct paragraph as a regression.
3. Primary time is candidate arrival after unpadded PCM end on shared exact
   paragraph hits. Also report from start, release and final proposal readiness.
   Include first recognition and publication times, seal, flush, terminal
   outcome, startup, erasure and resource extrema. Show paired .34 minus .33
   medians with sample counts. Preserve each version's full distributions
   and missing endpoints. No imputed latencies for absent candidates.
4. Compare stages by name and start-order ordinal within each clip, including
   repeated checks on alternative readings. Preserve results, exception
   classes, wall times and unmatched calls. Compare summed durations of
   the same stage per clip in a separate subset only where its count and
   ordered observable results coincide. Report only independent wall-clock
   endpoints for total latency. In particular selection may be nested inside
   grounding.
5. Only .34 has a separate model-call sensor. Record caller name, request
   and reply digests, logical and routed slots, budget, start and end,
   release overlap, cancellation or error class and the narrowest enclosing
   stage by timestamp. Keep numeric worker metrics only for a normal return
   without an intervening route. Missing metrics are unknown. The sensor
   never reads credentials or socket contents, changes a request, waits
   for a lease or retries. A reservation is distinct from a completed reply.
   Raw request or token parity with .33 cannot be inferred. Identical stage
   outcomes are weaker than verifier-by-verifier parity. The new observer
   has overhead and sequential runs cannot isolate a causal speedup.

## Commands

The inert check reads the old non-audio journals and uses a fake engine.
It never unpacks PCM, inspects the installed tree or imports runtime models.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\folio\replay34.py --check
```

Only after explicit handover, set `$receipt`, `$pin` and `$source` to the
verified 0.2.34 delivery values. Run once. Set `$folder` to the printed
new `.local/folio-<timestamp>` directory for the second command. The audit
reconstructs the paired results from saved records with no service startup.

```powershell
& "$env:LOCALAPPDATA\Programs\Imperio\.local\py\python.exe" -I -B -X utf8 bench\folio\replay34.py --run --target $receipt $pin $source
& .\.local\py\python.exe -I -B -X utf8 bench\folio\replay34.py --audit $folder --target $receipt $pin $source
```

Retain the new manifest, audio bank, rows, resources, summary and
`paired34.json` locally. Record the manifest and comparison hashes with
the results. No other study is used to extend this set.
