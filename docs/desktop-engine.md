# Desktop inference on the HP laptop

## Installed payload

The desktop engine uses a private [llama.cpp b13368 Windows x64 Vulkan release](https://github.com/ggml-org/llama.cpp/releases/tag/b13368) and [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507). The [Q4_K_M quantization](https://huggingface.co/lmstudio-community/Qwen3-4B-Instruct-2507-GGUF/tree/4edb920b6f14e3b9284d4502a6485103d72cde05) already on the machine matched its published SHA-256. The official split utility produced two GGUF shards of 1,496,707,264 and 1,000,580,896 bytes. They load directly, without reconstruction or a personal model directory. The server runs on Radeon 840M Vulkan by default. An explicit CPU backend is available. The program installs no driver or service.

The packaged notices include the llama.cpp MIT license, the supplied OpenMP, shaderc and json.hpp notices, Qwen's Apache 2.0 license and model provenance. [Developer preparation](../bench/engine/Prepare-Engine.ps1) pins URLs, release hashes and both final shard hashes. This helper is for assembling an installer payload. Startup reads local files only. The first attempted official release, b13736, produced a Windows Code Integrity 3077 denial for native DLLs. The December 16 b13368 package passed the launch check under the existing policy. No changes were made to security settings.

## Behavior and safety

- The engine accepts a prompt, output budget, optional GBNF output constraint, a fixed response prefix, a revision predicate and a streaming callback. Only the caller assigns meaning to the output. A static response prefix can remove the initial JSON punctuation from model generation. The callback and returned string still contain the full response.
- A private Windows job owns the server. It uses a random IPv4 loopback port, a secret inherited by the child, an authentication check at startup and listener ownership checks before every request. No server tools, web UI, disk slot path or automatic model downloads are enabled. Output streams go to the null device. Only timing and count fields are retained by the engine. The client never returns server error bodies to the UI.
- One request is active at a time. Speech uses slot 0. Screen comparisons use slot 1 to preserve the fixed speech instruction. Each slot has a 4,096-token context and shared model weights. Cross-slot prompt storage is disabled. At the end of an interaction the engine overwrites the active screen slot and trims speech to the public instruction. The release's explicit erase endpoint returned 501 without a disk save directory, so the engine uses volatile context replacement instead. This clears reusable interaction state. It does not claim cryptographic memory erasure.
- Input invalidation stops delivery immediately. A private reader can drain a native call in the background. The next request waits for the old reader and checks its own revision while waiting. A long in-flight prefill can still delay a replacement. Closing the engine terminates its own process. This design assumes a trusted local Windows account.

## Measurements, 28 December 2026

The HP reported Ryzen AI 7 445, six cores, twelve hardware threads and Radeon 840M. The [synthetic comparison](../bench/engine/compare.py) used 14 Russian requests, including corrections, multi-operation sequences, screen labels and prohibitions. The original one-slot GGUF benchmark used a compact comma-separated plan with a grammar constraint. FLM used a JSON-array prompt without a grammar constraint. Scores require exact outputs. These formats and model families differ, so the rows cannot isolate hardware effects. Synthetic choices do not establish safe actions or user task completion.

| Model and backend | Exact | Load, ms | Static prefill, ms | Median first token, ms | Median complete, ms | Median decode tok/s | Peak RSS, MiB | Aggregate CPU, s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen3 4B Q4_K_M CPU | 9/14 | 3,170 | 2,930 | 516 | 820.5 | 13.4 | 4,800 | 58.8 |
| Qwen3 4B Q4_K_M Vulkan | 9/14 | 4,355 | 1,244 | 390 | 695 | 12.5 | 3,656 | 3.8 |
| Qwen3-VL 2B Q4_K_M CPU | 1/14 | 1,098 | 1,168 | 188 | 1,070.5 | 29.8 | 2,313 | 57.9 |
| Qwen3-VL 2B Q4_K_M Vulkan | 2/14 | 1,562 | 1,243 | 156 | 1,094 | 29.5 | 2,179 | 7.5 |
| LFM3 1.7B Q4_K_M CPU | 2/14 | 1,155 | 1,054 | 391 | 1,117 | 33.8 | 1,970 | 58.8 |
| Qwen3.5 0.8B Q8_0 CPU | 0/14 | 822 | 860 | 335.5 | 1,250 | 25.3 | 1,101 | 69.1 |
| FLM Qwen3.5 4B NPU | 8/14 | 8,455 | — | 1,194 | 1,435 | — | 4,422 | 46.4 |
| FLM Qwen3.5 0.8B NPU | 0/14 | 2,773 | — | 445 | 733.5 | — | 1,595 | 20.5 |

The smaller GGUF models frequently invented additional steps. Qwen3 4B sometimes retained superseded instructions, confused a scroll with reaching the boundary, or chose the wrong tool for the right object. FLM sometimes emitted unquoted arrays. Its 4B model interpreted a quoted action as an instruction. Keep the independent checks on the controller. The previous [FLM prefix comparison](next-accel.md) found zero useful cross-utterance cache hits and the [D1 results](next-results.md) found weak Russian decisions. Those engines remain outside the installed controller.

Windows per-process GPU Engine counters sampled at 150 ms intervals peaked at 100% on the Radeon compute adapter for Vulkan. FLM reported an NPU lock and reached 100% on a distinct compute adapter. The GGUF CPU rows sampled 0% on Radeon compute. These are execution signals, without operator-by-operator placement or power measurements. CPU time covers all server threads during the trial, excluding startup. RSS excludes some shared GPU allocations. The eight trials sampled the server's TCP state 759 times with no unexpected endpoint. Such sampling can miss transient or UDP traffic. Initial shader compilation can add seconds to first use.

## Growing speech and switching between prompts

The [revision trial](../bench/engine/revisions.py) fed 18 growing text prefixes from five synthetic phrases after priming the desktop instruction. The original Vulkan path returned the first JSON punctuation at a median of 367.5 ms, with a complete plan in 617 ms. Prefilling the opening JSON punctuation produced the first generated content at 390.5 ms and a complete plan at 578 ms. Limiting physical batches to eight tokens reduced those figures to 265.5 and 422 ms but increased initial instruction preparation to 6,428 ms. That setting also penalizes long menu prompts. Shortening the model's chat template produced 168 ms and 366.5 ms with incorrect guesses about incomplete speech. Both optimizations were excluded. Four CPU threads achieved 252.5 and 405 ms, six achieved 206.5 and 369.5 ms. The latter consumed all physical cores during prefill. These trials excluded concurrent speech decoding.

An alternate [Qwen3.5 4B GGUF](https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF) on Vulkan reached 500 and 703 ms and missed an explicit correction. [Qwen3 1.7B](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF) on CPU reached 187.5 and 344 ms with additional invented steps. [Qwen3-VL 2B](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF) reached 109 and 203 ms on CPU, but produced repeated actions or incomplete placeholders. [LFM3](https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF) carries the Liquid license. These comparison weights are excluded from the installed payload.

The [interleaving trial](../bench/engine/interleave.py) alternated the speech planner and a ten-item menu. The same three menu choices were correct with either layout. One slot retained only three prompt tokens when switching back to speech. Subsequent plan generation took 2,519 and 2,978 ms. Two slots retained 330 speech tokens and returned the subsequent plans in 703 and 885 ms. The first menu lookup still took 1,558 ms. Placing unchanged labels before the changing query let later lookups reuse 223 tokens and finish in 482 and 548 ms. Trimming to the public instruction took 102 ms in the two-slot run. RSS increased by about 605 MiB. The planner still returned literal placeholders on these examples. Successful menu matching alone does not establish semantic success.

The [lifecycle test](../bench/engine/lifetime.py) checked no delivery after revocation, cancellation during prefill, cancellation after the first token, replacement, independent slot disposal, close during inference and automatic worker exit on abrupt parent death. A synchronous join originally delayed cancellation up to 1,021 ms. The revised caller returned roughly 9–11 ms after revocation in the measured prefill and external cancellation cases. In one loaded run a replacement after a deliberately long interrupted prompt still took 2,556–5,364 ms. Other workload overlap was uncontrolled. The post-cancellation cost remains a limitation.

## Reproduction

Run sequentially from the root with the desktop agent and all other model hosts closed. The comparison scripts write only synthetic diagnostics under .local/engine-lab. The installed model is sufficient for the first four commands. FLM comparisons require the separate installed FLM environment and weights. Optional comparison models are read from .local/engine-lab.

```powershell
.local\py\python.exe -X utf8 bench\engine\lifetime.py
.local\py\python.exe -X utf8 bench\engine\interleave.py
.local\py\python.exe -X utf8 bench\engine\revisions.py vulkan/q4b/base vulkan/q4b/prefix cpu/q4b/prefix
.local\py\python.exe -X utf8 bench\engine\compare.py cpu/q4b vulkan/q4b
.local\py\python.exe -X utf8 bench\engine\compare.py --array npu/qwen3.5:4b npu/qwen3.5:0.8b
```
