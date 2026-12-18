# Active-session prototype · 18 December 2026

See [the unified Live milestone](journeys.md) for the current planning, vision and handoff behavior. Earlier measurements below describe the preceding implementation.

[Trace viewer](live-timeline.html) · [Event data](live-events.csv) · [Outcomes and transcripts](live-results.json) · [Prior-art review](realtime-research.md) · [AMD](rai.md)

This report describes the original native-tab experiment. See [desktop extensions](desktop.md) for the current browser, scrolling and approval policy.

## Try it locally

1. Open Run.cmd. Right-click the tray icon. Choose Russian, **Live · local assistant**, and **Warm up AI**. Wait for Ready. Leave **Review navigation while speaking** checked.
2. Start a disposable window from the repository root in PowerShell.

```powershell
powershell.exe -NoProfile -STA -File .\src\LiveWindow.ps1 -Russian
```

3. With the window active, hold F8, say “Открой календарь и затем открой архив, хотя нет, лучше открой журнал” and release. Look for Calendar followed by Journal in Russian. Do not manually switch windows during the command. Esc cancels pending effects. A new press replaces the request. Switch back to **AI · control active window** for the original per-effect approval mode.
4. For the long English example select English, start `powershell.exe -NoProfile -STA -File .\src\TransferWindow.ps1 tabs`, and say “Open calendar and then open map and then open notes and then open home”. The initial selection must be Home. This fixture randomizes order.
5. For a picture choose **AI · ask about window image**, **AMD Gemma** or **AMD Qwen3-VL** and start `.local\py\python.exe src\vision_check.py --window --price`. Ask which offer is cheapest. The SDK workers start on demand. Use a neutral test window and avoid confidential material.

## Execution and risk

Live is opt-in. The target stays bound to its HWND and process. A worker samples the UIA control view on a separate COM apartment. A change replaces a single state slot and increments the UI generation. The delay between traversals backs off from 55 to 320 ms plus provider time. Unchanged samples never trigger a model call. No recording or observation continues after the request ends. A pending review remains active until approval, expiry or cancellation.

Vosk revisions update intent. A separate bounded Whisper preview verifies a complete navigation prefix, with one request in flight and no historical audio queue for previews. A later clause can reuse identical spoken evidence. A subsequent action needs a connector before early execution. Final text uses the regular beam pass and an independent streaming result. The listener remains active while steps execute. A late cancellation stops future work and leaves completed navigation in place. A single positive replacement after a correction marker can redirect the plan. Both final passes must agree on the replacement. Ambiguous ellipsis, multiple replacements or explicit prohibitions stop planning. The model never grants authority. A menu selection, screenshot or page string cannot start an action.

In the original benchmark, automatic effects were restricted to selection of an exact normalized unique tab with a supported selection pattern, matching native child class and PID, active root, complete enabled peer group, one known current selection, and matching Win32 tab count and index. Fresh UIA state, speech revision and focus are checked before dispatch. The same native control and its selected state must be observable afterward. This reduces risk but an application can attach side effects to a real tab. Only use Live with trusted applications. Non-native or inferred proposals need explicit confirmation. Live handles up to four tab steps or a reviewed final effect. The default agent can handle longer reviewed plans within its existing four-step limit. Scrolling, automatic menus, cross-window execution and automatic coordinate clicks are outside this policy.

In picture modes, a 32 × 18 luminance grid detects visual changes even when accessibility labels do not change. The full window is captured locally with PrintWindow. Grid sampling does not reduce capture cost. Fresh tree and byte equality plus generation are required before showing the answer. A stale response can retry once. These modes answer after speech, without continuously sending video to a neural network.

## Measurements

Synthetic SAPI English and Piper Russian PCM were replayed at wall speed through the real Qt, ASR and controller path. The Windows processes were disposable. There were no scripted approval clicks in these live trials. All offsets are milliseconds from session construction. Signal end estimates the last 20 ms block above RMS 100. Capture end includes trailing quiet. Traces are recorded only with fixture audio. Time to a user reading the result, physical microphone, hardware F8 and Copilot are outside these tests.

| Case | Observed outcome |
|---|---|
| A · continuous | Calendar 1751, Map 2770, Notes 3711, signal end 3831, capture end 4636, Home 4977. Three verified selections during speech. |
| B · correction | Calendar 1613, Notes 4780. The proposed Map step never executed. |
| U · Russian correction | Calendar 2208, Journal 5865. Archive was skipped. The two decoders agreed on the replacement despite a word error in the discarded segment. |
| C · dynamic | The UIA view changed from 15 to 16 elements at 3389. News became selected at 3643 without a second press. |
| D · unfamiliar | A new randomized WinForms window exposed Music among unrelated tabs. The verbal request “Switch to the music tab” selected it at 2108. This tests a new app inside a known UI family. |
| E · visual | FLM read Meadow $18 from a bitmap, with inference from 4775 to 7841. |
| X · visual change | Inference began at 4781. The grid changed at 5991 while the tree retained seven items. The first reply was discarded at 8130. A fresh request returned Harbor $12 at 11419. |
| G / Q · SDK visual | Both returned Meadow $18 via the real overlay. The cold subprocess intervals were 21016 ms for Gemma and 26694 ms for stock Qwen. |
| N / R · vetoes | No movement on a leading prohibition. A late cancel left Calendar selected and no Map action was issued. |

Development failures included a trace hook clearing the audio prefix, a synchronous preview delaying action until after speech, and one late cancellation reaching a second tab before the veto. Preview work now runs independently and a subsequent standalone step waits for final agreement. In one earlier replay Vosk heard “know” for “no” and the agent declined to resolve the replacement. A separate “actually” command passed. Two later fixture reads returned no selected tab immediately after UIA reported success. The runtime now cross-checks the native count and selected index. The test requires two consecutive independent selection reads. The earlier failed reads cannot establish why the provider returned incomplete data. Results above and in the viewer are sample observations, not a population success rate.

The visual SDK trials used the same image question path in a separate process group. The optional backends have substantial startup time. The FLM picture trial uses a richer prompt and different window pixels from the short [paired benchmark](rai.md). Their accuracy cannot be compared across those two protocols.

## Reproduce

Close the app, use an active interactive desktop and avoid other input. The first command includes a dynamic bitmap change scheduled during inference. Hardware or model speed differences can move it outside the inference interval. When the expected overlap is absent the check fails. The SDK pair can take over a minute.

```powershell
.local\py\python.exe -X utf8 src/live_check_rt.py ABUCDENRX
.local\py\python.exe -X utf8 src/live_check_rt.py GQ
.local\py\python.exe -X utf8 src/live_safety.py
.local\py\python.exe -X utf8 src/safety_check.py
.local\py\python.exe -X utf8 src/pool_check.py
```

Run src/live_report.py only when intentionally replacing tracked evidence. The viewer is self-contained and local. The runtime is not a continuous audio-token or video inference model. It has no durable conversational history, cross-window handoff, event-driven tree deltas, hung provider isolation or generalized undo. A press after interruption currently starts a replacement request. User-level steering across separate presses and broader permission policies remain open.
