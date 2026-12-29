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

## Paired streaming results at 500358f

**Reject a transparent substitution.** Both NPU passes produced the same
observations in opposite orders. Compared with stock INT8 they changed
the streaming final text on 4 of 24 clips and some packet text or
alignment on 20 of 24. The whole replay took 4.6–5.1% less wall time.
The unchanged full CPU rescore cannot repair a decision already made
on a different partial hypothesis.

This recount used only the archived trial rows and stock reference.
The three harness source hashes in the receipt match revision `500358f`.
Its pinned `src/next_giga.py` SHA-256 was
`0ce5b4e2569a6400236f682994d61472f585cc5c7df539c18111af185d2aa35e`.
The receipt `.local/giga-load-kz2_n118/verified.json` has SHA-256
`ac5711cc20a651b59946340f2e4f2aaa86acac4cd9d61a84829afff17e42fe4d`.
Each input below matched its receipt entry.

| File under .local | SHA-256 |
|---|---|
| giga-load-tlidrm59/0-stock.json | `0a9e63febc576052c87d63cb316971b80327a592028f1db37a129455c1bc707a` |
| giga-load-1k213ncy/trial.json | `919eb8f5ef93f5219e7ab4174d3b8f1f83188b05167269058eb2d2e758669978` |
| giga-load-5x2iehk5/trial.json | `116a34dc05eb2e8f6b27c0a1db78a71d5d2761b11220c6bc6da906931323b7e3` |
| giga-load-upe17k3g/trial.json | `c30bb5cfd38ec9db2b1b4098813ca77c8a8b0c228b52a2a8342d1630d4775797` |

### Text and alignment

A retained the local INT8 middle. Its packet, final and rescore fields
matched both stock traversals for every clip in all three trials. The
model fingerprint matched throughout. B called the exported middle in a
separate process, either CPU FP32 (F) or Vitis AI BF16 (N). All 72 B
rescores matched stock. The two N traversals agreed exactly after joining
by clip and packet position, including markers and finals. Count them
once for disagreement rates.

Each cell gives **text digest changes / marker pair changes**. The pair
tracks the sample endpoint of the latest lexical token and the number
of complete characters. The final count covers the entire stripped text.
Live packets exclude the last four zero packets per clip. The active
subset starts at packet five and advances by four. Repeated hypotheses
contribute repeated observations. The hashes reveal neither word error
rate nor which transcript is better.

| Comparison | Live 1,667 | Active 403 | Padding 96 | All 1,763 | Clips with packet changes 24 | Streaming finals 24 |
|---|---:|---:|---:|---:|---:|---:|
| A vs F | 259 / 481 | 67 / 124 | 24 / 31 | 283 / 512 | 18 / 22 | 5 / 8 |
| A vs N | 219 / 284 | 56 / 72 | 22 / 16 | 241 / 300 | 13 / 19 | 4 / 6 |
| F vs N | 170 / 289 | 44 / 75 | 13 / 15 | 183 / 304 | 17 / 22 | 3 / 2 |

The CPU FP32 control changes the implementation and arithmetic before
any device conversion. Of 1,763 packet texts, 1,421 agreed across all
three paths, 159 changed identically under both exports, 101 differed
only on F, 59 only on N and 23 differed three ways. F vs N measures the
additional provider and precision change together. This experiment
cannot isolate BF16 rounding from other provider differences.

* Both exports agreed on different final texts from A on b844, b849 and
  b850. Their final lengths increased by 2, 2 and 1 characters.
* Only F changed final text on b845 and b863. Only N changed it on b857.
  Thus F vs N disagreed on three final digests with equal lengths.
* Both exports moved the final lexical endpoint 640 samples earlier on
  b854, b856 and b858. F alone moved it 640 samples earlier on b855
  and b857. N matched A on both final markers for b857 despite its
  different text.

