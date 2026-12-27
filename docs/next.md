# Imperio Next · local semantic navigation

## Owner trial

1. Exit any running Imperio using its tray menu. Open **Try-Next.cmd** on the configured Windows laptop. Wait for the orange ready capsule and the temporary Chrome window containing two Russian guides. Leave Chrome in front. Keep this window separate from personal work.
2. Hold **F8** and ask a question in Russian in your own words. For example, ask about taking a dog on a train or photographing the sky. The goal is to bring the relevant tab and, when supported by the new page, the relevant section into view. The prototype does not read answers aloud. Try switching to the other tab or asking to see the end of the document. Watch the tab strip and the position in the window title.
3. For a second request in one activation, leave a pause. You can interrupt a pending destination by starting a correction. Completed changes stay on screen. Esc cancels pending operations and movement. Releasing a hold cuts capture and sustained scrolling. Final recognition, a bounded navigation goal and its verification may finish after release. Do not expect immediate results on every request.
4. The tray icon opens activation, shortcut and placement settings. The default **Оба** starts capture on key-down. A tap under 350 ms latches listening until the next press. Holding for at least 350 ms closes capture on release. **Удержание** is hold only, **Нажатие** is toggle only. A second configured chord can end latched listening. The tray tooltip and ready capsule follow the saved shortcut. The physical microphone, actual key and headset are owner-only trials.
5. Exit via the tray or close the entire temporary browser. Manual navigation outside the two local files or closing an individual tab invalidates the scope. Restart the trial in that case. No existing profile is attached. Alpha remains available via Run.cmd after Next exits.

## Decision and data flow

- The Windows host owns the original input mutex, activation settings, non-activating transcript and power interruption path. There is no model selector or additional normal mode. The launch path is Try-Next.cmd → next_app.Host → next_core.Session → next_plan.Planner → next_browser.Browser. The GigaAM worker is separate from semantic inference. The current speech and the model's proposed option are distinct.
- During an activation, WASAPI submits mono PCM16 at 16 kHz in 40 ms packets. The bounded queue checks both depth (30) and age (850 ms). Device loss, callback overflow, malformed packets, queue overflow and stale content abort the entire gesture. A new gesture takes the decoder after at most one exchange. A cancelled stream cannot reset its successor. A focus watchdog runs separately from decoding, observation and the model.
- GigaAM-v4 streams on CPU with a 320 ms model context, a single raw decoder and one silent warmup before readiness. Each phrase is finalized at a quiet boundary or release. A new voice onset revokes unfinished proposals before recognition catches up. Speech-only safety checks retain cancellation, corrections, quotation and negation. An early model result requires the same final speech, scene, history and active session. Raw speech and model replies are never saved by the host.
- A local Qwen3.5 4B process receives a constrained choice prompt. The first decision uses speech without screen instructions. Ordinal choices follow the real accessible strip. The other tab requires exactly one alternative. Previous uses verified history. For a topical request the model can rank every tab and eligible active-document heading, including targets with zero shared words. The second choice carries the current and previous position, scroll range and recent effects. A multilingual MiniLM encoder on CPU checks semantic support and ambiguity. Neither vector similarity nor a model output can synthesize commands. Output is one choice identifier mapped back to an observed candidate. Oversized candidate sets fail closed.
- The provider uses Chrome's anonymous debugging pipe with a temporary profile, registered local documents and isolated JS contexts. The scene includes actual tab order, titles, identities, active and previous tabs, heading landmarks, visible controls, roles, enabled and selected states, bounds, viewport and scroll range. Inactive documents expose tab metadata only. This is structured observation. No desktop screenshots, private tabs or pixel recognition are used. The server sees neither private windows nor microphone audio.
- One executor can create an empty trial tab, select a known tab, show a heading, move to a boundary or scroll by bounded increments. It rechecks focus, ownership, intent revision, history and the complete scene before sending the fixed operation. Editable surfaces, frames, a changed target set and stale results are rejected. The provider verifies identity or the precise scroll postcondition. After topical navigation a fresh scene is required to resolve any requested section. A tab change alone cannot establish that the answer is present.
- Ten verified operations per activation, ten tabs, 120 s total and eight seconds of final processing after release are upper bounds. Repeated motion ticks stop on a new voice onset, a boundary, release, cancellation or a ten-second limit. One fast path reuses the unchanged motion verb and direction sets for exactly two tokens during capture. It cannot grant other operations. The semantic acceptance harness disables that optimization. The historical checkbox fixture is separate. Raw timing reports, audio-stimulus text and model choices are restricted to synthetic diagnostic scripts.

On weak matches the planner asks for a short topic from the speech alone, without screen text. The generated words are compared to the already observed labels. They can support the original model choice or trigger clarification. They are never executed. A second movement to a heading requires stronger evidence than a tentative destination tab and a separate model check. Numeric cutoffs are prototype heuristics. Neither the embedding model nor the generative model proves relevance.

## Reproduction on the configured machine

Use the existing x64 Python 3.12 environment, Chrome, PySide6, Windows UI Automation, WASAPI, local multilingual encoder and Piper. See Setup.ps1, Setup-Agent.ps1 and Prepare-Next.ps1 for the existing tools, lab dependencies and pinned [GigaAM model](https://huggingface.co/ai-sage/GigaAM-v4/tree/180301a192bb45bc2b2ca122e0d4aab24ffe7a96). The existing installed FLM and local qwen3.5:4b weights are required. No installation, model downloads, driver changes or updates run at startup. A clean machine setup has not been tested.

Run browser checks sequentially on an unlocked desktop, with no other input owner. Leave physical devices alone. The tests inject PCM or synthetic gesture events and independently inspect UIA selection, visible text, scroll percentage and the title counter. No scripted model answers, target IDs or successful browser effects are supplied to the session. The acceptance harness writes synthetic JSON with code hashes to .local. The stress harness writes synthetic JSONL there. No recording is made.

```powershell
.local\py\python.exe -X utf8 src\next_ui_check.py -v
.local\py\python.exe -X utf8 src\next_check.py launch
.local\py\python.exe -X utf8 src\next_check.py startup
.local\py\python.exe -X utf8 src\next_check.py cancel restart focus release brake negative quoted
.local\py\python.exe -X utf8 src\next_stress.py
.local\py\python.exe -X utf8 src\next_accept.py dev
.local\py\python.exe -X utf8 src\next_accept.py holdout
.local\py\python.exe -X utf8 src\next_accept.py blind
.local\py\python.exe -X utf8 src\next_evidence.py dev holdout blind
```

Prepare-Decision.ps1 and src/decision_probe.py are an isolated comparison of the D1 model on synthetic strings. They are outside the ordinary start path. Run the probe without another FLM process. The portable copy uses its own model root, disables update checks and leaves the installed FLM untouched.

See [measurements and limitations](next-results.md) and [all synthetic decisions](next-evidence.md).
