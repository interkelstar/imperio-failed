# Batched decoding measurements · 28 December 2026

**Decision.** Leave the application untouched. Exact-grammar verification of
three independent answers reduced the median time for that forced workload.
This did not reliably provide a pair of early, checked scroll proposals in the
recorded speech windows. There was also an observable cost to cancellation.

## Evidence and scope

The four UTF-8 logs are the original JSONL lines from the isolated Windows
worker. Run the [offline verifier](audit.py) against [SHA256SUMS](evidence/SHA256SUMS)
as described in the [protocol](README.md). Each invocation exited successfully.
No executable, model, protected setting or user application was changed.

| Log | Benchmark revision | Invocation after --live | Interpretation |
| --- | --- | --- | --- |
| [smoke](evidence/smoke-01.jsonl) | 4ec4000 | --smoke | Two probes, no timelines. ABI exercise only |
| [initial](evidence/full-01.jsonl) | 4ec4000 | --details | Kept for diagnosis, excluded from speed comparison |
| [full grammar](evidence/full-02.jsonl) | f6e361f | --details --modes fused draft serial | Corrected control |
| [singleton](evidence/full-03.jsonl) | 59c9ba3 | --details --modes fused draft serial --singleton | Same corrected scheduling, upstream greedy test |

The initial reference accidentally submitted the two source questions together
after the plan in the direct serial and draft modes. That especially distorted
the fixed-probe source times. The control was corrected, an inert sequence-width
test was added, and both measured runs used the same reversed direct-mode order.
Initial fixed judgments still matched the HTTP answers. Even the first live run
showed large outliers, including a serial cancellation p95 of 2043 ms.
The experiment does not isolate a cause for that tail. Never infer guaranteed
response times from a later median.

In the corrected runs the server and DLL each processed 296 tokens in the
public tokenizer cross-check. The DLL reported AMD Radeon 840M Graphics,
43/43 layers offloaded and 2696.04 MiB in the reported Vulkan model buffer.
Peak process RSS was 6632 and 6638 MiB for the server, 8039 and 8139 MiB for
the native worker. Windows PID counters registered compute/3D activity in
both stages, with no PDH errors or unexpected TCP in the samples. Those
snapshots cannot certify all kernels or exclude sub-sample traffic.

## Fixed questions

Medians in ms. All modes ran the same three complete questions per input.
The checks column includes both source judgments and the first tool. The
complete column also requires the parsed plan. The last column sums token
selection and piece conversion across all eight probes, in ms.

| Run | Method | Tool | Checks | Complete | Sum in direct sampler |
| --- | --- | ---: | ---: | ---: | ---: |
| 02 | HTTP | 298.8 | 1489.4 | 1489.5 | — |
| 02 | Serial | 462.4 | 1850.7 | 1850.9 | 4819 |
| 02 | Draft | 509.9 | 1827.2 | 1827.5 | 4749 |
| 02 | Fused | 972.4 | 1089.1 | 1696.5 | 5150 |
| 03 | HTTP | 261.2 | 1302.8 | 1302.9 | — |
| 03 | Serial | 263.4 | 1265.8 | 1265.9 | 440 |
| 03 | Draft | 330.9 | 1206.1 | 1206.2 | 380 |
| 03 | Fused | 653.0 | 709.5 | 947.7 | 358 |

Across run 03 direct modes, 462 singleton checks passed and 20 required
complete fallback. No fixed answer or sealed tool sequence changed relative
to run 02 or the corresponding HTTP outputs. This says nothing about a tool
selecting the right target. All modes got 7/8 plans, 6/8 speech-only source
answers and 8/8 catalog judgments correct. Probe 5 specified moving down
before selecting another tab. The speech-only gate wrongly rejected the
current page. Probe 6 required the bottom of the passes tab. The planner
omitted the tab and the HERE gate missed the source. Only the forced catalog
question vetoed that scroll. This experiment bypassed the retrieval trigger,
so it does not establish that the real application would ask that question.
No target or request was dispatched.

## Replay against ASR publication times

57 possible live revisions across three clips, followed by three sealed calls.
Fresh counts include Wait and incomplete proposals. Successor latency is
measured from the preceding expired revision until the next live attempt
yields an unambiguous tool. Only successes of this race have latency values.
Read these conditional medians alongside the count. Exit is time past deadline
before cancellation returns to this worker. All timings below are in ms.

| Run | Method | Fresh / tried | Successor count, median | Exit median / p95 | Sealed complete median |
| --- | --- | ---: | ---: | ---: | ---: |
| 02 | HTTP | 4 / 57 | 4, 439.6 | 8.3 / 22.6 | 895.0 |
| 02 | Serial | 5 / 54 | 5, 446.3 | 57.2 / 160.5 | 1184.8 |
| 02 | Draft | 4 / 53 | 4, 460.9 | 80.5 / 155.2 | 1070.4 |
| 02 | Fused | 5 / 53 | 5, 440.5 | 58.7 / 163.9 | 1094.1 |
| 03 | HTTP | 6 / 57 | 6, 354.3 | 9.6 / 21.6 | 841.5 |
| 03 | Serial | 15 / 56 | 15, 207.0 | 37.1 / 90.4 | 715.9 |
| 03 | Draft | 12 / 52 | 12, 243.7 | 73.2 / 200.6 | 627.1 |
| 03 | Fused | 11 / 50 | 11, 208.8 | 74.2 / 226.9 | 626.0 |

* **b74, select a tab then scroll.** In run 02 every method supplied one
  matching pair and only HTTP left over 100 ms. Run 03 HTTP supplied one
  pair with no such margin. All direct modes supplied two pairs. Only serial
  left over 100 ms, for both pairs. This measures tool witnesses within one
  utterance, without proving any tab choice.
* **b77, correction replacing one tab with another.** No method supplied a
  qualifying pair for the withdrawn goal. Run 03 direct methods all emitted
  an early SwitchWindow suggestion as well as a tab proposal. Counting a
  generic fresh tool or the sealed SelectTab as success here would be unsafe.
* **b97, scroll then return to top.** No method supplied a source-checked
  live pair. Run 03 serial reached two raw pairs and draft one. They vanished
  when exact HERE completion was required. Fused launched eight joint live
  batches and completed no live source verdict. Run 02 never reached such
  a joint live batch. All four run 03 final plans were down then top.

The observed first synchronized batch took a median 122.0 ms in run 03
serial, 204.5 ms in draft and 207.5 ms in fused. Only 28/56, 14/51 and 15/50
respectively fit by their own deadline even ignoring prompt preparation and
sampling. One additional draft attempt expired before submission in b97.
As an optimistic bound on *those schedules*, replacing each completed first
pass by the desired tool immediately would leave over 100 ms on two b74
pairs and two b97 pairs in serial, zero for either in draft and fused.
This is retrospective timing arithmetic with impossible knowledge. It is
neither achievable throughput nor a way to bypass source checking.

For this GPU the next useful comparison is direct serial with the upstream
singleton check and concurrent real ASR, UI observation and protected dispatch.
The fixed-probe advantage of parallel output lanes does not justify adding
them to the critical path. Order, cache warming, load, timing variance, eight
questions, three synthetic clips and censoring preclude broad claims.
