# How much latency remains with perfect input prediction?

This is a deliberately noncausal cost screen for the existing serial signed
E4B service. It never uses an executing session, UI, microphone, personal
document, real speech or unopened evaluation. No product files are changed.
An oracle knows the exact next transcript and resulting input strings
before the measured interval. It never sees a generated answer in advance.
An oracle hit is not a proposed permission to send input.

## What stays identical

The existing runtime constructs the three measured requests in physical
slots 0 (browser planner), 2 (speaker attribution), 5 (withdrawal after
routing). Use the actual grammar, JSON prefix, history-free browser context
and biases. Record the first unambiguous tool callback, decode the complete
plan, then execute **both** vetoes serially including after Wait or another
veto. Record answer hashes including exact request bodies. These are service
costs. A real scroll may require further source checks. Operand selection,
confirmation, UI observation, audio and rendering are not performed.

* **ordinary** starts after the original public reset.
* **ideal** starts from the same public reset, then prepays the exact
  formatted prompt of each job with three separate `n_predict=0` streams.
  Include the full chat wrapper and response prefix. Constrain any warmup
  sample to a fixed period with an identical stop word. No draft answer,
  cross-request batch, interrupted cache or action history enters this
  prefill. The benchmark charges the normal high-water token budget
  before sending to each explicit physical slot. Reject a spill. Require
  the terminal slot identity and an empty assistant output. Wait for all
  prefill work to finish. Only then start the measured serial requests.

Setup, observed cache sizes, elapsed times and erasure costs are separate.
Require identical totals of fresh plus cached tokens for each A/B input,
positive reuse and at most one fresh prompt token per ideal request. A
changed decision or partial cache hit exits 2 after saving the comparison.
Reject that candidate even if faster. This is a measurement of one favorable
cache state. It is not a mathematical lower bound on other implementations
or an empirical guarantee that a future invocation cannot be faster.

Each pair alternates its starting mode by fixture index. `--reverse` reverses
both the fixture sequence and the order inside each pair. A stock public
reset runs between every arm, including for slot 5. The process owner,
endpoint proof before authorization, signed binary and shard digests, job
limits, CPU/Vulkan flags, isolated temporary paths and memory guard are
the same as [retire_slots](../retire_slots/protocol.md). Its baseline
retirement is used throughout. There is only one worker. Abort on any
guard failure. Compare complete runs on the same backend separately.

## First failed attempt and stream contract

The first Vulkan attempt at `484215d` completed the ordinary calls in
0, 2 and 5, then stopped at the first prefill on 0. No pair completed.
The local `revision-floor-fhbakc4a/profile.json` has SHA-256
`adaca4f1ed1ecfb8a71401699e737a4fefc24438c740b649e5f2244f57f0e083`.
The reader saw data and drained. No memory or endpoint violation was
reported. The old assertion combined queue shape and socket release.
No frame bodies were retained, so the exact first queue item is unknown.

