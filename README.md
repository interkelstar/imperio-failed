# Imperio

A local Computer Use prototype for Windows 11. Hold **F8**, wait for **Listening**, speak naturally and release. **Esc** cancels. A fresh press replaces pending work. The mint waveform in the tray opens the mode and language menu on right-click. F8 and Esc also reach the active application. Copilot and existing key mappings are unchanged.

## Live assistant

Choose **Live · ассистент** on the home screen. Ask a question about the current window or describe a task. Imperio can use the local visual model for questions even when continuous pixel monitoring is off. Avoid sensitive windows. Check every proposed operation. Press F8 again while the task is active to redirect it. Use Esc first for a clean start. The approval-first agent remains the default.

Try `.local\py\python.exe src\lab_window.py` and say “Мне хотелось бы зайти в настройки и включить звуковые эффекты”. For a bitmap question, run `.local\py\python.exe src\vision_check.py --window --price` and ask “Какой вариант здесь самый дешёвый и сколько он стоит?” Keep the target foreground. [Live design, evaluation and known limits](docs/journeys.md).

## Desktop app

Open **Imperio.lnk** in this folder or double-click **Run.cmd**. The Russian dashboard shows real speech, local model and microphone state. Closing the window keeps the tray running. Left-click the icon or launch again to reopen. Right-click for Exit. The optional shortcut can be regenerated with `.\Create-Shortcut.ps1` after setup.

Choose **Live · ассистент** for tab switching, scrolling, reviewed list selection and reviewed field entry. Use trusted windows only. Try “Прокрути вниз” in a long list, or “Switch to tab travel and then scroll down” in English with an existing Travel tab. Check any proposed operation before approving. Screen pixel monitoring in Live is optional. [Desktop guide, evidence and limits](docs/desktop.md).

## Try it on this machine

**New experimental mode.** Run `Run.cmd`, choose **Live · local assistant** in the tray, select Russian and choose **Warm up AI**. Open a separate PowerShell at the repository root and run `powershell.exe -NoProfile -STA -File .\src\LiveWindow.ps1 -Russian`. Keep that window focused. Hold F8 and say “Открой календарь и затем открой архив, хотя нет, лучше открой журнал”. Release F8 and watch the selected page. No click is needed for an exact corroborated native tab. Use Esc to stop. Return to **AI · control active window** for the original approval policy. Try only trusted windows. The application can run its own code on tab changes.

[Live demonstration and limitations](docs/live.md) · [Interactive timeline](docs/live-timeline.html) · [AMD experiments](docs/rai.md). The following walkthrough uses the original default mode.

1. Double-click **Run.cmd**. The first menu mode, **AI · control active window**, is the default.
2. In a separate PowerShell window at the repository root, run `.local\py\python.exe src\lab_window.py`. Leave the Atlas Workshop window active. This disposable app rearranges buttons and checkboxes on each launch.
3. Hold F8 and say “Открой настройки и включи звуковые эффекты”. Watch for a navigation proposal while speaking. You can approve that step while holding F8 or wait until release. Review **each** label. Approve Preferences and then Sound effects only if correct. Check the actual checkbox. Press Esc on any mismatch. The AI can choose incorrectly.
4. Choose **AI · locate visually** for a red pointing marker without clicking. Try “Find the Preferences button” in English mode. For **AI · ask about window image**, open the inert bitmap fixture with `.local\py\python.exe src\vision_check.py --window --price` and ask which offer costs least.
5. Exit from the tray. No startup registration. Use a neutral foreground window. Avoid confidential content and real consequential tasks. Windows and launched programs have their own history policies.

**Hands-free synthetic test** with Imperio closed, run `.local\py\python.exe -X utf8 src\live_check.py`. It replays Russian speech through the controller, automatically approves only inside its own separate test process and checks the result. Do not interact with the fixture during the run. No microphone required.

## Faster repeated commands

Right-click the tray icon and choose **Warm up AI · 90 s standby** to prepare Whisper and Qwen before holding F8. Wait for Ready. This runs a fixed local prompt with the microphone off and no UI capture. Otherwise the first command starts the models. Startup warm-up is enabled by default for the main AI modes. Standby defaults to 90 seconds and can be extended in Settings. Choose **Unload AI models**, Pause or Exit to free them earlier. Vosk remains available while paused.

