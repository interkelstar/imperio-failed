# CPU speech loader memory study · 29 December 2026

The [development experiment](memory_giga.py) compares independent
GigaAM processes on the same laptop. It uses the two-thread desktop
decoder, pinned CPU Torch 2.16.0 and the same safetensors checkpoint
as the Windows application. There were no microphones, desktop
actions, personal data or concurrent model owners.

## What allocated memory

In the preceding resident trace
`.local/startup-trace-1798501460734447400.jsonl`, speech private
memory increased from 328 MiB at 12.33 s to 1,516 MiB at 13.44 s,
then reached a sampled 2,109 MiB, dropped to 1,689 and rose to
1,873 by readiness. The lowest system commit headroom was 190 MiB
while other models were also loading. Coincident maxima cannot be
derived by adding each process's independent peak.

The checkpoint header reports 449.72 MiB of FP16 encoder tensors
and 13.98 MiB of FP32 tensors. The original constructor first makes
the dense encoder in FP32. The source then maps the 463.75 MiB
checkpoint, copies its weights, releases the mapping and converts
the encoder and active head's 123 standard linear modules to INT8.
Those linear weights alone occupy approximately 867 MiB in FP32.
The inactive raw head is only 6.97 MiB. Both heads stay present.

In the controlled runs the largest Windows peak was already observed
on the return from safetensors loading. At that point private bytes
were 2,112–2,113 MiB and the recorded process peak was 2,575–2,576
MiB. Periodic sampling can miss this brief extra pressure.

## Method

1. The stock loader uses the original `next_giga.load` from the
   experiment's pinned source and the same desktop INT8 conversion.
   The additional observation points follow the constructor and
   `load_file`. All processes use one OpenBLAS thread and four Torch
   threads during load, followed by two Torch threads for conversion,
   warm-up and recognition.
2. The first alternative constructs just the Zapformer encoder on
   Torch's meta device. The preprocessor and heads remain ordinary
   CPU modules. The temporary constructor substitution is confined
   to this private child. Strict loading with assignment binds the
   checkpoint tensors. Each ordinary linear converts to FP32 then
   packs with the original dynamic INT8 conversion. The remaining
   encoder tensors return to FP32 before inference. This alternative
   reduced the peak but **increased ready private memory**.
3. The second alternative additionally clones the small FP32 tail
   so unchanged inputs cannot keep the full mapping alive. It reuses
   one contiguous 16 MiB FP32 work buffer, sized by the largest
   linear weight. Each weight is copied into that buffer and packed
   immediately. Biases have separate storage. No borrowed scratch
   matrix can be relied on after packing. The two changes were
   evaluated together. We did not isolate their individual effects.

Two private Piper children regenerated the 24 disclosed
[Estuary](../estuary_replay/README.md) utterances in original order.
The source seal, diagnosis, synthesis procedure, per-clip metadata
and padded PCM hashes must match the published receipts. Each fresh
recognizer processed the complete bank in forward and reverse order.
Each utterance used a fresh `DesktopDecoder`, consecutive 1,280-byte
packets, four right-context packets, the normal finish and the
bidirectional rescore. No real-time pacing or IPC simulation.
This tests decoder identity and memory in isolation. It makes no
claim about packet age under desktop contention.

After timing, each process unpacked **one layer at a time** to hash
its integer representation, quantization scheme, scale, zero point,
bias and tensor metadata. The test also compares module types,
training flags, all named remaining parameters and buffers, devices,
shapes, strides, Torch version, backend and thread count. Storage
addresses and native handles are intentionally excluded. All markers
and SHA-256 digests of the exact strings must agree with the first
stock traversal, including punctuation, whitespace, padding,
final markers and the separately rescored text.

## Measurements

| Arm and order | Job peak MiB | Private after construction / source / load MiB | Ready / after both traversals MiB | Peak RSS MiB | Load to ready ms | Max packet / median finish with rescore ms |
|---|---:|---|---|---:|---:|---:|
| Stock A | 2,577 | 1,646 / 2,112 / 1,647 | 1,923 / 2,039 | 1,702 | 8,706 | 115.8 / 149.8 |
| Per-layer B | 2,379 | 332 / 797 / 797 | 2,259 / 2,375 | 1,875 | 6,557 | 120.2 / 157.0 |
| Per-layer B | 2,380 | 332 / 797 / 797 | 2,259 / 2,375 | 1,878 | 5,511 | 123.3 / 147.4 |
| Stock A | 2,577 | 1,646 / 2,113 / 1,648 | 1,924 / 2,039 | 1,703 | 6,597 | 154.2 / 153.3 |
| Shared FP32 scratch C | 1,263 | 333 / 798 / 830 | 644 / 792 | 1,079 | 5,825 | 111.8 / 146.3 |

Across each child the 123 packed layers, 494 module entries, 125
parameter entries and two buffers matched. Every traversal pair
matched the stock reference for 3,526 packet outputs with markers,
48 finishes with markers and 48 independent rescored strings. No
network endpoint appeared in the sampled child checks. The scratch
child had 791 polls with minimum free commit of 7,877 MiB and at
least 10,720 MiB RAM available. Compared with stock A, C reduced
Job peak by **1,314 MiB** and ready private memory by **1,279 MiB**.
Only one C child was measured. Load and latency numbers include
uncontrolled file caches and scheduling. Test the final installed
version during full resident startup before relying on these savings.

The 0.2.25 package inventory `.local/delivery/release-c7fvjb1u/installed.json`
has SHA-256 `99571e33b4fb8c56ec935b437c91e076105eebb4c496f3b42ea2b443db62c5f4`.
The development and packaged hashes agree for Torch's module and
parameter implementations, device context and meta registrations,
dynamic linear layer, quantization routine and safetensors Torch
loader. The study adds no dependency on another wheel. This is a
file comparison, not a run of the installed app.

## Reproduction

Use the development source from this experiment's commit. The entry
point pins the original loader bytes, model manifest and Estuary
receipts. Later production changes will require a new comparison.
Only `--check` is suitable while another workload owns the models.
Each live child has a one-process 3,072 MiB kill-on-close Job.
Require at least 7,168 MiB of free RAM and free commit before launch.
Stop below 4,096 MiB of either, on an observed socket or after
160 seconds. Only the private controller creates the synthetic
buffer. No PCM or model weights are written to the reports.

```powershell
$py = '.local/py/python.exe'
& $py -I -B -X utf8 bench/engine/memory_giga.py --check
# Exclusive model window only
& $py -I -B -X utf8 bench/engine/memory_giga.py --live --mirror
& $py -I -B -X utf8 bench/engine/memory_giga.py --live --pair
```

The original A/B/B/A reports are under `.local/giga-load-tlidrm59`.
The C run used `--live --scratch` with that pinned first A result and
a freshly regenerated, hash-identical bank. The `--pair` command
regenerates both sides for an independent A/C comparison.

| Report | SHA-256 |
|---|---|
| 0-stock.json | `0a9e63febc576052c87d63cb316971b80327a592028f1db37a129455c1bc707a` |
| 1-compact.json | `3f663b91358078a7a6e32efd788018bf66e29b646032a86f94dd4717c206fa91` |
| 2-compact.json | `ad3592611c12f88d91ed91fc7a457403fa49c216573e15e8a8ad12d8eeebbb05` |
| 3-stock.json | `6bb6c9b763096e93e546085461e8e5d45da47d0b14c7f3ab75162f6fa5270f66` |
| `.local/giga-load-59mi1a7s/0-scratch.json` | `b3b5bdbd7ed8bbcbc6940b2a71d96f5e9a4898671bd97bfdbb2cd5e4230b4575` |
