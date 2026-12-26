# Imperio 0.1 Alpha

This document covers the preserved Alpha launcher only. The separate [Next prototype](next.md) has its own activation and execution rules.

[Current streaming policies and measurements](streaming.md) supersede earlier review and decoder defaults below.

[Hands-on check](hands-on.md) · [Home](alpha/home.png) · [Keys](alpha/keys.png) · [Speech](alpha/audio.png) · [Models](alpha/models.png) · [Policy](alpha/behavior.png) · [Diagnostics](alpha/diagnostics.png) · [Overlay](alpha/overlay.png) · [Approval](alpha/review.png)

## Product boundary

Use Imperio.lnk or Run.cmd. Launching again signals the running instance. Closing the dashboard leaves the assistant in the tray. Exit releases the models. Nothing is installed at Windows startup. No microphone input, screen snapshots or UIA polling are needed to load models. Microphone readiness means a discovered WASAPI endpoint. It does not assert permission, signal quality or successful opening.

Live is the only normal path. Free-form planning, exact fast paths, reviewed system commands, local answering and visual questions share push-to-talk. Known OS operations reuse fixed capabilities from actions.py and require an action-specific confirmation. No speech is interpolated into a shell. Location requests can return a relative position from a unique UIA box. Image-based coordinates never authorize dispatch. The approval-first agent, original image and pointing modes, quick commands, standalone AMD modes and transcription remain under Diagnostics for the current run. Those historical modes retain different capabilities. Return to Assistant before testing the unified policy.

Balanced allows only the previously verified exact, corroborated tabs and vertical scrolling. Only supported tab selection may act early in Live. The earlier review-every-action setting has been replaced by direct operation during a hold. Observation while speaking can be turned off. This postpones the observer until release and disables early dispatch. During task execution observation and postcondition checks remain mandatory. Turning off screenshots also blocks the automatic visual answer and diagnostic image paths. Pixel monitoring is separately opt-in. The replacement press can reuse bounded same-window context. Esc discards it. No rollback of an already delivered action is promised.

## Configuration and hardware

Preferences are immutable typed values, checked against installed artifacts, persisted as a version-specific alpha entry under .local/preferences.ini. Supported old language, prewarm, standby, placement, visual and early settings migrate. Old mode selection does not override Live. A legacy transcript-only preference starts paused. Damaged settings fall back to recommendations with a warning and a pause. Recommended populates the form. Apply commits the selection. Model changes release incompatible weights, load an ASR instance and probe local inference before persistence. Errors restore the previous choice. A wrong answer to the visual sample is distinguished from failure to load. Reverting to a previously warm model can take seconds.

- Recommended for this 24 GB HP: Russian Vosk small 0.22, Whisper Base INT8 CPU with five threads, FastFlowLM 1.0.13 Qwen3.5 4B with 4096 tokens, shared planning and vision, startup prewarm, five-minute standby and Balanced. Existing 90-second standby is preserved. Residency can instead be set to stay loaded until explicit unload, pause or exit.
- Vosk is selected together with language. English and Polish have separate local weights. Whisper Small is the larger alternative. CPU is the tested speech device. No unsupported GPU or NPU switch is advertised. Hardware names are labels from Windows or the runtime.
- Installed FLM Qwen3.5 0.8B, 4B and 9B have text and vision weights. The local store also contains Qwen3 IT 4B and Gemma 4 IT 12B. The latter two are excluded from the combined profile pending validation. The planning runtime is fixed to FLM. AMD SDK Gemma 4 E2B and Qwen3-VL 4B are optional visual backends in Live, isolated from the main Python environment. They load on request. The SDK graph evidence in [AMD measurements](rai.md) showed mixed NPU/CPU decoder execution for Gemma and CPU for Qwen3-VL. No new graph placement claim is made. The FLM process reports an NPU lock. This does not quantify utilization or prove every operation is on the accelerator.
- The memory display sums resident working sets of Imperio and its current FLM child. Shared pages may count twice. Short-lived SDK subprocesses, other apps and total system usage are outside this metric.

## Input and privacy

