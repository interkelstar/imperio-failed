# Causal verification of successive browser plans

A diagnostic for the existing native Windows b13368 E4B/Vulkan stack. No changes
to the installed product, runtime, dispatch or safety policy. This is a speech
model experiment using only synthetic text and retrospective ASR timestamps.
It never opens the desktop, captures input, asks for a real tab list or performs
an operation. It is not evidence that an action took place.

## Reproduce

Use the repository root, an idle AMD GPU, the prepared development interpreter
and the exact local engine files. Keep the desktop app and other inference jobs
closed. No download or installation is part of the benchmark.

~~~powershell
.local\py\python.exe -I -B -X utf8 bench\batched\compare.py --check
.local\py\python.exe -I -B -X utf8 bench\batched\compare.py --live --smoke
.local\py\python.exe -I -B -X utf8 bench\batched\compare.py --live --details > .local\batched-study.jsonl
.local\py\python.exe -I -B -X utf8 bench\batched\compare.py --live --details --modes fused draft serial --singleton > .local\batched-single.jsonl
.local\py\python.exe -I -B -X utf8 bench\batched\audit.py
~~~

* --check only reads pinned PE files as data. It verifies the layout, exports,
  causal row selection, prefix truncation, different per-sequence outcomes,
  discarded work, source isolation, stream parsing and replay on a virtual clock.
  No model contents, llama DLL, counter query or accelerator.
* --smoke runs two fully scored requests, including a replacement, through all
  four methods. It skips ASR timelines. Run this before the longer experiment.
* The full comparison uses eight fixed examples, a compound navigation trace
  (b74), a withdrawal (b77) and compound scrolling (b97). Use --cases to select
  other supported traces from the frozen scheduling study. Repeat in reverse
  direct order with --modes fused draft serial to expose thermal/order effects.
  The authenticated server runs first to establish the template and reference.
* A fresh private child waits for assignment to a Windows kill-on-close job.
  One benchmark process owns the sequential stages, under a reduced environment
  and a wall timeout. It closes the server and its job before opening the DLL.
  The direct stage has no server or socket. The source engine uses its normal
  authenticated offline loopback with PID checks. A successful JSONL run must
  have two placement records, a final done record and exit code zero. Preserve
  incomplete attempts separately. Use fresh output filenames for repeats.
* [Measurements](measurements.md) links the raw runs and implementation
  revisions. audit.py reads only these records and the frozen synthetic speech
  schedules. It verifies hashes, sequence identities, expiry, live-pair scores,
  costs, fixed labels, differences and timing distributions. No model needed.

## Trust boundary and reproducibility

