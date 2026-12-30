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

## First useful action · 2026-12-17

Goal: open preferences, then enable sound effects. Same 3796 ms synthesized Russian PCM replay, separate randomized Qt window, genuine Windows UIA calls and local Qwen3.5 4B. Model residency and speech processing changed across builds. The dependency installations and Vosk model were already present. No physical microphone, person or F8 hardware was timed. [Individual samples](speed-samples.csv) give milliseconds from the simulated press. Timings below are medians of per-run differences relative to local capture completion. The clip has trailing silence. This is not a measurement from the last audible phoneme.

| Configuration | Passed | First approval offered | First observed UI change | Both steps complete |
| --- | ---: | ---: | ---: | ---: |
| 194cc0a, FLM reloaded per command | 3/3 | 5545 ms | 5770 ms | 7366 ms |
| Intermediate, resident models and previous planner | 3/3 | 3617 ms | 3850 ms | 5486 ms |
| 3cb85ec, first cold request | 1/1 | 3647 ms | 3861 ms | 7012 ms |
| 3cb85ec, subsequent warm requests | 4/4 | 1056 ms | 1238 ms | 4312 ms |

The target is the first verified change, not the partial transcript or a speculative guess. Test code clicks approval immediately only for its own fixture. Production waits for a human. The first action exposes the preferences and the second changes the requested toggle. Acceptance also requires the exact two labels and no other checked option. Warm first-change times were 1187, 2231, 1278 and 1198 ms. The median fell by 78.5% vs the original build. From press, including the utterance, the median fell from 9607 to 5055 ms. Small repeated samples on a single task do not establish p95 or general application speed. The intermediate series changes more than model loading, including the FLM prefix cache budget. Do not assign causal percentages to individual optimizations.

The first candidate now overlaps the utterance and the final Whisper pass. It must survive independent final-text and UI validation. Rejected experiment: one request proposed both the first control and follow-up steps using screen data. It selected a wrong second control in one of three warm trials. The shipped path defers decomposition to a separate speech-only call after the first observed change. This preserves first-action speed while leaving additional latency later. The 3 independent semantic fixture tasks passed. Regression cases cover altered drafts, changed snapshots, stale approvals and cancellation.

A different 3320 ms rendering produced a recognition disagreement. The previous build proposed an irrelevant visual fallback in 3/3 trials. The new agreement check produced the right sequence in 2/2 runs, with first changes at 2774 and 2807 ms. The extra full-clip greedy pass costs time and cannot guarantee correct speech. A provisional build before adding this check is listed separately as early-build-warm. No failures from the difficult clip are counted as successful fast actions.

### Residency cost and reproduction

Tray prewarm took 7422 ms on one run with no microphone or window capture. Host working set was 220 MiB before, 352 MiB while warm plus 4402 MiB for FLM and 260 MiB after eviction. The two processes together consumed 0.125 CPU seconds over a ten-second polling test. This is not a battery or device-power measurement. src/warm_check.py shortens the production 90-second timer to 12 seconds and observed eviction at 12.5 seconds.

Run src/speed_check.py 5 with the embedded interpreter. The first request starts cold and four reuse the same process. Use --prime for explicit warm-up or --hard for the second cached recording. The baseline uses --baseline with a local copy of src at 194cc0a in .local/baseline and its speech.py root adjusted for the extra directory depth. The PCM clips stay outside Git. New Piper renders can differ. The exact primary clip SHA-256 was 3a4a83f6757e6f9d9f6fe72808886f856d379494dff4fb33ca4d001ae4a4a5c5. The difficult clip SHA-256 was 97e8c555d01214c015f9121af69351cddd8b4bd0bbfb0187ed6300fa5d84cb6e.

## Speech overlap and the 500 ms target

### Paired CPU recognition

[Raw transcripts and times](asr-samples.csv) cover 18 Russian Piper and five English SAPI utterances. The first four IDs are renditions of the same Russian settings and sound effects request. Each pair uses the same PCM with Whisper base int8, five CPU threads and beam size two, full window first. Model construction, capture, Vosk, optional greedy retry and planning are excluded. The short encoder window removes only padding and retains at least a second of it. There is no change to the real audio, language or beam width.

| Encoder | Median decode | Exact utterances | Word errors / 138 words |
| --- | ---: | ---: | ---: |
| Fixed 30 s | 520 ms | 12/23 | 22 (15.9%) |
| 6 s through 5 s of speech, 8 s through 7 s | 132 ms | 16/23 | 12 (8.7%) |