**Review navigation while speaking** is enabled by default. It can propose navigation after a conjunction or a brief pause in explicit Open, Show, Switch to, Открой or Покажи requests. A pause can happen mid-sentence. Read the control name carefully. Click **Approve navigation now** only if you know the target is safe. If uncertain, press Esc. No automatic clicks in real windows. A later correction can stop the remaining sequence but cannot undo the initial navigation. Turn off this tray option to wait for final recognition before approving.

Warm standby trades memory for response time. On this machine the FLM process used about 4.3 GiB of working set. A loopback-only server remains open during standby. Esc and a new press invalidate the current request while keeping the shared model warm. A running local inference can finish in the background. Its cancelled result is discarded. Pause, Unload and Exit still shut down the server. Every generic UI action still requires confirmation.

For an isolated benchmark with the tray app closed, run `.local\py\python.exe -X utf8 src\speed_check.py 3 --prime`. Omit --prime to include a cold first request. The script replays a fixed synthetic clip and auto-approves only inside its own disposable window. Do not interact during a run. See docs/benchmarks.md for timing definitions.

For a cross-application check, run `.local\py\python.exe -X utf8 src\transfer_check.py` with Imperio closed. It creates temporary WPF and WinForms windows and opens standard Windows font and color dialogs in disposable processes. Avoid interacting with them during the test. See [transfer measurements](docs/transfer.md) and [focus and interruption tests](docs/stability.md).

## Modes and limits

- **Live** observes continuously during an active request and can automatically switch eligible native tabs. Other effects require review. Auto-navigation is opt-in. The original AI control mode still reviews every generic action.
- **AMD Gemma** and **AMD Qwen3-VL** are isolated experimental image question modes. These start one local SDK process per question and can take tens of seconds. They do not execute actions.

- **AI control** uses open-vocabulary Vosk partials, local Whisper revision, UI Automation and FastFlowLM Qwen3.5 4B. An optional local multilingual MiniLM model ranks visible labels before a slower Qwen lookup. Only explicitly approved, named, supported controls can be operated. A missing first match can offer a local screenshot preview. One approval per effect. Up to four operations. Human approval time is additional.
- **Ask about window image** captures the active window locally. **Locate visually** uses Deixis on CPU. Both can misread images. Neither performs coordinate clicks.
- **Quick commands** keeps earlier deterministic actions, early Downloads opening and the PDF correction regression. **Transcript only** overrides other modes and disables actions. No clipboard writes.
- Russian is default. English and experimental Polish use separate speech models. Try the tray key test without microphone before hardware testing. General-mode re-press starts a fresh instruction with no prior dialogue history.
- F8 starts a session, release closes capture, the model can finish afterward. Physical input, Esc and changes of foreground root or process invalidate pending work. A control activated inside its own window can retain focus. Already dispatched actions may persist. No screen polling or recording while idle.

## Setup and removal

This checkout already has local dependencies. On a clean x64 Windows checkout run `.\Setup.ps1 -Tests` and then `.\Setup-Agent.ps1 -Lab` in PowerShell. The latter downloads large research models. Omit -Lab to skip CPU visual grounding and AMD/Sico experiments. The agent expects the existing Lemonade FastFlowLM NPU installation and qwen3.5:4b weights at the paths used in src/local_ai.py. Check the model with FLM list before going offline. A different hardware installation needs a compatible engine. Combined clean installation has not been validated on another host.

Normal inference uses local files, a private loopback port and no external API. Exit before removing generated .local and bin directories. The pre-existing FastFlowLM installation and model store are separate. To diagnose startup use `.local\py\python.exe -X utf8 src\imperio.py`.

[Vision](docs/product-vision.md) · [Architecture](docs/architecture.md) · [Hardware](docs/hardware.md) · [Research](docs/research.md) · [Benchmarks](docs/benchmarks.md) · [Roadmap](docs/roadmap.md)

### Optional speech revision

Setup-Agent.ps1 installs the pinned [multilingual label encoder](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) and the [Argos Russian to English model](https://argos-net.com/v1/translate-ru_en-1_9.argosmodel) for checkbox labels. Add `-FollowUpSpeech` to install [Whisper Small](https://huggingface.co/Systran/faster-whisper-small) and pymorphy3 for disputed Russian words. Small loads on first use. Unload AI models releases it.

If **Possible negation** appears, read the proposed control carefully. Press Esc and repeat if the action is wrong. A late cancellation can leave previously approved navigation in place. See [repeated timing and negation checks](docs/latency.md).