Against A, N changed the lexical endpoint on 192 packets and the
complete character count on 164. The union was 300, including 109
with unchanged text. On the 403 active feeds, 27 had matching text
but different markers and 11 had different text with matching markers.
Checking only the last digest would miss both kinds of streaming drift.

### Timings and process costs

Recomputed from per-clip times with a nearest-rank p95. Each row covers
one unpaced traversal of all 24 clips. Active feed includes the worker's
text digest and alignment work. Finish includes finalization, markers
and full CPU rescore. Arm wall and CPU seconds cover the speech process
loop after warm-up, excluding provider setup. CPU divided by wall gives
average logical cores used by that process during the arm.

| Trial and arm in run order | Active median / p95 ms | Finish median / p95 ms | Wall s | Speech CPU s | Cores |
|---|---:|---:|---:|---:|---:|
| N forward A | 46.87 / 59.31 | 193.35 / 251.97 | 25.980 | 51.125 | 1.97 |
| N forward B | 44.26 / 55.06 | 187.73 / 245.40 | 24.664 | 42.250 | 1.71 |
| F forward A | 47.03 / 61.89 | 195.06 / 250.67 | 26.204 | 51.359 | 1.96 |
| F forward B | 53.76 / 65.98 | 203.37 / 241.75 | 28.929 | 46.438 | 1.61 |
| N reverse B | 42.83 / 49.50 | 188.41 / 227.60 | 23.726 | 40.578 | 1.71 |
| N reverse A | 45.61 / 52.76 | 188.74 / 241.16 | 24.866 | 48.938 | 1.97 |

Pairing the same active feeds, N saved a median 2.275 ms forward
(283/403 faster) and 2.531 ms reverse (306/403 faster). F cost an extra
7.614 ms at the median (71/403 faster). The first profiled N forward
feed took 204.036 ms, including 141.735 ms in the callback and 137.072 ms
in the graph. The remaining 402 peaked at 68.078 ms. The reverse N
pass peaked at 57.202 ms. These are service times without live capture
or a concurrent planner. They do not measure display latency or packet age.

Each B traversal contained 451 calls across 24 consecutive generations,
403 live plus one padding and one finish call per clip. All chunk indices
were consecutive from zero. The callback includes framing, pipes,
provider computation and state handling. The extra time is the median
of paired callback minus graph times. Provider CPU is cumulative process
time through the last reply, including imports and setup. Its interval
differs from the speech CPU interval.

| Provider | Session creation ms | Graph median / p95 ms | Callback median / p95 ms | Extra ms | Provider CPU s |
|---|---:|---:|---:|---:|---:|
| N forward, cached | 1130.46 | 11.49 / 16.56 | 12.76 / 18.00 | 1.20 | 3.250 |
| F forward | 669.54 | 21.81 / 25.15 | 23.20 / 26.55 | 1.35 | 19.328 |
| N reverse, cached | 935.50 | 11.11 / 12.67 | 12.36 / 14.55 | 1.23 | 3.359 |

### Placement and memory

Both cached N runs reported a single STX partition with 946/946 VAIML
operators and no CPU assignments. CPU was also registered, but the
first-call profile showed one Vitis AI event and zero CPU events.
F showed 913 CPU events. During real calls the sampled Windows Compute
peaks on LUID 0x153E1 were 35.07% for PID 45208 and 24.36% for PID 46044.
Only the first graph call was profiled. Peak counter samples cannot
establish sustained utilization or energy savings.

| Trial | Samples | Speech job peak MiB | Minimum free commit MiB | Minimum available RAM MiB |
|---|---:|---:|---:|---:|
| N forward | 940 | 1266 | 7539 | 9153 |
| F forward | 1007 | 1266 | 7293 | 8837 |
| N reverse | 908 | 1266 | 7606 | 9130 |

These minima cover the speech worker monitor window across both arms.
The job peak excludes the separate graph process. Its peak was not
retained in these receipts. The earlier cold compile job used a different
workload, so a combined peak or memory saving remains unknown.
