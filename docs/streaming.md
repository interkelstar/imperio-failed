# Streaming execution after Alpha

Open Settings → Behavior. [Current controls](alpha/behavior.png). Live exposes two policies. Older approval-first diagnostics keep their original interaction model.

- **Guarded** is the default for new installs. Agreed tab switching, new tabs and vertical scrolling can execute during speech. Disagreement, inferred effects, system commands and operations that might change data use review. A user coming from the retired review-every-action setting starts paused with a warning.
- **Direct** removes review prompts. Hold the activation key and keep the intended window focused. In addition to navigation, explicitly named buttons, links, menu items, checkboxes, list selections and short writes to empty document fields can execute during the hold. A button can cause irreversible effects. There is no guarantee of undo. Direct forces hold input, continuous UI observation and early execution. Release closes the window for these additional operations. Agreed navigation and fixed system launches can still complete on the final transcript. Esc cancels pending work. A physical click or a focus change interrupts the interaction. The overlay and home header identify direct mode.
- Unsupported operations, disagreements and ambiguous labels can stop without a prompt. A planner proposal by itself cannot authorize direct execution. In direct mode a step requiring inference alone stops with guidance to name the target. Cross-window handoff is available with review only. Reading and answering questions remain possible. No blind coordinates, arbitrary shell, focus recovery or external profiles.

## Implementation

Prefix recognition runs independently from UIA refresh. A completed clause remains usable while a suffix grows. The live controller rechecks the full current transcript revision, current clause identity, active window, cancellation, key state in direct mode and observed UI version. A fresh UIA walk precedes dispatch. The provider operation checks runtime identity, role-specific pattern, label, enabled state and password status. A postcondition is required before advancing. An Invoke can demonstrate changed content without proving the user's whole goal. The observer leaves time for foreground revalidation on slow providers.

New tabs need an enabled, unique Invoke peer of a tab strip outside the document, followed by one new selected runtime identity. App qualifiers constrain the current process only. No browser debug connection or simulated shortcut is used. Direct explicit controls use the same accessible patterns across programs. A Russian singular accusative can match a unique nominative control. Free-form planning remains available for more complex tasks in guarded mode.

## Local evidence

Synthetic audio was delivered in real time. Tests used isolated Chrome profiles with local documents and disposable Explorer folders. No physical microphone or keyboard test, personal documents or consequential transactions. Timing starts at capture start unless otherwise stated. The harness extends capture by two seconds of silence for hold tests, except the release and continuous chain cases. An action before release may follow the end of voiced audio.

- Chrome, continuous 4040 ms utterance requesting a new tab followed by scrolling down. An initial run dispatched after capture. After preserving the prefix across suffix changes, dispatch was at 3050 ms and verified at 3303 ms in one run. A repeat dispatched at 3350 ms and verified at 3629 ms. The blank destination had no scroll target. This checks only the first step.
- Chrome, 3541 ms Russian request to enable the grid and press the Music button. With a warmed morphology parser, the first dispatch was at 2225 ms, verified at 2435 ms. Second dispatch at 4114 ms, verified at 4239 ms during the silent hold. Other checks exercised a scoped new tab, negation, scrolling and entering synthetic text in an empty document field. No approvals were injected.
- Explorer, English selection of a disposable folder. A slow revalidation missed the end of a hold once. After overlapping ASR and UIA checks, two repeats dispatched at 1844 and 3518 ms. Verification came at 2877 and 4613 ms. One verification completed after release. These measurements do not establish a stable 500 ms bound.
- The four-step native navigation, English and Russian correction, negative request and late cancellation regressions passed. Russian direct mode with Small selected Calendar then Journal while skipping Archive. A late cancellation does not revert an earlier selection.
- Twelve generated Russian phrases at beam size two produced 7/12 normalized exact matches with Base and 9/12 with Small. A limited scroll-verb repair using Vosk and identical direction gave 10/12 with Small on the same development set. Median final decode was 144.5 ms for Base and 378 ms for Small on this run. Calculator and a correction remained wrong. These are development results on one voice. No claim about owner accuracy or unseen commands.
- The guarded checkbox test used a scripted OS mouse click and a separate Esc test. Direct hold tests reject a lost key, changed UI, duplicate targets, mismatched speech, cancellation and vetoes. They use mocked physical key state.

The last Small run configured the speech profile before priming the engine and decoder. Two immediate-release Chrome tests dispatched 795 and 744 ms after capture ended. Verification was 1015 and 1089 ms after capture ended. A continuous chain again verified the first action at 3426 ms of 4040 ms. The two-control request dispatched at 2237 and 4070 ms of a 3541 ms clip followed by a silent hold. Earlier scripts primed before switching profiles and could unload the engine, which confounded cold and warm timings.

## Reproduce

Close the tray app before running. Run scripts sequentially with the local embedded Python and UTF-8. Do not interact with other windows during foreground tests. The browser review check moves the mouse over its own overlay.

```powershell
.local\py\python.exe -X utf8 src/hold_check.py
.local\py\python.exe -X utf8 src/effects_check.py
.local\py\python.exe -X utf8 src/live_safety.py
.local\py\python.exe -X utf8 src/semantic_check.py
.local\py\python.exe -X utf8 src/alpha_speech_check.py
.local\py\python.exe -X utf8 src/stream_actions_check.py
.local\py\python.exe -X utf8 src/live_check_rt.py ABUNR
.local\py\python.exe -X utf8 src/live_check_rt.py U --direct-ru
.local\py\python.exe -X utf8 src/browser_review_check.py
```
