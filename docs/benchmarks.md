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
