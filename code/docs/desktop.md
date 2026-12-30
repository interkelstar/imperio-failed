# Imperio on Windows · 18 December 2026

See [the unified Live milestone](journeys.md) for the current planning, vision and handoff behavior. Earlier measurements below describe the preceding implementation.

## Use

Open Run.cmd or the project-local Imperio.lnk. Run Create-Shortcut.ps1 to recreate the shortcut after moving the repository. Startup loads Vosk and, in the main AI modes, prepares Whisper and Qwen with the existing local pool. Two timed launches from Python entry through Qt reported speech ready at 1.132 and 1.145 s and full readiness at 8.847 and 8.644 s. This check uses the real model processes and a separate settings file. It excludes interpreter startup, microphone hardware and first inference on a real request. Standby can unload the AI after 90 seconds, 5 minutes or 15 minutes. A change applies to the next idle interval. The dashboard distinguishes standby from readiness.

![Ready after local warm-up](desktop-ready.png)

Left-click the tray icon to reopen. Right-click for modes, pause, unload and Exit. Closing the dashboard hides it. Language, mode, warm-up, idle policy, early navigation, pixel monitoring, transcript-only mode and overlay placement use .local/preferences.ini. There is no Windows startup registration. The default agent asks for approval. Select Live explicitly and keep the target foreground. Hold F8, speak and release to end recording. Esc or another press invalidates remaining work. Already delivered actions stand. The overlay uses a cleared transparent surface, antialiased edge, a level-driven ribbon and a bounded live text line. This example uses synthetic input.

![Listening overlay](desktop-overlay.png)

## Execution boundary

The observer samples the foreground window during a request, adapting its delay from 55 to 320 ms plus traversal. The latest UIA version includes geometry, selected state, operation support, runtime identity for supported targets and vertical scroll position. Optional Live pixel monitoring adds a transient 32 by 18 luminance signature of the active window. A change invalidates pending plans. Password indicators or incomplete traversal suppress imagery. This cannot detect all private content. Use non-sensitive windows. Geometry and screenshots never authorize a click. The overlay reports whether a sample included pixels and the number of observed elements. Nothing is captured while idle.

The typed path in src/effects.py uses capabilities and exact normalized phrases in English and Russian. There are no window-title, fixture, URL, process or page-specific runtime branches. Free-form planning remains available for reviewed proposals. Each typed step validates current speech, focus, tree and provider identity, calls one specific UIA method and checks its postcondition. Live limits the sequence to four steps.

- Switch tabs via SelectionItem. Browser candidates must be unique peers outside the document, above its viewport, with one selected tab. Exact corroborated requests may proceed during a longer utterance. A leading title segment followed by provider metadata requires review. Native tabs retain the Win32 path. Never trust a tab switch in an untrusted app.
- Scroll one page using ScrollPattern on a unique vertical document or list/grid. Verify direction by reading the percentage again. Wait for final speech. Multiple scroll regions can prevent resolution.
- Select a visible list item after review. Call Select even if the same row supports Invoke or Toggle. This can replace an existing selection. No file opening is requested.
- Fill an empty named document edit after reviewing the normalized value. The provider must allow writing. Verify the value directly. No clipboard, address bar or Enter. Sites may react immediately to input. This path lowercases and removes punctuation. Avoid exact dictation, secrets and consequential forms.
- A disagreement can require a review. When final decoding loses the operation, one grounded streaming navigation, scrolling or selection proposal can be reviewed. No alternate text payloads. A veto or invalidated approval stops the action.

## Measured desktop run

[Raw synthetic trace](windows-live.json). Real Chrome with a temporary local profile, renderer accessibility forced for this run, offline HTML and DNS mapping. Real File Explorer with a temporary folder. English SAPI and Russian Piper audio played through the real-time fixture input. Each trial independently checked resulting UIA state and verified operation order. No user microphone, private pages or user folders. Approval times are synthetic. Offsets in ms from capture end include recognition, UIA and any scripted approval. Negative offsets indicate work during audio. These are individual observations.

| Window | Request | Reviewed | Dispatch | Verified |
|---|---|---|---:|---:|
| Chrome | Switch to tab Travel | no | 256 | 394 |
| Chrome | Switch to tab Garden | yes | 334 | 474 |
| Chrome | Type blue into Filter | yes | 409 | 581 |
| Chrome | Scroll down | no | 415 | 1059 |
| Chrome | Scroll up | no | 290 | 407 |
| Explorer | Select Music | yes | 895 | 1346 |
| Explorer | Scroll down | no | 584 | 1090 |
| Explorer | Scroll up | no | 342 | 833 |
| Chrome | Switch to tab Travel and then scroll down | no | −1255 / 335 | −1095 / 484 |
| Chrome | Russian scroll down / up | yes | 404 / 388 | 606 / 547 |
| Explorer | Russian scroll down / up | yes | 1011 / 986 | 1509 / 1451 |

A [second full run](windows-default.json) removed the renderer accessibility flag. This is the current harness configuration. Both runs passed all 13 state checks each, with six unassisted requests and seven scripted approvals in each run. The two-step command verified the tab 1111 ms before capture end and the scroll 477 ms after it in the second run. Only 4/13 and 3/13 first verifications respectively were within 500 ms or earlier. The second run ranged from 825 to 1485 ms for Explorer. No human review time is included.

Initial failures included a decorated inactive tab name, speech disagreement over a homophone and four Russian scroll failures. The provider appended memory usage to an inactive tab. Vosk recognized the Russian directions while Whisper distorted the verb. Both now produce reviewable options under the rules above. This does not resolve the underlying recognition errors. Independent 500 ms completion is not established. Virtualized lists, dynamic layouts, renderer availability, changing pixels, provider latency, hidden controls and stale approvals remain limits. No cross-window handoff, automatic coordinate clicks or generalized undo.

## Reproduce

Close Imperio and avoid physical input during foreground tests. The desktop script uses standard installed Google Chrome and explorer.exe. The optional argument selects browser, explorer, sequence or ru. Test output stays under .local. The original native regression suite also passed A, B, U, C and X, including English and Russian corrections and a changing visual question.

```powershell
.local\py\python.exe -X utf8 src/effects_check.py
.local\py\python.exe -X utf8 src/live_safety.py
.local\py\python.exe -X utf8 src/safety_check.py
.local\py\python.exe -X utf8 src/surface_check.py
.local\py\python.exe -X utf8 src/ready_check.py
.local\py\python.exe -X utf8 src/live_check.py
.local\py\python.exe -X utf8 src/desktop_voice.py
.local\py\python.exe -X utf8 src/live_check_rt.py ABUCX
```