The main declarations come from the upstream b13368
[llama.h](https://raw.githubusercontent.com/ggml-org/llama.cpp/b13368/include/llama.h)
and [ggml-backend.h](https://raw.githubusercontent.com/ggml-org/llama.cpp/b13368/ggml/include/ggml-backend.h).
Reference SHA-256 values in that order:

~~~text
e2659bfcc2b84af14beba0839be386cac364756e106273a0390de6c27d84c9b8
b0068c964884b3dbbb39f9101dfaca0a1397cca78c993794b959462c9d5ac73a
~~~

The three by-value structures use the Windows x64 calling convention. Two
additional pointed-to layouts are checked for the singleton probe. Header
offset checks plus PE export presence are necessary but do not prove ABI
compatibility. The isolated smoke test must exercise that ABI. The runtime
inventory records SHA-256 for each of the 23 files of the local distribution
prepared by [Prepare-Engine.ps1](../engine/Prepare-Engine.ps1). Extra files or
different bytes fail the check. Live mode additionally verifies every split GGUF
against the existing preparation script. No locally built executable, bypass of
Windows policy or change to a driver, signing policy or system DLL path.

The native path requests only Vulkan0, all layers, full SWA, three sequence IDs,
4096 application-limited positions per ID (12288 reported in unified KV),
four CPU threads, unified KV and 1024 batch
positions. It logs the adapter, full layer offload counts and reported model
buffer size when available, using the [loader format](https://raw.githubusercontent.com/ggml-org/llama.cpp/b13368/src/llama-model.cpp).
Both stages require positive PID-specific Windows Compute/3D activity. These
sampled counters and worker RSS are diagnostics, not hardware attribution for
every kernel, power measurements or proof that no brief connection was missed.
No CPU fallback. A missing placement signal invalidates the run.

## What differs

The actual browser parser, prompts, grammars, roll-forward progress event and
source question builders run with a data-only Order type. The HTTP engine
supplies its own chat template. A public test prompt must have exactly the
same token IDs via /tokenize and the direct vocabulary, including special tokens
as used by the [pinned server](https://raw.githubusercontent.com/ggml-org/llama.cpp/b13368/tools/server/server-context.cpp).
Each episode starts from the same public policy instructions. Reset, startup,
GGUF integrity checks and placement setup are outside request times.

| Mode | Work performed |
| --- | --- |
| http | Shipping Engine transport, sequential plan then applicable source queries |
| serial | One persistent native context, fresh grammar and greedy decoding per call |
| draft | Serial direct calls with causal verification of up to six prior output IDs |
| fused | Same verification, with independent sequence IDs in a common decode pass |

By default direct modes apply the entire grammar before selecting an argmax.
With --singleton they first compute a stateless greedy candidate, evaluate that
one ID against the actual grammar and accept it only if valid. Rejection falls
back to the complete grammar-constrained selection using the same logits.
This follows the greedy case in [upstream sampling.cpp](https://raw.githubusercontent.com/ggml-org/llama.cpp/b13368/common/sampling.cpp).
There is exactly one grammar accept per output token. All four modes still
consume the same full prompts. The HTTP configuration is unchanged.

Each revision retokenizes the actual prompt and retains only a common *token*
prefix, always scoring the final input token again. A draft is disposable.
The logit row for the final prompt token predicts the first output. At each
subsequent position the same fresh, grammar-constrained greedy sampler chooses
and accepts one token. A mismatch immediately disqualifies all later rows of
that sequence. Before any new evaluation the unmatched suffix is removed and
only the newly sampled token fed back. No result or grammar state is adopted
from an earlier revision. Cancelled work may leave a reusable exact prompt
prefix and token guesses, never an answer. Vulkan is synchronous in the worker
and cannot be preempted inside an in-flight batch. Larger speculative batches
can therefore make cancellation worse.

The fixed battery forces plan, HERE/OTHER and VETO/SILENT for every input,
including negative controls, to make the computational workload identical.
These are separately scored model questions. The catalog belongs only to
sequence 1 and cannot instruct the planner or provide permission. A first
scroll is inappropriate on the active page in four of the eight examples.
One genuine current-page movement has later navigation. In normal use the
catalog question is conditional on a separate retrieval check. This forced
workload does not estimate its incidence in the app.

## Reading the timings

All timings are milliseconds. Aggregates use [count, median, nearest-rank p95].
No missing event is imputed as success or a fast response.

* A probe row gives raw emission times relative to the onset of a fixed text.
  tool is the first unambiguous operation through the actual progress callback.
  checks_done is the latest of that operation and the two completed source
  judgments. complete includes the entire parsed plan and all requested checks.
  The fixed summary counts exact tool-sequence matches, HERE and catalog
  accuracy, missed_both on a wrong source and false_block on a correct source.
  probe_difference identifies every disagreement with HTTP. Small changes in
  floating-point kernels or sampling defaults may change greedy results.
  No optimization should be inferred safe from matching times or short texts.
* Timelines use [handoff](../latency/handoff.py) and its hash-checked synthetic
  journals. ASR publication offsets, expiry and seal are replayed in wall time,
  skipping already expired inputs. Every attempt checks its own deadline.
  A late answer cannot be the witness for a replacement. A callback observed
  while current can be counted even if the remaining generation was cancelled.
  For a scroll, the checked version additionally needs a completed HERE output
  while current. Fused mode speculates on that second computation only after
  seeing an earlier streamed scroll, otherwise asks it after the plan. There is
  no recorded live tab ranking or catalog retrieval in this timing simulation.
  A speculative question counts as work, not permission.
* paired and checked_pairs apply the prior scheduling study's extension and
  seven-revision window to the intended first tool. The annotation is only for
  scoring. A pair on a withdrawn request is adverse exposure. The same tool can
  later refer to a different target. spare_100 counts pairs with over 100 ms
  left for further checks. These are upper bounds for the measured lane.
* live reports tool availability, censoring, cancellation overshoot and latency
  from an expired call's deadline to the next attempted live revision. Inspect
  counts alongside the quantiles. The sealed group includes any wait behind
  a still-running batch. Direct cost separates prefill, token guesses, accepted
  guesses and first mismatches. The cost fields ending in _us are microseconds.
  First batch covers native input packing through synchronization. Process time
  includes every batch and sample time includes greedy/grammar choice and token
  conversion. Both omit prompt tokenization and grammar construction. --details
  adds attempt records, without speech.
* The server reference serializes the questions for comparability. The desktop
  session may start checks on streamed progress or cancel when other conditions
  change. This experiment excludes the actual ASR, UI Automation, retrieval,
  tab identity, safety checks, focus/input revocation and dispatch. It cannot
  establish a visible-latency improvement. Judge the full live distributions,
  exact judgments, corrected and withdrawn cases and cancellation overshoot
  before considering any product integration. All app vetoes would still apply.

## Separate source trial with simultaneous ASR and UI

The following opt-in experiment needs exclusive access to the test desktop,
the original development interpreter, prepared models and isolated browser
fixtures. Only --live starts programs. Keep the desktop app closed.

~~~powershell
.local\py\python.exe -I -B -X utf8 bench\batched\source.py short --check
.local\py\python.exe -I -B -X utf8 bench\batched\source.py long --check
.local\py\python.exe -I -B -X utf8 bench\batched\source.py short --live
.local\py\python.exe -I -B -X utf8 bench\batched\source.py long --live
~~~

The default test transport is the serial DLL with singleton optimization and
full grammar fallback. Add --http for the regular Vulkan Engine as a control.
Add --fresh to either mode to require an exact current speech key even for
partial planning, using [fresh.py](../latency/fresh.py). This can only withdraw
work. The unflagged run preserves the source Session scheduler. Neither flag
changes ground truth, stimulus, ASR, observation, scoring, authorization,
corroboration, dispatch or verification. The short set uses the ten
[continuous trials](../continuous/check.py) and seed 260158. The long
set needs the four locally pinned .local/dev-flow harness files, including its
independently checked browser versions, itinerary and synthetic recordings.

The test uses the same private server to establish its public chat template
and tokenizer before loading any native DLL in the worker. The server exits
before the native stage. The child is bound to a kill-on-close job. It accepts
only framed requests over anonymous pipes. A single lease spans the current
prompt and response, with validity acknowledgments on intermediate work and
streamed pieces. If the callback withdraws its proposal, the worker trims
and acknowledges cancellation before reuse. No GPU operation can be
preempted inside the synchronous call. The adapter handles catalog preparation,
long prompts, incremental UTF-8 output and reset between independent trials.
It rejects unbounded requests. It has no route to a desktop action.

--check tests framing, stale callbacks, cancellation and reset, including
non-ASCII pieces and a synthetic prompt longer than two batches. It reads no
GGUF weights and starts no child, GUI or accelerator. --live verifies all
engine and model bytes and the browser build, and rechecks source identities
on completion. The original scorer writes its ordinary synthetic journal.
An additional .local/batched/<suite>-<stamp>.json points at its path and SHA
and records transport, placement, attempted reviews and direct inference
timings relative to each PCM origin. A complete trial can return exit code
one for failed cases. Treat an incomplete record or exception as a harness
failure. Separate successful positives, early successful positives, correct
refusals, unintended operations, cancellation latency and peak packet age.
This tests development sources with synthesized PCM and isolated real browser
windows. It does not exercise the installed EXE or an owner's voice.