The pinned b13219 [sampler](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/tools/server/server-context.cpp#L4433-L4466)
can send the first sample [before checking the prediction limit](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/tools/server/server-context.cpp#L1970-L2028).
An unconstrained `n_predict=0` stream can therefore enqueue text before
metrics. The diagnostic now sets `root ::= "."` and `stop=["."]` only for
warmup. The [partial frame](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/tools/server/server-context.cpp#L2157-L2178)
can carry the stripped marker's token ID with empty content. Count it
without recording the ID. If sampled, require a single token and the
exact word-stop proof on the [terminal frame](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/tools/server/server-task.cpp#L320-L342).
Require the final slot, no text on any frame, an empty final token list,
consistent token counts and only one terminal metrics item in the queue.
Keep only numeric or Boolean evidence in `receipt`. All three measured
requests and the decision, reset and reuse criteria are unchanged.

## Inputs and opportunities

No inferred words, generated corrections or handcrafted completions. All
indices below refer to the published records.

* All 18 [dispatch](../engine/dispatch_batch.py) revisions. Include index
  **16** zero-based, where concurrent sampling previously changed the
  speaker veto. The ordinary serial answer in this run is the reference.
* The nine second-revision windows from [Compass](../compass/results.md),
  reading only its published, pinned synthetic journal. Feed the original
  ASR text including punctuation. Also run the preceding and three later
  readings of split 21 including the refusal at flush. Only its actual
  second vote, sequence 13, counts for timing. No label, timing or expected
  output enters the prompt.
* Use [admission](../admission/report.py)'s unmodified Cirrus scoring and
  clocks including its retrospective eligibility assumptions. Count each
  distinct eligible second revision once regardless of the number of
  possible earlier witnesses. Default measures the widest per episode
  (seven readings). `--full` measures all 89. Four of eleven episodes have
  no eligible second reading. The prior witness is free even in this
  optimistic comparison. A second reading cannot authorize an operation
  alone.

One recorded opportunity is counted per episode at most. A response must
finish strictly before the next interrupting event. Allow a 150 ms UI
reserve unless marked otherwise. Do not equate that assumption with a
real UIA observation. Use the actual cost on that very revision for
`timed`, `aligned`, `exact_timed`, `after_votes` and `free_ui`.

| Counter | Meaning |
|---|---|
| timed | Full chain fits from publication with the reserve |
| possible | Upper count on this ledger if every unmeasured second costs zero. Equals timed in full mode |
| aligned | Timed, both vetoes pass and first operation matches the intended type. No target proof |
| exact_timed | Timed on a Cirrus pair with exact opening words |
| after_votes | Clock starts only after the two Compass votes, with the same reserve |
| free_ui | No UI charge from publication |
| fastest | Sensitivity only, assign every eligible revision the fastest observed chain on any text |
| all_updates_fastest | Broader Compass sensitivity without the failed CPU-vote filter. Any growing same-epoch word extension of a five-character witness, even before the request is meaningful |

Controls measure exposure to a possible wrong action. They do not measure
success. The fastest observed cost is optimistic and sample-dependent.
Do not treat these projections as an upper bound outside the recorded
schedule. In particular a timing failure can conceal an unsafe proposal.

### Frozen timing sensitivity before any model run

The widest Cirrus second is b2114, 792.41 ms. With free history and the
UI reserve, less than 642.41 ms remains. The next is b2109 at 739.24 ms.
On the nine actual Compass windows the widest whole positive is 163.52 ms
from publication, 151.88 ms maximum after votes across whole positives.
The widest split positive is 315.59 and 304.64 ms respectively. The
withdrawn split 21 has 166.54 and 154.90 ms. This leaves less than 4.90 ms
from the vote after UI reservation. These are properties of the prior
clocks alone, independent of the new service cost.

| Hypothetical serial ms | Cirrus /11 | Published whole /24 | Published split /24 | Broader whole /24 | Broader split /24 |
|---|---:|---:|---:|---:|---:|
| 0 | 6 | 2 | 2 | 24 | 24 |
| 150 | 6 | 0 | 1 | 24 | 24 |
| 250 | 4 | 0 | 0 | 13 | 22 |
| 400 | 2 | 0 | 0 | 7 | 17 |
| 600 | 1 | 0 | 0 | 1 | 5 |
| 650 | 0 | 0 | 0 | 1 | 5 |

## Commands

Run on the original development tree with native PowerShell. The inert
check validates pins and the paired measurement path with in-memory
streams. A simulated attribution flip must be detected in slot 2. Reject
stray text, an unassigned terminal slot, a wrong stop marker, excess tokens,
inconsistent timings and a missing terminal frame.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\revision_floor\probe.py --check --full
```

Only with exclusive access to an idle machine, run one at a time. The
38-case screen is a subset of the 120-case full run. Use the full run
directly for complete episode counts. Add `--reverse` for order sensitivity
or `--backend cpu` for a separate, slower comparison.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\revision_floor\probe.py --live
& .\.local\py\python.exe -I -B -X utf8 bench\revision_floor\probe.py --live --full
```

Read `profile.json` in the printed ignored directory and verify
`complete` before using `summary.json`. If ideal service cannot meet useful
deadlines on these clocks, do not implement a scheduler on the evidence
of prefill savings alone. If answers drift, do not reuse the candidate.
Even perfect agreement and ample time would still require an independent
causal trial with live recognition, adverse cases and actual UI checks.
