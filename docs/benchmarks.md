# Measurements · 2026-12-17

Local HP, AC power, other applications running. Smoke tests on synthetic speech. No recordings from the physical microphone. Timings use monotonic clocks in milliseconds. Samples are too small for production accuracy or percentile claims.

## Real Explorer replay

Run `.local\py\python.exe -X utf8 src\demo.py` after test setup. Local Piper Irina synthesizes Russian. A timed input stub supplies PCM to the application callback. Test code calls the F8 handler, redirects Downloads to a new temporary directory and runs real Explorer. The model and voice are loaded before timing. The last row includes the level indicator and PDF label normalization.

| Run | Panel visible | First text | Sorted list | Folder verified | Release | Second PDF prompt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 35 | 529 | 2032 | 2354 | 5309 | 5378 |
| 2 | 37 | 849 | 1902 | 2111 | 5366 | 5413 |
| 3 | 40 | 850 | 1896 | 2110 | 5285 | 5317 |
| 4 | 20 | 768 | 1572 | 2172 | 5192 | 5227 |

All four selected the second file and cancelled without opening it. Release was scheduled about 60 ms after the synthesized clip ended. The sorted preview appeared roughly 3.2–3.6 s before clip end. Acoustic speech offset was not annotated. Prompt appeared 32–69 ms after release. Visibility measures widget state, excluding display scan-out and physical input. Under 100 ms met in replay. Under 300 ms for text missed. Changing the decoder chunk to six frames sometimes helped, with considerable phrase variation.

## Other checks

- `src/check.py` passed seven Russian command fixtures in the final run. Includes silence, stale callback rejection, interruption, correction on a new press, changed directory, simulated confirmation and transcript-only isolation. Model load 532 ms in that run with warm filesystem. Esc handler to hidden UI 1.29 ms. Device shutdown and physical Esc latency unknown.
- `src/windows_check.py` verified a temporary Explorer folder in 697 ms. Maximize, restore and minimize on an owned test window took 25, 19 and 44 ms. Does not benchmark other applications.
- `src/languages.py` observed 5/5 English SAPI commands and 1/2 Polish eSpeak commands in one run. Polish calculator had an unknown token. `src/fixtures.py` is a noisier eSpeak diagnostic. Early unrestricted Russian recognition confused downloads with loads. Command grammar improved these examples. No representative WER or mixed-language score.
- With Russian loaded, 20 s tray sample after 5 s settling, one process, 228.7 MiB working set, 580.2 MiB private committed memory, 0.015625 CPU seconds (~0.08% of one logical core). No TCP connection at the sampled instant. Second invocation exited. AC power, discharge rate zero, no meaningful wattage measurement. Sample preceded the meter UI change.

## Local model probe

Synthetic classification prompt in `src/accelerator.py` and `Compare.ps1`. No personal data. One first request and three repeated requests per backend, context 2048. Second comparison below. CLI reports first token time, excluding server startup. LM Studio load 3.74 s off, 4.77 s max. FLM uses a temporary loopback endpoint with default performance mode. Both servers unloaded their test models.

| Runtime | First TTFT ms | Following TTFT ms | Output |
| --- | ---: | --- | --- |
| LM Studio Qwen3 4B Q4_K_M, off | 1576 | 93, 95, 101 | downloads |
| Same GGUF, max offload | 763 | 195, 195, 204 | downloads |
| FastFlowLM 1.0.13 Qwen3 IT 4B NPU2 | 1073 | 1253, 1013, 967 | downloads |

Expected second_pdf. All three missed the correction. FLM logged NPU lock/release. During the repeat comparison Windows GPU Engine counters attributed peak sampled compute of 87.9% to flm and 55.5% to llama-server on distinct adapter identifiers. This supports accelerator activity. It does not isolate operator placement, copy costs or per-request utilization. FLM and LM Studio use different formats, templates (40 vs 63 prompt tokens), caching and kernels. Short repeated prompts favor cache reuse. Do not rank devices from this test or extrapolate to ASR. Keep the LLM out of command authorization.

## Device preflight

The default WASAPI endpoint accepted a stopped mono 16 kHz int16 input stream with shared conversion and a 640-frame block. PortAudio reported 80 ms latency while stopped. The stream was closed without starting it. Actual signal, OS indicator, microphone delay and owner speech remain untested. The runtime starts capture only for an active push-to-talk session.

