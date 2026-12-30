# Measuring a third terminal question in the same Vulkan batch

The [timing projection](README.md) used the second lane's incremental
cost as an estimate for a third. [triple.py](triple.py) measures the
actual first batch, votes, first unambiguous tool, plan and available
interval on the published b74 clock. It also checks b77 for exposure
on a withdrawn target. No execution, browser, microphone, audio
simulation, display, network listener or request. The script reuses
synthetic text, CPU title votes and their recorded completion times.

## Run

Only the check and audits are inert. Use the development interpreter
from native Windows PowerShell. The check verifies the 23 binary pins
and ABI exports as files and exercises the decoder on a synthetic
causal table, including cancellation, two distinct terminal margins,
disjoint sequence IDs, vetoes and the replay schedule.

~~~powershell
$p = '.local/py/python.exe'
$test = '-I','-B','-X','utf8','bench/continuation_lab/triple.py'
& $p @test --check
~~~

For live inference first ensure exclusive access to the model and
accelerators and close Imperio. Keep the synthetic results in a new
ignored location. Run the preflight first.

~~~powershell
$id = [guid]::NewGuid().ToString('N')
$smoke = ".local/third-smoke-$id.jsonl"
$full = ".local/third-$id.jsonl"
& $p @test --live --smoke > $smoke
if ($LASTEXITCODE) {throw 'Native preflight failed'}
& $p @test --audit $smoke --smoke
if ($LASTEXITCODE) {throw 'Preflight mismatch'}
& $p @test --live > $full
if ($LASTEXITCODE) {throw 'Incomplete measurement'}
& $p @test --audit $full
~~~

Exit 2 from the auditor indicates a disagreement, failed probe or
adverse window. A zero exit permits zero opportunities. Examine the
reported counts before drawing conclusions. An assertion or worker
failure invalidates the run.

## Isolation and identity

The parent uses the application's restricted environment and private
lifetime job. A child requires the ownership handshake and exclusive
Imperio mutex before verifying all four pinned split GGUF weights, the
runtime inventory, x64 layouts and PE exports. Use only the original
[b13368 binding](../batched/abi.py), [native context](../batched/native.py),
[causal decoder](../batched/decode.py) and [PID monitor](../batched/monitor.py).
Require the AMD Vulkan device, 43 of 43 layers offloaded and five
volatile sequences. Check positive process GPU activity, sampling
errors and any unexpected TCP endpoint. These samples cannot exclude
all short events or establish per-kernel placement.

The single-turn template was captured by the local
[first-choice diagnostic](../engine/first_choice.py). Check the
296-token public sample against the earlier authenticated comparison,
the first timed b74 input against 306 tokens and its shared prefix
against 281. Record the token ID digest. The current experiment
compares direct native schedules, with no HTTP parity claim. The
exact public prefixes for planning, attribution, withdrawal, arrival
and source are restored after clearing memory between schedules.
The benchmark dedicates sequence 1 to withdrawal. This configuration
measures first-batch costs outside the product's shared routing policy.

[width.py](width.py) captures requests from the current speech-only
API. It verifies both structured margin settings in the engine source.
Tokenize each legal A and B label with the pinned vocabulary and
require an exact one-token round trip. Retain the existing constrained
sampler and A bias for the speaker question. On the separate
withdrawal row boost only B by the same positive 4.596 in float32.
The grammar permits only those two responses. Compare the boosted
legal token with the ordinary constrained winner and discard the
terminal sampler. Reject ties, nonfinite comparisons and unknown IDs.
Report only labels and timings. No edited logits, token guesses,
screen content or planner answer enter either judgment.

## Matched calls and clocked replay

* Four fixed synthetic probes check attribution on the original direct
  and reported examples and withdrawal on the first published cancel
  and direct examples from [the margin study](../safety/margin_test.py).
  Check all three outputs across schedules.
* Measure each of 21 unsealed b74 publications and the separate final
  text without deadlines, then reverse the order of methods. Serial
  executes the entire plan and then both questions separately. Two
  batches planning with attribution and pays for withdrawal after
  plan completion. Three batches all three inputs in the first
  synchronized call. Record both answers even after a veto. Compare
  the plan and votes on every identical input to serial. Check the
  two serial repetitions separately.
* The paced runs use the two [recorded ranker schedules](../batched/witness.md)
  on b74 and b77. Run serial, two, three and idle in the first block
  and reverse in the second. Idle uses three lanes and skips speculative
  GPU work on an armed publication if the previous attempt was still
  running at its onset. Every CPU publication still participates in
  the bounded history, including a veto or broken title agreement.
  No actuator receives a candidate. All schedules initially seek a
  complete serial tab plan with timely A and a matching target.
  Such a proposal cannot score. The earlier witness must be obtained
  again on this clock. Its previous completion time is never borrowed.
  Only during a qualifying extension do the costs and scheduling
  under test differ. Stop at expiry and include cancellations even
  after a useful first callback. Every available paced b74 decision
  is compared with the uninterrupted serial control for that block.
* An opportunity requires the current tab callback, A for speaker and
  B for withdrawal while the revision is current. The earliest
  conflicting continuation, revision change or speech end closes
  the window. Include premature and revoked exposures. Usage of the
  present CPU observation assumes a fixed synthetic scope and a
  single uninterrupted acoustic epoch. Those fields are missing in
  the historical recording. A continuing recording could revoke sooner.

[review.py](review.py) reports cost summaries as count, median and
nearest-rank p95 in milliseconds. Ideal idle windows reuse the
historical earlier witness and CPU timestamp, assume an immediately
free device and shift the uninterrupted answer costs. They are
sensitivity projections. Paced windows report prior index, current
index, classification, three-response timestamp, remaining ms and
projected margin at disabled Select. Margin lists are minimum, median
and maximum over the same 16 separate preflight calibrations as in
the initial projection. Only the first read overlaps. Neither UIA
read actually runs. No positive window measures rendering or task
completion, and no absence of windows demonstrates safety.