Count Unicode word tokens after case folding and mapping ё to е. Word errors are summed per-utterance Levenshtein distances. All previously exact phrases remained exact. Seven still had errors, including the Bluetooth example. These synthetic clips informed window selection. This is a tuning set with repeated phrases, fixed test order and no microphone noise. It cannot establish accuracy parity on new speakers. Polish and clips over seven seconds retain the original window.

### Timed UI runs

[Per-run timings](navigation-samples.csv) use the randomized external Qt window, local Qwen3.5 4B through FLM, and real-time PCM replay. The clock starts at simulated press. The first change is the UIA observation after invoking Preferences. The harness independently checks the page label and exact final toggle. It approves only in its own foreground process. The delay column adds simulated reaction time to each approval. Real clicks can take longer. The last signal estimate uses the end of the last 20 ms PCM block with 16-bit RMS above 100. Subtract trailing quiet time from capture completion to estimate speech end. The main clip has 376 ms of trailing quiet. Frame scheduling and polling add uncertainty. Negative offsets mean early execution. No physical F8 or microphone timing is included.

| Main clip, warm models | Successful tasks | First verified change vs capture end | First verified change vs last signal |
| --- | ---: | ---: | ---: |
| 3cb85ec | 4/4 | +1238 ms | +1614 ms |
| Short encoder and early review off | 2/2 | +1003 ms | +1379 ms |
| 5c8510e with early review | 5/5 | −205 ms | +171 ms |

Median values. Warm-up took 7015 ms before the final series. The five first changes were 271, 208, 171, 103 and 84 ms after estimated signal end. Median time from simulated press to first partial was 553 ms, review 3444 ms, verified navigation 3619 ms. Completing both actions took a median 3451 ms after capture. The 500 ms target applies to the first useful action after speech. The streaming text still misses the 300 ms goal.

The longer recording adds a polite ending, reaching 5108 ms. With the original long encoder, Whisper changed the opening verb from an imperative to first person. One run stopped after navigation and one waited for the full text and completed. With the 8 s window both recognizers agreed on the final clause and four of four completed, but median first change was still 922 ms after signal end. Prefix probes showed that later audio could resolve the disagreement. The final implementation allows two more checks during capture, up to four total, with the same exact clause requirement. Intermediate runs are labeled extended-original and extended-8s in the CSV.

The final matrix passed all 13 task checks. Ten of twelve positive trials met 500 ms after estimated signal end. These repeated clips do not estimate a general success rate.

- Extended phrase, three trials. Verified navigation preceded estimated speech end by 949, 964 and 948 ms. All three selected the requested toggle only after final recognition.
- Main clip with 300 ms simulated approval delay. The first changes took 409 and 437 ms after estimated signal end.
- Difficult rendering and night theme. Both succeeded but took 665 and 2212 ms respectively. The theme draft used a different word ending for settings. The exact clause check prevented reuse.
- Appended spoken cancellation. Navigation had already occurred. No toggle was approved or changed. The capture marker reflects interruption, so the signal offset is omitted. Separate stale approval, physical cancellation simulation, classic mode regression and three semantic UI tests passed.

For reproduction close the tray application, use the repository root and leave the test windows in the foreground. With the installed offline assets the following commands generate missing default, difficult, extended and alternate clips, then run the matrix. Two extra historical renderings (clip0 and clip1) are optional local files. Piper synthesis and the installed SAPI voice can vary. Each benchmark process primes separately.

```powershell
.local\py\python.exe -X utf8 src\speed_check.py 1 --prime --hard
.local\py\python.exe -X utf8 src\speed_check.py 1 --prime --long
.local\py\python.exe -X utf8 src\asr_speed.py
.local\py\python.exe -X utf8 src\speed_check.py 2 --prime --no-early
.local\py\python.exe -X utf8 src\speed_check.py 5 --prime --matrix
```

### Cross-application replays

See [transfer measurements](transfer.md) for paired Windows dialog, WPF and WinForms results. The previous Qt timing alone does not predict performance on new controls.

### Focus and cancellation

See [stability results](stability.md) for foreground handle traces, repeated commands after interruption, explicit unload and separate input versus non-interactive desktop results.

### Repeated timing and negation

See [seven paired passes](latency.md) for all 112 scenarios, two veto series, a separate earlier-release check and the offline Whisper comparison.
