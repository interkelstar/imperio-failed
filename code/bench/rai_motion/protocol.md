# First-movement encoder on Ryzen AI 1.9

Status at preparation is **unrun**. This standalone experiment has no
application imports, speech input, UI, authority or change to the installed
product. It asks whether the complete FP32 graph from the [course
study](../course/results.md) can execute any verified NPU partition, how long
that takes, and how its three output heads differ from CPU FP32.

## Route

Use the existing AMD 1.9 administrative image and its private embedded CPython
and site packages. The [older Windows EP failure](../../docs/benchmarks.md)
used another ORT and provider combination. The [GenAI study](../../docs/rai.md)
also observed a declared accelerator with CPU-only execution. This probe uses
the SDK's own onnxruntime-vitisai 1.30.0 and bypasses neither Windows policy
nor provider errors. It registers no system EP and installs nothing.

[AMD's quantization guide](https://ryzenai.docs.amd.com/en/latest/model_quantization.html)
describes automatic BF16 compilation for floating-point transformer input.
Use the default compiler options on a device matching the SDK quicktest's
STX/KRK IDs. No PHX bitstream, INT8 target, or custom compiler flags. As in
[AMD's deployment guide](https://ryzenai.docs.amd.com/en/latest/modelrun.html),
request an assignment report with a fresh disk cache. The BF16 pipeline is
the requested route. These counters cannot certify the arithmetic precision
of each instruction.

The private environment was originally prepared for GenAI. Full compilation
dependencies may be missing. A standalone vaiml.dll was absent at inspection.
The SDK's waic wheel source in aie4_models/vaiml/vaiml_loader.cpp describes a
possible static EP implementation too. Support in these particular binaries
remains unverified. Any policy block, missing library, compiler rejection,
timeout or missing evidence ends this trial. Keep the failure. Do not retry
with a different runtime or relax protections.

## Future execution

Reserve this PowerShell command for an authorized run on an otherwise idle
and offline host. Start at the repository root.

```powershell
& .\.local\rai\py\python.exe -I -B -X utf8 .\bench\rai_motion\probe.py --live
```

The parent checks private runtime digests and the pinned course manifest,
matches hardware without retaining PCI output, and copies and checks the graph
and external weights in a fresh ignored .local/rai-motion-* directory. Each
trial retains its own model copy, cache, worker.log, profiles and, on success,
result.json. Keep these files private. No prior cache or personal profile is
an input. The worker starts inference only inside a single-process Windows
job with 6 GiB commit limit and kill on close. The parent requires 8 GiB
free RAM, commit headroom and disk before staging, checks a 2 GiB floor at
runtime and stops after 300 seconds of supervised work. ORT telemetry is off.
The Python socket audit hook and sampled child endpoint check cannot enforce
native network isolation. The child has dead loopback proxy settings in
its own environment. Run locally without changing system policy. The job
limit was reduced from 8 to 6 GiB before the first run to fit the measured
9,662 MiB of free commit, retaining a 2 GiB floor before and during the run.

## Measurement and failure criteria

* Use the identical [portable graph](../actors/portable.py) for both sessions.
  Bind the symbolic tokens dimension through ORT before partitioning. Require
  an actual session input of shape [1,32] int64. The file remains symbolic.
  A compiler requiring a static source file could reject this route. One
  unpadded synthetic row of consecutive IDs 1000 through 1031 avoids importing
  a different tokenizer, any evaluation corpus or user content.
* Use two intra-op threads, one inter-op thread and disabled intra-op spinning
  for both sessions. Measure CPU first, then Vitis AI. Record session creation
  including any compile separately from the first profiled call. Disable
  ORT's provider retry at construction and during inference. A CPU partition
  within a mixed graph is allowed and counted.
* Require a fresh unique AMD deviceStat report with consistent totals and
  positive NPU nodes. Also require an actual VitisAIExecutionProvider node
  event in the ORT trace of the same session's first inference. CPU needs its
  own observed CPU event. The compiler counts graph nodes. The trace counts
  execution events after fusion. Do not compare the two as equivalent units
  or equate node share with compute share. If either source fails, placement
  remains unverified. Inspect the raw report for which operations moved.
* End profiling, warm each session twice, then alternate which session runs
  first in 24 paired measurements. Report all synchronous run times, median
  and nearest-rank p95 including output delivery. This measures a warm,
  isolated, fixed-length encoder, excluding tokenization and desktop costs.
  Cold creation order and system file cache are uncontrolled.
* Check shapes, float32 dtype and finiteness on every call. Compare maximum
  absolute logit difference and changed argmax counts for p (32 token tags),
  a (one side) and t (one family). Report the first pair and worst warm pair
  per metric. Any changed argmax demonstrates disagreement. Agreement on
  repeated copies of one synthetic row gives no language accuracy, safety or
  production latency guarantee. A favorable result still requires real
  speech coverage, varying lengths and concurrent workload measurements.
