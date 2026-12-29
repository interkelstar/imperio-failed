# GigaAM v4 at 160 ms on Ryzen AI · CPU gate

This is a pre-device feasibility study. No product edits, speech capture,
desktop, actuation, external model loader, compiler or Vitis AI session.
The inert checks exercise geometry and framing only. The two separate live
commands require an exclusive, otherwise idle, offline development host.

~~~powershell
$py = '.\.local\py\python.exe'
$test = '.\bench\rai_giga\run.py'
& $py -I -B -X utf8 $test --check
& $py -I -B -X utf8 $test --live
& $py -I -B -X utf8 $test --layout
~~~

Stop on a nonzero process exit. Never use a partial report as a pass.
Use the existing pinned development assets and CPU packages. The helper
uses the [speech study's supervisor](../engine/memory_giga.py) with the
exact updated next_giga.py digest. Each private process must receive GO
after job assignment. Use the existing owner check, one process at a
time, kill on job close, 3,072 MiB job limit, minimum 7,168 MiB of each
free RAM and free commit before launch, 4,096 MiB floors during execution
and 160 s timeout per child. A Python socket audit hook and sampled network
checks do not guarantee isolation from native network activity. Preserve
the system's security and runtime configuration.

## What actually runs

The [desktop decoder](../../src/next_giga.py) uses a single punctuated
RNN-T head. Its two CPU threads execute dynamically quantized Linear
modules alongside float operations. Each normal 1,280-byte packet is
40 ms of 16 kHz mono PCM. A 320-sample FFT with center disabled and a
160-sample hop provides 4n−1 features after n packets. A full stream step
needs 16 features. The first is therefore on packet 5, followed by every
fourth packet. It emits four 40 ms frames. Final short input is padded
to the same shape with a real length of 1–4 frames. The separate
bidirectional rescore uses the whole utterance and no stream cache.

The pinned modeling_gigaam.py has a streaming exporter (1078–1202), but
its input and encoded time axes remain dynamic even with dynamic_context
off (1626–1628). It exports a frontend, step, whole encoder and heads.
Its generic host loop copies recurrent states (3387–3454). The opportunity
here is smaller. Keep both outer stacks, the frontend, decoder, lexical
frame accounting and full rescore in the speech worker. Test the entire
middle stack in one call. Its 11 layers lack the outer stacks' convolutions,
running means and second feed-forward blocks. The actual streaming path
is _forward_chunk → _stream_layer (2443–2535), bypassing stack.forward.

## Fixed candidate

[middle.py](middle.py) provides an eval-only torch.nn.Module factory
fixed(encoder), explicit INPUTS/OUTPUTS in positional order and precomputed
grids(encoder). All graph I/O is contiguous FP32. The later export must
freeze every dimension. No tokenizer, model-generated control channel,
growing state, position-dependent gathers or integer mask construction is
required in the graph.

| Name | Shape | Bytes |
|---|---|---:|
| frame | 1 × 4 × 768 | 12,288 |
| history | 11 × 2 × 16 × 1024 | 1,441,792 |
| cosine, sine | each 1 × 1 × 18 × 16 | 2,304 together |
| mask | 1 × 1 × 2 × 18 | 144 |
| encoded | 1 × 4 × 768 | 12,288 |
| append | 11 × 2 × 2 × 1024 | 180,224 |

The input is already masked after the first stack. Pair adjacent frames
and project 1 × 2 × 1536 into 1 × 2 × 1024. The two state planes per
layer are the raw inputs before and after the first feed-forward residual.
They are **not projected keys and values**. Each attention recomputes QK
and VG on 18 rows, with 16 heads of width 32 and only two new queries.
Projecting just the new positions and caching rotated keys changes the
local RoPE positions. It would also ignore the desktop dynamic quantizer's
dependence on the range of the entire history. Return the two new slots
per layer, shift history by two outside the graph and append. The returned
encoded result includes the residual, without outer-stack normalization.

Nine possible cache fills and two key lengths suffice. With an aligned
position, query i in {0,1} admits keys from max(16−past,i) through
15+ceil(valid/2). RoPE position j is max(0,j−16+past). Left padding is
masked. A terminal short chunk must never seed a successor. Discard all
state on cancellation, completion, stream replacement or transport error.
Transferring the whole unmodified encoder's 54 cache tensors would require
3,760 KiB each way per call, before features and counters. The proposed
separate worker would hold the middle cache locally. Only a 16-byte header
and the 12 KiB frame would cross an OS pipe in each direction. This does
not eliminate the device's history input, append output, internal copies
or partition transitions.

## Measures and gates fixed before execution

1. **Pipe alone.** In a supervised process, eight warmups and 320
   synchronous round trips of 12,304 bytes each way. Check each generation,
   index, length and echoed byte. This is a hot pipe with synthetic bytes
   and an idle Python peer. Neither scheduling at 160 ms nor model load,
   cancellation or device calls are measured here.
2. **Timing.** Regenerate only the 24 published Estuary recordings via
   the original [acoustic selection](../estuary_holdout/acoustic/recover.py).
   Verify all PCM hashes, warm the actual desktop loader and replay forward.
   The wrapper times the middle from entry to the shared input projection
   through return of the transpose projection. It excludes the final outer
   residual add and reshape. Also time _forward_chunk and whole feed calls.
   Keep active live calls separate from packets without an encoder step,
   right-padding calls, finish and rescore. Summaries give medians, nearest
   rank p95, maxima and totals. Process CPU is aggregated per traversal.
   This is unpaced, with no UI, LLM or parent-to-speech transport.
3. **Preparation.** Reverse input order in the same process, creating new
   stream state per recording. Time grid selection, frame serialization
   and unpacking separately from cache shift and result serialization,
   unpacking and copy. Compare the packed cache with the live native state
   after every chunk, including startup, saturation and flush. Reconstruct
   append and output from observed activations outside these two timers.
   The surrounding call times here include extra validation and are not an
   alternative CPU latency baseline.
4. **Integrity.** Match the [stock reference](../engine/memory_giga_current.md)
   across both orders, all 3,526 packet transcript digests and marker pairs,
   final results, refinements and the full model fingerprint. Keep only
   numerical timings, counts, source hashes and monitor data in a new
   ignored .local/giga-load-* directory. No PCM, text or hidden activations
   are written. Require verified.json, which binds profile.json and ipc.json.
5. **Layout.** The separate --layout child loads the pinned original FP32
   weights. Use seeded synthetic hidden states and compare with native
   growing-history _stream_layer on 44 cases. At each of eleven positions
   fork tails with 1–3 frames, then advance one full chunk. Require float32,
   finite values and agreement on the output and all valid cached rows
   with atol 0.001 and rtol 0.0001, saving maxima in layout.json. This tests
   the static module before export, without claiming agreement with INT8.

## Decision

Compare measured middle-stack time with the separate transfer and packing
costs. Do not subtract medians to predict user-visible latency. Inspect
first and saturated chunks independently. A failed gate, or transfer and
preparation alone consuming the CPU region's budget, stops this route.

A passing study warrants at most an isolated export trial. The [previous
VAIML run](../rai_motion/results.md) placed a different 32-token transformer,
changed some argmax results and took minutes to compile. It gives no
GigaAM speed or accuracy measurement. Tiny matrix row counts, recurrent
I/O, graph partitions, BF16 rounding and a second process beside the still
required full CPU rescorer are risks. A follow-up must verify static ONNX
CPU parity first, then actual VAIML assignment and profiled provider
execution with fallback disabled, wall time including IPC, cold and cached
memory, cancellation and reset. Compare every live token, timing marker,
guard, padding reading and final response against the production INT8
stream before considering application trials. Check realistic contention
and packet age with the existing 850 ms ceiling. Neither a faster encoder
nor identical final words prove earlier safe actions.
