# Streaming GigaAM middle block on XDNA

29 December 2026. **Actual NPU execution with failed numerical parity.**
[Protocol](protocol.md) at 511ffef. [Export on CPU](../rai_giga/results.md)
passed the direct and recurrent FP32 comparison on 44 synthetic states.
The isolated Ryzen AI 1.9 runtime's CPU provider passed those tests too.

* The 892 ONNX nodes and 57 external matrices in the original file
  became 946 operators in AMD's assignment report. All 946 VAIML, one
  STX partition, one profiled VitisAIExecutionProvider event and zero
  CPU events on the first device call. The same process running CPU
  alone recorded 913 CPU events. Device computation was BF16.
* A separate 7 second load after scoring ran 628 calls. Peak 90.56%
  Compute on Windows instance PID 44696 LUID 0x153E1. This is a
  process-specific counter, not a power reading. Creation and cold
  compile 449,828 ms. The monitored job recorded eight processes in
  total, peak commit 3,124,838,400 bytes, zero active at exit. No driver,
  protection, startup, operating system or application change.

| Provider | Session ms | First, profiled | Direct median / p95 | Feedback median / p95 | Feedback shift median |
|---|---:|---:|---:|---:|---:|
| CPU FP32 | 575 | 37.96 | 22.17 / 23.42 | 23.25 / 26.12 | 0.694 |
| Vitis AI | 449828 | 18.47 | 11.01 / 11.49 | 11.19 / 11.55 | 0.685 |

Each AMD traversal missed tolerance on **44/44** cases. Peak absolute
difference 0.31858 in the encoded output and 20.29825 in the new state
and resulting history. No claim that these differences necessarily change
words. Conversely this is not evidence that the first decoder remains
accurate. CPU INT8 in the existing worker took 16.37 ms on a different
workload, with real synthetic audio. Do not equate any kernel saving
with a reduction in visible latency.

Original receipt .local/giga-device-v9b9y97a/receipt.json SHA-256
020382b556813dffbdc6ce4844f27cc453e566570534dfe5e221526b0971073f.
See .local/independent/npu34/gigadevice.txt. Exit 0 means the test ran.

## Separate transcript diagnostic

[pipe_run.py](pipe_run.py) and the [instance adapter](../rai_giga/hybrid.py)
investigate how the numerical change propagates. No application, microphone,
UI, personal data or actuators. Run -I -B -X utf8 with the project
interpreter, --check then --live with exclusive model ownership. Use
only the original 24 published Estuary synthetic clips, rendered and
digest checked by the existing isolated CPU harness. Each of three
trials uses one speech worker, no shared model server, one fixed graph
worker and two anonymous one-way pipes. Each job allows one process.
Keep the CPU monitor, deadline and offline checks. The AMD worker
rechecks the cold receipt and copies exactly four authenticated compiled
files, in a fresh cache. Check the first-call profile and sample the
correct PID during real calls. Abort a failed or incomplete traversal.

Compare original middle vs remote on the same PCM within each trial.
Vitis AI in forward order A then B, isolated CPU FP32 in forward order
A then B to measure changing the implementation without BF16, Vitis AI
in reverse order B then A. Use 451 middle calls including 403 live,
all 1,763 packet observations per arm, 24 final outputs and 24 full
rescoring results. Reset remote history on every generation. Require the
adapter's local path to match the stock worker, and the unchanged CPU
rescore and weights in every run. Compare digest disagreement and marker
disagreement separately. No transcript or activation is saved.

Report whole active feed times, IPC inclusive call time, finish time,
CPU and resource costs. These replays are unpaced and have no competing
decision service. A single disagreement disqualifies a transparent
replacement. The previous numerical failure stands even on matching
transcripts.
