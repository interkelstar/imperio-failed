# CPU gate and fixed FP32 export protocol

## Measured CPU gate at 0d00ea0

Both independent [CPU steps](README.md) completed. The speech worker
used the production two-thread desktop INT8 loader with the 24 published
synthetic Estuary recordings. The profiled forward and instrumented reverse
traversals matched the original reference on all 3,526 packet transcript
digests and marker pairs, final outputs, refinements and model fingerprint.

| Forward traversal | Calls | Median ms | p95 ms | Max ms |
|---|---:|---:|---:|---:|
| Feed with a live encoder step | 403 | 44.427 | 62.337 | 107.470 |
| Whole live encoder chunk | 403 | 40.765 | 57.892 | 99.305 |
| Middle stack | 403 | 16.367 | 24.663 | 55.100 |
| Middle during history fill | 192 | 15.666 | 21.666 | 29.017 |
| Middle with full history | 211 | 17.013 | 27.148 | 55.100 |
| Feed without a live encoder step | 1,264 | 0.378 | 0.870 | 1.779 |
| Padding call | 24 | 46.082 | 64.318 | 73.183 |
| Finish call | 24 | 44.585 | 57.098 | 108.016 |
| Bidirectional rescore | 24 | 134.686 | 225.453 | 245.346 |

Across the 403 active calls the measured region took 6.997 of 18.709
seconds of aggregate feed wall time, about 37%. The traversal as a whole
took 25.138 seconds wall and 48.438 seconds of process CPU. The rescore
remains separate. These recordings were replayed without pacing, UI or a
concurrent decision model.

| Separate measurements | Calls | Median ms | p95 ms | Max ms |
|---|---:|---:|---:|---:|
| Reverse active preparation | 403 | 0.066 | 0.270 | 0.606 |
| Reverse state shift and result handling | 403 | 0.722 | 1.065 | 1.319 |
| Hot synthetic pipe echo | 320 | 0.016 | 0.059 | 0.635 |

The reverse pass validated the packed state after every chunk and took
25.279 seconds wall and 49.422 seconds CPU. Grid creation took 0.638 ms.
Peak speech job memory was 1,263 MiB, with sampled minima of 8,412 MiB
free commit and 10,358 MiB available RAM.

The separate torch FP32 test passed all 44 seeded fixed-shape cases
against the native growing history. The largest absolute encoded difference
was 0.0000122041 and the largest state difference was 0.0004730225.
Peak job memory was 2,574 MiB. Minimum free commit was 7,384 MiB and
available RAM 9,653 MiB.

The measured host work leaves room for a device experiment. It excludes
device transfers, execution, partition boundaries, ASR accuracy changes
and competition for memory and CPU. The pipe test uses an idle echo peer.
No observed speedup or shorter interaction follows from these numbers.

### Local evidence

Digests are SHA-256. The ignored files contain synthetic data only.

| File under .local | Digest |
|---|---|
| giga-load-ocla8wkk/verified.json | 048a54db40680698ac94bcccd0b6bf36c65de6d370880e352d54edc147683367 |
| giga-load-ocla8wkk/profile.json | 30be568411edc35595e81a75b719eaf596b1fe5328ca48fcc0b9467c79b51bff |
| giga-load-ocla8wkk/ipc.json | f2fade16a9b86f4bce8a0255221a32e190d55459015f5bbfaf6bf8aa3cbc4f69 |
| giga-load-ymdrqlpo/layout.json | 22b2505c40632eb17d190951cd557e3c422ba35e8bd92c24c4e7cb733a703400 |

## Fixed FP32 on CPU at 371a9aa

The supervised export completed successfully. The numerical checker passed
all 44 states with the saved histories and all 44 with actual feedback,
including the full cache shifts. Both traversals had zero elements outside
tolerance. The largest absolute differences in each traversal were
0.0000290759 for encoded and 0.000869751 for both append and history.
Clearing the first mask broke 3,067 of 3,072 encoded elements, maximum
absolute error 1.4511. Clearing the last history broke 3,065, maximum
absolute error 1.2335.

| CPUExecutionProvider | First ms | Median ms | p95 ms | Max ms |
|---|---:|---:|---:|---:|
| Saved histories, run | 21.939 | 21.943 | 22.539 | 23.083 |
| Saved histories, shift | 0.470 | 0.595 | 0.688 | 0.694 |
| Feedback, run | 22.087 | 21.835 | 25.085 | 28.531 |
| Feedback, shift | 0.439 | 0.595 | 0.881 | 1.223 |

ORT session creation took 605.905 ms. The graph has 892 nodes, 79 MatMul,
11 Softmax and 57 external matrices. The versions were torch 2.16.0+cpu,
ONNX 1.20.1, NumPy 2.5.5 and ORT 1.32.0. Export and verification job peaks
were 2,575 and 644 MiB respectively. The sampled minima of free commit
and available RAM were 7,525 and 9,626 MiB during export and 8,710 and
10,171 MiB during verification.