[Raw Input](https://learn.microsoft.com/en-us/windows/win32/inputdev/about-raw-input) preserves make/break. Press repeats are suppressed for activation. A watchdog checks released keys. Power notifications invalidate recording and pending work. Toggle starts on the first press and ends capture on the second. There is a 30-second capture cap. Esc is permanent. A second cancel key is optional. Single ordinary text keys, Windows shortcuts, F12 and some system combinations are excluded. [RegisterHotKey](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-registerhotkey) is optional and disabled by default. Windows can reject a reservation. The app does not install a keyboard hook or rewrite device mappings. Without reservation, keys also reach the focused program. Pressing F8 in Settings does not run a task.

Copilot uses an explicit F23 or Win+Shift+F23 press/release test before selection. The existing PowerToys configuration disables Win+C and Left Win+Left Shift+F23. Wispr Flow and PowerToys were running. No remap or change to calculator shortcuts was made. Check the physical keyboard on this machine. Future signed packaging can declare the [Microsoft Copilot hardware key provider](https://learn.microsoft.com/en-us/windows/apps/develop/windows-integration/microsoft-copilot-key-provider). Shell activation and hold detection are distinct. No provider registration is installed.

The input inventory uses WASAPI. Device-change notifications schedule a rescan outside capture. Manual refresh is available. If a selected endpoint disappears or its name is duplicated, recording fails closed. Check the system default again after changing audio routing. The speech test has no controller and does not save PCM. Diagnostics are off by default. When enabled the last request may display sensitive text locally. Turning diagnostics off clears that view. The optional clipboard export contains only allowlisted model identifiers, counts, timing offsets, status and event names. No automatic clipboard write, file history, window title, PID, user text, audio or pixels are exported. Windows clipboard history is outside the application.

## Release measurements

Observed on this laptop with display scale 150%. The 900 × 664 logical window rendered at 1350 × 996. Screenshots are actual Qt widget captures. Speech, diagnostic and review examples use synthetic data.

- One fresh application process reported Vosk ready at 1554 ms and all primary models ready at 8449 ms. A second prime took 1056 ms. These offsets start at Python entry, exclude interpreter startup and do not imply a cold OS file cache. Earlier full starts took up to 12589 ms.
- The ten-second tray sample reported 948 MiB and 4398 MiB RSS, with 0.5% and 0.0% CPU respectively on a one-core scale. No active microphone session. One WASAPI input was enumerated with a system default.
- Sequential standalone FLM loads took 3.51 / 9.78 / 24.10 s for 0.8B / 4B / 9B. Working sets after the image query were 1629 / 4448 / 8957 MiB. All returned OK on text. With a 20-token image answer budget the smallest answer was truncated, 4B misread a price and 9B got Meadow $18. This is one sample, not a model ranking.
- Settings checks switched through 0.8B with 2048 tokens and Whisper Small, 4B with Base, SDK Gemma, SDK Qwen3-VL and back to the shared configuration. Each read the generated code 527. SDK checks took 22.6 and 13.5 s respectively. Failure injection restored the previous profile.
- In the inert Russian test Vosk recognized the calculator request and Base mistranscribed it. The controller was never called. Treat mixed technical vocabulary, short utterances, negation and noisy speech as open quality risks.
- Initial sampling found an external FLM connection and the runtime printed a release notice. The launcher now sets FLM_DISABLE_UPDATE_CHECK for the child and restricts proxy-aware traffic to loopback. A repeat through startup, text and generated image inference sampled the app and FLM 493 times, with zero observed remote TCP endpoints or nonlocal listeners. Idle inspection also found zero external connections. Sampling is not a firewall or an air-gap guarantee. Physical networking was left unchanged.
- The post-integration journey subset passed Russian free-form control, mid-sentence replacement, a changing image question and same-window interruption. The three action cases used scripted reviews. The image needed none. A separate native tab trial required review before dispatch. The calculator trial exercised rejection and approval against a mocked launch. Manual approvals and real microphone tests are outstanding.
- The B/U/N/R regression subset passed English and Russian self-corrections, negation and late cancellation. In the last case the first tab had already changed. No second tab opened. The launcher opened a single dashboard on two successive launches. UI Automation confirmed readiness, F8 and microphone off after migration.

## Reproduce

Run the scripts separately with the tray app closed. Use the local embedded Python with UTF-8. Never feed personal recordings to test fixtures. The model tests are sequential.

```powershell
.local\py\python.exe -X utf8 src/alpha_check.py --models
.local\py\python.exe -X utf8 src/alpha_live_check.py
.local\py\python.exe -X utf8 src/ready_check.py
.local\py\python.exe -X utf8 src/offline_check.py
.local\py\python.exe -X utf8 src/surface_check.py
.local\py\python.exe -X utf8 src/journey_check.py lab revise image follow
```

## First hands-on follow-up

Reproduced the reported failure in a disposable Chrome window. The synthetic request “Открой новую вкладку” reached review 5223 ms after capture ended. The exact-name wait cost about three seconds. Vosk and Whisper used different adjective endings and the available control was in English. A Win32 mouse press caused a foreground mismatch and cancellation. A Qt programmatic button click had missed this failure.

The overlay now uses WS_EX_NOACTIVATE and handles WM_MOUSEACTIVATE. Actual focus changes still cancel. The generic planner no longer waits for a literal label before reasoning. A separate reviewed tab creation operation requires a unique Invoke button outside document content, a sibling strip with one selected tab and a fresh snapshot. Completion requires the old tab identities plus exactly one new selected identity. This does not grant early creation, infer screen permissions or issue shortcuts. Incomplete trees, other languages, a missing strip or a changing page can still prevent review.

This historical tab approval test has since moved to a checkbox in src/browser_review_check.py. Run with the tray app closed. It uses synthesized speech and a Windows mouse event on the fixture overlay. Leave the mouse alone during the test. The final pass measured 639 ms from capture end to review on first use and 375, 318, 302 ms warmed. From mouse down to verified tab creation the values were 562, 351, 310, 321 ms respectively. All four selected one new tab and kept Chrome focused. Esc left two original tabs. An earlier four-run set passed as well. A separate --extended run with an explicit browser name used general planning and took 1944 ms to review and 363 ms from press to verification. These are scripted approvals in fresh profiles, not owner microphone or daily profile measurements.

src/alpha_speech_check.py compares 12 synthetic Russian commands. With beam size 2, Base matched 7 normalized strings with 113.5 ms median decode and Small matched 9 with 304.5 ms median. Small missed the correction in one test. A general desktop prompt reduced Base matches to 4. No default decoder or prompt change was made.
