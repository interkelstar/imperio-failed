# Variable-length Course speech in a fixed 32-token graph

The CPU gate below is specified before measurement. Only the metadata check
has run at preparation. This is a private numerical experiment with the
[Course model and its published synthetic ASR journal](../course/results.md).
The desktop product, current user data, listening and dispatch are out of scope.

## Preparation

Run from the checkout with the private development interpreter. The first
command checks the interpreter, export manifest, configuration, file sizes
and dependency paths. It does not import the numerical packages, load the
graph, weights, tokenizer or journal, or create an output directory.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\rai_motion\mask.py --check
```

Reserve the following command for the supervised CPU window. It needs no
installation. ONNX and ml_dtypes are the [export wheels](../actors/export-requirements.txt)
in .local/actors-graph. The rest comes from .local/py and .local/aux.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\rai_motion\mask.py --live
```

The isolated child reuses the [probe supervisor](probe.py), with one process,
6 GiB job commit, kill on close, 300 s timeout, 8 GiB initial free RAM,
commit headroom and disk, and a 2 GiB floor. It uses private profile and
temporary directories, no downloads, a Python socket audit hook, dead proxies,
sampled child socket checks and disabled ORT telemetry. These checks do not
isolate every native network operation. Use the existing offline lab. The
worker verifies SHA-256 for the graph, external weights, Course manifest and
journal, tokenizer and config, and selected native entry points. CPU ORT
1.32.0 uses two intra-op threads, one inter-op thread, no spinning, no memory
arena and no provider retry. Load the two sessions successively.

## Graph contract

The [FP32 exporter](../actors/portable.py) produces an IR 9 opset 17 model
with one unpadded dynamic row. Read it with `load_external_data=False`.
Keep the original scaled dot products, rotary positions, local attention
terms and external tensor offsets. Verify 89 external matrices in the original
aligned layout and 22 last-axis attention Softmax nodes. Immediately before
each Softmax, add one shared right-key bias. Position zero still feeds both
pooled heads. No new weight file or link belongs to the graph. CPU checking
uses a temporary copy of the exact graph and the original verified fp32.bin.

For length n including special tokens, with 1 ≤ n ≤ 32, feed int64
`input_ids[1,32]` with pad ID 50283 after the last real token. Feed float32
`attention_mask[1,1,1,32]` with zeros for keys before n and −10000 for the
rest. Padded queries may produce nonzero vectors. They cannot contribute
keys to a later layer and are excluded from comparison. Require finite FP32
outputs p[1,32,5], a[1,3], t[1,5] including the unused tail of p.

## Frozen sample and CPU gate

1. Test all lengths 1 through 32 using consecutive IDs starting at 1000.
   These rows exercise dimensions, including shorter lengths than a complete
   tokenized phrase. They carry no linguistic label.
2. Visit the 80 Course recordings and their live proposals in journal order.
   Use the already normalized ASR words and original tokenizer, with automatic
   padding and truncation off. Skip empty or overlength sequences. Keep the
   first 64 distinct token rows plus the first row at every otherwise uncovered
   eligible length. Do not select by decision, score, outcome or freshness.
   Preserve the word grouping used by [Course inference](../owed/ort.py).
3. Compare each padded call to the original unpadded CPU FP32 graph. Repeat
   short cases after replacing all masked IDs with other non-pad vocabulary
   IDs. Check valid token logits, means over each ASR word, and both pooled
   heads. Require maximum absolute error ≤ 0.001 and no changed argmax in
   either run. As an independent sensitivity control, intentionally omit
   masking on the seven-token numeric row and require a valid p logit to
   change by more than 0.001. Record any divergence in comparison.json.
4. Only use a successful run with result.json and a verified numeric archive
   round trip. No time, language quality, speech authorization or placement
   claim follows from this gate.

## Private interchange

The unique ignored .local/rai-mask-* folder contains graph/fp32.onnx alone in
the graph subdirectory, cases.npz, comparison.json, worker.log and result.json.
The result records hashes and coverage. The numeric NPZ uses no objects or
pickle. Read with `np.load(path, allow_pickle=False)`. Token IDs are recoverable
synthetic material and stay private. No transcript is exported.

| Key | Type | Shape and meaning |
| --- | --- | --- |
| input_ids | int64 | [N,32] |
| attention_mask | float32 | [N,1,1,32] |
| lengths | int64 | [N] valid lengths |
| kind | int64 | [N] numeric 0, Course ASR 1 |
| word_ids | int64 | [N,32] zero-based word, −1 for controls, specials and padding |
| p | float32 | [N,32,5] unpadded FP32 reference, unused tail filled with finite zeros |
| a, t | float32 | [N,3], [N,5] unpadded FP32 reference |

Use slices i:i+1 to retain the batch dimension. Compare p only up to the
corresponding length. The last successful line gives the exact directory
name and graph and archive digests for a **separate** [AMD run](extended.md)
with the private Ryzen AI interpreter. Do not use partial output or carry an
old compilation cache forward.