The CPU FP32 graph has a higher median run time than the desktop INT8
region above. The workloads differ in inputs, history lengths and numeric
path. This run establishes a reference for placement and accuracy trials.
It gives no indication that replacing the current worker with FP32 ORT
would accelerate speech.

Both JSON digests and the source digests were checked independently.
The three binary records below come from the successful result manifest.
All five files are under .local/giga-load-39v3smw_.

| File | Bytes | SHA-256 |
|---|---:|---|
| result.json | — | 20935d54d1da97a2d50049307f1ce555cca342e1a5fe228a8c9be2b22f429f35 |
| comparison.json | — | 3147fda2e9731707020e8299f5d329c403c407e377861dc16f7d4099c90c2f36 |
| fp32.onnx | 555,070 | 9cf8cef9641737c970d83b345b468f69d4260617e238d615d5ad5a125cd2a559 |
| fp32.bin | 520,093,696 | 7e0ec2c3fd2cef63311c21c746d27871e3bf717746affe7df22982b5c4ace33e |
| cases.npz | 72,560,678 | e7110a5d6726ccef58515b3f79fb12558745c31f0b9f176a4f4915e4b51e5160 |

### Reproduction

~~~powershell
$py = '.\.local\py\python.exe'
$test = '.\bench\rai_giga\export.py'
& $py -I -B -X utf8 $test --check
# Exclusive offline host only, after the inert check succeeds
& $py -I -B -X utf8 $test --live
~~~

The inert command validates the sealed CPU reports, source pins, tensor
contract, geometry and installed package paths. It imports no ML library.
The live command rechecks the original asset manifest, evidence hashes
and pinned native entry points. It reuses the [same supervisor](run.py)
and offline checks, minimum free headroom and 3,072 MiB job limit. It
requires at least 4 GiB free disk space. Two sequential supervised children
each have a 160 second timeout. The export child never creates an ORT
session. The verification child never loads torch.

1. Rerun the original layout comparison, retaining the inputs and fixed
   outputs from those exact calls. Require the previous per-case maxima
   to reproduce. No speech or PCM is needed for export. The only fixtures
   are synthetic latent vectors generated with torch seed 4158.
2. Lower the 11 layers with [ordinary ONNX operations](graph.py) using
   the pinned [matrix writer](../actors/portable.py). Keep all projections,
   both raw state branches, SiLU, RMS normalization, RoPE pairing, masks,
   gates and residuals. Use opset 17, IR 9 and static shapes throughout.
   Store 57 FP32 matrices externally to bound serialization memory.
3. Check every external offset and length, the exact sibling filename,
   graph structure, input and output contracts, all intermediate shapes
   and ONNX checker before CPU execution. Use only CPUExecutionProvider,
   two intra-op threads, one inter-op thread, no spinning or fallback.
4. Require the [independent replay](replay.py) to pass with no failing
   values in either traversal. For each value, require absolute error
   at most 0.001 plus 0.0001 times the absolute reference. Compare the
   encoded frame, both new state planes and the complete shifted cache,
   including padding. As negative controls, zero the mask at case 0 and
   discard the full history at case 43. Both alterations must produce a
   detectable output discrepancy. Controls are outside the timed series.
5. Fail closed on any mismatch. The comparison report can exist after
   a numerical failure. Only a successful exit and result.json with
   pass_cpu true permit a follow-up device comparison.

### Replay interface for a separate offline runtime

Use the fresh ignored directory printed by the controller. Authenticate
result.json against its separately recorded digest and verify each
files[name] record with sha256 and bytes before loading. Keep fp32.onnx
and its fp32.bin sibling together. The third file, cases.npz, contains
only numeric arrays saved with pickle disabled. No checkpoint, tokenizer,
user data or Python object serialization is needed in the device runtime.

The [fixed contract](README.md) defines the ordered FP32 inputs frame,
history, cosine, sine, mask and outputs encoded, append. Each array in
the fixture adds a leading axis of length 44. The two remaining fields
position and valid are int64 vectors of length 44. Case i has position
4 × floor(i/4) and valid length 1 + i modulo 4, with the modulo applied
to i alone. Terminal lengths 1 through 3 fork and discard their changes.
Only length 4 advances the stream. History shifts on axis 2 of the
individual case, dropping the first two slots before appending.

~~~python
cases = replay.load(work / 'cases.npz')
result = replay.verify(runtime, cases)
~~~

The module needs only NumPy and the standard library. The caller owns
the authenticated session and all device controls. The direct pass uses
the saved reference histories, the rollout pass uses the runtime's actual
previous updates. Both pass through all 44 cases. The result includes
passed, direct and rollout, each traversal with per-case rows, failed_cases,
max_abs and timings. The first call is included. Only runtime.run is timed
in run_ns, with a separate shift_ns. Invalid types, shapes or nonfinite
values raise. Finite discrepancies are measured even after a failure.

Numerical replay alone cannot demonstrate actual NPU assignment, lack
of CPU partitions, benefit in an interactive session, compatibility with
the deployed INT8 stream or compliant cancellation and packet age.
