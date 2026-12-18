# Ryzen AI 1.9 investigation · 18 December 2026

## Finding

The stock [AMD Qwen3-VL-4B package](https://huggingface.co/amd/Qwen3-VL-4B-Instruct_rai_1.9.0_npu/tree/2b114c04c532e4c2798c61459b41edb0c2fdffb2) works in AMD's official VLM example. The example reports CPU. Its published configuration has empty provider lists for all three graphs. Changing only the decoder provider to RyzenAI in an isolated copy changes the reported device, yet leaves all observed nodes on CPU. [Gemma 4 E2B](https://huggingface.co/amd/gemma-4-e2b-it-mobius-int4_rai_1.9.0_npu/tree/02822aa31a24f6eeb8ff0774d5c6b7c09cb24f81) provides a positive control on the same laptop, with mixed RyzenAI/CPU decoder execution and CPU image processing. Keep FLM as the default. The two optional SDK modes are for inspection.

## Environment and sequence

- HP Ryzen AI 7 445, Gorgon Point, Windows 10.0.26300, NPU 32.0.203.329, Radeon 840M 32.0.22068.0. [Release notes](https://ryzenai.docs.amd.com/en/main/relnotes.html) include Gorgon Point. [Windows instructions](https://ryzenai.docs.amd.com/en/main/inst.html) illustrate 32.0.201.448. No driver replacement or inference about compatibility from the version string alone.
- No default full SDK directory or installation variable was found. WindowsWorkload.EP.AMD.VitisAI.Framework.1.8 was 1.8.80.0. The earlier lab used public ORT 1.32.0 and GenAI 0.20.0. Registering the Windows EP on the vision graph previously failed during initialization. That path does not reproduce the supported OGA workflow. The exact internal cause of its missing node argument remains unknown. Searches of public issues and AMD forums yielded no verified fix for that exact combination.
- Downloaded the [AMD 1.9 MSI archive](https://download.amd.com/opendownload/RyzenAI/1.9.0/ryzen-ai-1.9.0-msi.zip). Verified the MSI Authenticode signature and inspected its administrative sequence before extracting an administrative image locally. No registered SDK installation or global environment change. The bundled uv managed Python venv launcher was blocked by Application Control (4551). Protections remained enabled. A clean directory with the existing signed CPython 3.12.10 embedded runtime and isolated import path worked.
- The [OGA guide](https://ryzenai.docs.amd.com/en/main/hybrid_oga.html) mentions both 0.18 and 0.14. Used the shipped 1.9 wheels as the version authority. The isolated subset has onnxruntime-vitisai 1.30.0, onnxruntime-genai-directml-ryzenai 0.18.0, onnxruntime-providers-ryzenai 1.9.0, ryzenai-dynamic-dispatch and bins 1.9.0, numpy 2.5.3, Pillow 13 and psutil 7.2.2. SDK deployment includes onnxruntime-genai, onnxruntime, providers_ryzenai, providers_vitisai, DirectML, ryzen_mm, dyn_bins, dyn_dispatch_core and vitis-ai-runtime DLLs. Only child processes receive this search path. The example uses PIL and OGA. Training and compiler dependencies from the full installer are not required here.
- Verified LFS SHA-256 for downloaded Qwen graphs, external data and tokenizer and checked Gemma file sizes and LFS SHA-256 against its pinned listing. The isolated ONNX 1.22 reader checks external offsets and lengths without loading tensor data. Qwen has 2 embedding, 653 text and 396 vision external tensor references. The example used original RGB 640 × 320 input, packaged smart resize, 16 px patches, merge factor 2 and its chat template. No custom patch conversion. The stock example returned Meadow $18. The same script returned that answer for Gemma at context 4096.
- Qwen contains plain ONNX and com.microsoft operators. Gemma ships a decoder wrapper, external compiled state, transaction binaries, a RyzenAI provider stanza and an NPU token backend. The explicit Qwen experiment borrowed provider settings only. It cannot supply missing compiled artifacts. No proof that every possible conversion would fail. A supported AMD-exported decoder with verified placement is the remaining dependency for this Qwen path. Gemma emitted chunk attention warnings and selected its legacy chunked path.

## Paired observations

[Paired CSV](rai-pairs.csv). Same synthetic PNG and request, “Which offer is least expensive? Give only name and price.” Greedy or temperature zero, limit 16, context 4096. Two calls on the first instance, then one after reload. Model construction (server readiness for FLM) is distinct from inference. First instance is process cold, OS file caches uncontrolled. No hardware reset. Numbers are individual observations in ms. Reload reuses the SDK process, FLM starts another server. CPU time is aggregate process time across threads for the warm request. RSS is working set at its end. Counter peak covers the whole series.

| Backend | Load / reload | First / warm answer | Warm preprocessing | Warm TTFT | Decode tok/s | CPU ms | RSS MiB | Peak compute | Correct |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen stock | 7736 / 5277 | 6776 / 6226 | 54 | 5680 | 10.99 | 36438 | 4062 | unknown | 3/3 |
| Qwen explicit | 6806 / 4849 | 7448 / 6528 | 59 | 6027 | 11.98 | 35734 | 5352 | 0% sampled | 3/3 |
| Gemma | 5488 / 4312 | 6809 / 5245 | 169 | 4944 | 16.59 | 23828 | 4421 | 38.5% | 3/3 |
| FLM Qwen3.5 4B | 8900 / 5037 | 2245 / 2107 | unknown | 1534* | 14.56 | 4906 | 4473 | 92.03% | 0/3 |

*FLM supplies combined prefill/TTFT, excluding client work. SDK TTFT spans input opening through first token. SDK preprocessing includes prompt rendering and the processor call. SDK set_inputs includes multiple graphs. The matching compute adapter for Gemma and FLM, provider trace and configured NPU token backend are complementary evidence. Windows GPU Engine counters include accelerators. Maxima are sampled and can miss brief loads. No independent power or iGPU-only comparison. FLM chose Lighthouse $64 on this short prompt. On the separate live bitmap, with an evidence-reading instruction and 96-token allowance, it answered correctly. Neither result estimates general accuracy.

[Separate ORT profiling run](rai-profiles.csv). First vision / first embedding / first decoder (prompt evaluation) in ms: stock 1876 / 51 / 5598, explicit 1524 / 31 / 4027, Gemma 3310 / 43 / 4072. Each later decoder invocation had median 126, 90 and 47 ms respectively. Profiling adds overhead. Do not combine these times with the other series. Counted provider-attributed node events including repeated tokens. Qwen stock and explicit had 5096 CPU decoder events each. Gemma had 1069 RyzenAILight and 410 CPU. Both vision and embedding graphs used CPU exclusively in these traces. This provides no evidence of an NPU vision encoder. VitisAI, RyzenAILight and FLM are distinct paths.

## Replay on the prepared machine

Close the app. Run in PowerShell from the project root. With the existing SDK image and models there is no need to run setup. For reconstruction use the archive above, extract the signed MSI's administrative image under .local/rai/image, and place the two pinned model directories in .local/amd and .local/rai/gemma. Prepare-RaiLab.ps1 assembles the isolated interpreter and experimental copy from those assets. This helper was syntax checked. The individual setup steps were exercised on this machine. A clean second-machine install was not tested.

```powershell
$root=(Resolve-Path .local/rai).Path
$sdk="$root\image\PFiles64\RyzenAI\1.9.0"
$py="$root\py\python.exe"
$env:RYZEN_AI_INSTALLATION_PATH=$sdk
$env:Path="$sdk\deployment;$env:Path"
& $py "$sdk\LLM\example\vlm\vlm_run.py" -m .local/amd -i .local/prices.png -p "Which offer is least expensive? Give only name and price." --max_tokens 16 --show_prompt
& $py src/graph_audit.py
foreach ($name in 'stock','explicit','gemma','flm') { .\Measure-Vision.ps1 -Name $name }
foreach ($name in 'stock','explicit','gemma') { & $py src/rai_worker.py $name --profile }
```

Use a dedicated shell so its temporary search path ends with it. src/rai_report.py regenerates the tracked CSV files from local synthetic runs. The UI bridge uses an isolated one-request process, pipes the PNG and question in memory and invalidates late replies. Its startup and shutdown overhead is included in the live traces. Avoid sensitive windows. No model or SDK asset belongs in Git.
