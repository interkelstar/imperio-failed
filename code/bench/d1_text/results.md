# D1-2B text decisions on XDNA 2 · 29 December 2026

**Failed.** [Protocol](protocol.md) at e33d0d1. Existing synthetic
ASR publications and original ordered sets of open pages. The [text
model](https://huggingface.co/FastFlowLM/D1-2B-NPU2/tree/79a934a74004c4571160408a03e3809a4bdf31c9)
used FLM 1.0.17, not the [audio checkpoint](../omni/README.md).
The private deployment verified eight files downloaded from the
pinned revision. Data only, no remote model code. No permissions,
interaction, or comparison on new material.

|Final decision|Correct /41|Wrong destination /41|Miss /41|False move /30|
|---|---:|---:|---:|---:|
|D1 top|29|2|10|9|
|D1 joint|21|0|20|6|
|CPU title agreement alone|5|0|36|3|
|D1 top plus CPU|5|0|36|3|
|D1 joint plus CPU|3|0|38|2|

The first row would still choose an incorrect destination twice and
move on nine controls. The joint rule still falsely chooses six.
Even agreement on the same publication leaves two false moves and
only three correct destinations.

Of 488 nonfinal publications, 59 were superseded while busy.
Only 77/429 replies were current before speech end. Timely pairs on
growing words had four consistent first moves out of 13 with top,
one wrong destination and two false switches on the 16 controls.
Joint retained two consistent moves and one false switch. In both
cases one false pair extended into a correction. With the 150 ms
reserve both had just one consistent correct move. Top also retained
one false switch. This is a timing comparison on 29 recorded clocks.

Median/p95 call times were 230.78/269.66 ms on prefixes and
232.58/278.32 ms on finals. Median final decision was 534.70 ms
after speech, p95 833.53. The separate CPU index took 25.41 ms
median to build, 9.30 ms median and 23.10 ms p95 on prefixes.
The diagnostic never ran both models at the same time.

FLM PID 17548, listening after 550 ms, cold query 4,877.49 ms.
The scored run took 128.98 seconds and 611.91 service CPU seconds.
Sampled peak RSS 2,809 MiB. The PID-specific Compute counter on
LUID 0x153E1 peaked at 51.62%. PnP property
{60B193CB-5276-4D0F-96FC-F173ABAD3EC6} 2 read back as 87009
for NPU Compute Accelerator Device, 79100 for Radeon 840M.
This shows NPU activity, not full graph placement. The adapter
lookup ran during the measurement. No power reading. Of 3,519
samples, no unexpected TCP connection or denied Python operation.
The separate CPU check had 91 clean samples. No network policy
changes, microphone, task dispatch or production dependency.

Local .local/independent/drift33/d1text.txt and
.local/d1-text/replay-1798516833368380900.jsonl, SHA-256
d7557a685d7737dfb5ecf5f7db5b3008793496b27fc6c9f574781605d2330884.