## Computer Use milestone · 2026-12-17

All tests use synthetic signals and disposable application windows. The owner was absent. No physical microphone or key timings. Reproduce from the repository root with .local/py/python.exe -X utf8 followed by the named script. These small, development-time examples are subject to prompt tuning and selection bias.

### Agent loop

A separate Qt application rearranges screen controls each run. Its names are absent from the controller and planner. src/agent_check.py sends three goals through the same planner, checks exact approved sequences and reads UIA state. The 4B run passed 3/3. With the model already loaded the semantic button task took 3492 ms, the two English steps 4764 ms and the two Russian steps 4805 ms. Qwen3.5 0.8B passed 2/3 and missed the Russian goal. Early variants issued extra actions and confused numeric IDs. Explicit decomposition and exact unique name selection improved these cases. There is no held-out app accuracy estimate.

src/live_check.py used synthetic Russian speech, live Vosk partials, Whisper, the overlay, the real child process and automatic approval in that process alone. A final run showed first text at 0.88 s, revised speech at 4.69 s, first proposal at 9.19 s, first observed change at 9.42 s and the correct final toggle at 11.13 s from simulated key down. This includes model startup. It misses the latency goals. src/safety_check.py rejected a stale target, refusal and cancellation. The older regression in src/check.py also passed.

### Visual inference

| Experiment | Observation | Boundary |
| --- | --- | --- |
| FastFlowLM 4B, bitmap prices | Meadow $18, correct twice, 4008 and 4039 ms | Includes snapshots, PNG, inference and verification, excludes model launch |
| FastFlowLM 4B, bitmap error | E403 and access denied twice, 7058 and 6766 ms | Explanation truncated at token budget, HTTP interpretation speculative |
| FastFlowLM 0.8B | ~1 s, correct error, wrong price twice | Faster but less dependable here |
| AMD ORT CPU vision encoder | 2646, 2650, 2706 ms, 200 × 2560 finite output | Six threads, 640 × 320 RGB, src/amd_check.py |
| AMD ONNX Runtime GenAI CPU | Meadow $18, 6043 ms load, 6843 ms first token, 7494 ms total generation | src/amd_full.py, excludes preprocessing and model load from generation |
| Sico 4B CPU bfloat16 | (500,792) inside Sales report, 34.88 s generation | src/sico_check.py, custom prompt, one image |
| Deixis 0.8B CPU bfloat16 | (500,842) inside same button, 8.18 s | src/ground.py --test, includes model setup, excludes imports |
| Deixis on live window | Point inside Preferences, (500,721). On inaccessible price bitmap, (233,486) marked Meadow after image approval | src/point_check.py and --fallback, no coordinate clicks |

The direct image question initially yielded a wrong price with 4B. Evidence extraction before answering improved the window test. See VisionBench.ps1 for per-process Windows GPU Engine sampling. During 4B screenshot inference, peak sampled compute for the FLM PID was 96.32%, working set 4461–4540 MiB and reported combined prefill/TTFT 1.52–1.74 s. FLM logged an NPU lock and image ingestion on a synthetic diagnostic run. Counter peak is not mean utilization or proof that every operator runs on NPU. No independent FLM image-encoder time or pure prefill trace. No direct comparison with GPU-only vision or battery measurement.

The installed Windows VitisAI framework 1.8.80.0 registered an AMD device in ORT 1.32.0. The official 1.9 AMD vision graph failed in provider initialization with a missing node argument, both normally and with disabled optimization and fixed dimensions. The isolated test process terminated. Do not select this provider in production. No inference speed is attributed to that failed path. The functioning FLM and official AMD graphs are different models and runtimes.

### Free speech

src/open_speech.py compared synthetic Russian clips generated by Piper. Unrestricted Vosk took 636–771 ms for whole-clip decode. It accurately rendered the three monolingual examples but changed Bluetooth and Pixel Buds into unrelated Russian words. Faster Whisper base CPU int8 took 539–670 ms with the model already loaded. It preserved both product names, while sometimes changing an imperative into a first-person verb. These are batch times rather than time to first partial. The app combines a Vosk stream with a Whisper final pass. Live correction, accent robustness and mixed-language error rates require user recordings with consent.
