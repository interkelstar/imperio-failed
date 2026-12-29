# CPU INT8 streaming ablation

The [FP32 replay](results.md) identified two kinds of repeated CPU work
outside the packed INT8 linear layers. Test each on the private development
speech worker before considering a product change. Keep the original
160 ms streaming context, 40 ms packet phase, dynamic quantization,
full history, beam behavior, right padding, markers and rescore.

~~~powershell
$py = '.\.local\py\python.exe'
$test = '.\bench\rai_giga\int8_live.py'
& $py -I -B -X utf8 $test --check
# Exclusive offline host only, after the inert check succeeds
& $py -I -B -X utf8 $test --live
~~~

The check uses doubles for cache lifetime, including reentrancy and a
failed block. It checks pins, receipt count and the sign of paired savings.
No torch, NumPy, ONNX, speech loader or live child is needed for it.

## Comparisons fixed before execution

| Mode | Work in the private process |
|---|---|
| A | Original desktop INT8 loader and stream |
| G | Share an attention geometry dictionary across layers of a single chunk |
| P | Precompute the three constant FP32 projection weights |
| B | Both G and P |

The [local adapters](int8_cache.py) apply only to the particular model
instances in a single synchronous, supervised child. They never touch
the provider file or classes. No masked history, PCM or activations may
persist across streams. The existing supervisor limits each child to one
process, 3,072 MiB and 160 seconds, with a 7,168 MiB initial headroom
requirement, 4,096 MiB floors on both RAM and commit, offline audit and
sampled network checks. The experiment uses no screen or microphone.

### Geometry

The pinned modeling_gigaam.py builds a per-chunk dictionary only for CUDA
in _forward_chunk at line 2509. On CPU, _stream_layer at lines 2454–2472
repeats _stream_geometry for every layer. It already supports a dictionary
keyed by downsampling, current history length and query dimension.
The three stacks have downsampling 1, 2 and 1, and all use dimension 32.
For one synchronous single-row block the position, valid lengths, device
and attention policy are fixed. Expect two constructions instead of 19.
Check the keys on exit and discard the dictionary in a finally block.
The owner cannot be reentered. The regular bidirectional pass is separate.

### Projections

OrthogonalLinear.forward at lines 1776–1780 constructs weight times scale
on each use. Each stack projects in both directions. The three stored
weights have 2 × 768² + 1,024 × 1,536 = 2,752,512 FP32 entries. Holding
the same scaled matrices costs 10.5 MiB of tensor payload. This removes
5,505,024 elementwise multiplies and 21 MiB of temporary matrix writes
per block. It does not avoid the six matrix products. Both directions use
the original F.linear call with a transpose view for the return path.
Require an immutable evaluation instance with the same parameter version
and scale. This also applies during bidirectional rescore.

Do not cache QK or VG projected on a narrower set of time steps. The
dynamic quantizer depends on the range across the entire input tensor.

## Integrity and measurements

Regenerate only the same 24 public synthetic PCM clips and check every
digest. Measure A G P B in forward clip order, then B P G A in reverse
clip order. Start a fresh supervised worker for each of the eight runs,
using the standard 12-packet warmup. Each timing traversal has 403 live
encoder calls. Each variant must match 3,526 packet transcript hashes
and marker pairs across the two orders, plus every final result, rescore,
model parameter, registered buffer and packed-weight fingerprint.

After timing each forward traversal, run an additional untimed traversal
through the same worker. Require equality with A of SHA-256 over each
ordered sequence of tensor type, dimensions, byte count and raw contiguous
bytes. These sequences cover all 451 encoded chunks including padding and
flush, all 19 layer outputs and 54 recurrent layer tensors per chunk,
all six projection outputs per chunk and per rescore, and the 24 complete
rescore representations and their lengths. Count the geometry calls on
this pass. Verify every transcript and marker again. Emit no tensors,
text or PCM to disk. The audit changes the final process peak, so report
the timed phase's memory mark separately from the whole job peak.

The numeric traces keep the existing feed, chunk and middle measurements.
First text is the live feed that first returned nonblank text. First
lexical and first formed are the first live positive sample and completed
character markers. A missing event contributes no duration. Record the
count and require exact event alignment before pairing. These are service
times for the corresponding feed calls in unpaced replay. They exclude
the capture wait, UI, IPC, publication and downstream handling.

Use the printed fresh .local/giga-load-* directory. Each labelled JSON
includes marks, monitor samples, summaries and numeric events. In
verified.json the paired values are baseline minus variant. Positive
durations mean savings. Compare both orders separately, including median
and p95, first text, process CPU, wall time and memory. Require a zero
exit, all hashes and the final verified.json before interpreting timings.
Look for consistent reductions in active calls and first-text work across
both orders without a compensating tail, memory or rescore regression.
Mixed signs merit further replication. These samples do not isolate
thermal effects or demonstrate improvement under real-time contention.
