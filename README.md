# Imperio

## Windows desktop

**Daily use has not passed independent acceptance.** Installed 0.2.33
stopped at the foreground guard in browser setup. The [last five
scored installations](bench/revision/last_five.md) completed 23 of 88
presented positive requests, six with scripted approval. No early
visible effects in those trials. An earlier installation showed
an answer from the wrong source even with accurate transcription.
Keep the application closed outside isolated trials.
See the [delivery record](docs/desktop-delivery-results.md) for
complete requests, false actions and timing.

The current application uses a private, per-user MSI. Keep the adjacent cabinet files with **Imperio.msi**. After installation, open **Imperio** in Start. The app runs in the Windows notification area. Click the orange waveform to choose input, gesture, overlay, acceleration and sign-in preferences. Russian is the default. Hold **F8** while speaking, or tap twice to start and stop. **Esc** cancels pending work. Existing key assignments still apply and completed actions remain in place.

The desktop application works with the active Windows interface. It does not need a developer browser, an IDE or a separate model service. Model loading can take time. After startup, only an activation starts audio and foreground observation. Ordinary navigation can run without review. For controlled testing, verify the proposed control before permitting a change. See [delivery status and limitations](docs/delivery.md).

[Installation](docs/installation.md) · [Interface](docs/interface.md) · [Local inference](docs/desktop-engine.md) · [Independent results](docs/desktop-delivery-results.md)

## Preserved Next trial

On the local prototype branch, open **Try-Next.cmd** for the [isolated voice navigation trial](docs/next.md). It loads GigaAM, multilingual MiniLM, multilingual E5 and local Qwen, then opens two Russian guides in temporary Chrome. Wait for the ready capsule, hold F8 and ask for a topic in your own words. Try linking two navigation requests in one sentence. A matching tab, a section and a passage are separate results. Esc cancels pending work. Close the trial window to quit before starting Alpha. The [trial log](docs/next-results.md) covers observed delays and limitations. On a previously configured Next checkout, run `./Prepare-Relevance.ps1` once if the E5 files are missing.

## Preserved 0.1 Alpha

Offline Windows voice assistant for the configured HP OmniBook X Flip. Open **Imperio.lnk** or **Run.cmd**. Wait for readiness. Check the keyboard and microphone separately in Settings. Focus a safe window, hold F8, speak and release. Esc cancels pending work. Esc cannot undo actions already delivered. Closing the dashboard leaves a tray icon. Open the shortcut again to restore the window.

Live now routes system requests, UI Automation, local planning and visual questions. See [streaming execution](docs/streaming.md) for the two policies. Guarded mode automates corroborated navigation. Direct mode can invoke buttons or change controls during a hold without confirmation. F8 can also reach the focused app. Keep Copilot unchanged until physically verified. Historical modes are available for diagnosis only.

Start with the [18-minute hands-on check](docs/hands-on.md) and [Alpha screenshots, controls and measurements](docs/alpha.md). Try-Live.cmd and Try-Vision.cmd open disposable local examples.

[Architecture](docs/architecture.md) · [Live evidence](docs/journeys.md) · [AMD experiments](docs/rai.md) · [Benchmarks](docs/benchmarks.md)

## Alpha development setup and removal

This checkout already has local dependencies. On a clean x64 Windows checkout run `.\Setup.ps1 -Tests` and then `.\Setup-Agent.ps1 -Lab` in PowerShell. The latter downloads large research models. Omit -Lab to skip CPU visual grounding and AMD/Sico experiments. The agent expects the existing Lemonade FastFlowLM NPU installation and qwen3.5:4b weights at the paths used in src/local_ai.py. Check the model with FLM list before going offline. A different hardware installation needs a compatible engine. Combined clean installation has not been validated on another host.

Normal inference uses local files, a private loopback port and no external API. Exit before removing generated .local and bin directories. The pre-existing FastFlowLM installation and model store are separate. To diagnose startup use `.local\py\python.exe -X utf8 src\imperio.py`.

[Vision](docs/product-vision.md) · [Architecture](docs/architecture.md) · [Hardware](docs/hardware.md) · [Research](docs/research.md) · [Benchmarks](docs/benchmarks.md) · [Roadmap](docs/roadmap.md)

### Optional speech revision

Setup-Agent.ps1 installs the pinned [multilingual label encoder](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) and the [Argos Russian to English model](https://argos-net.com/v1/translate-ru_en-1_9.argosmodel) for checkbox labels. Add `-FollowUpSpeech` to install [Whisper Small](https://huggingface.co/Systran/faster-whisper-small) and pymorphy3 for disputed Russian words. Small loads on first use. Unload AI models releases it.

If **Possible negation** appears, read the proposed control carefully. Press Esc and repeat if the action is wrong. A late cancellation can leave previously approved navigation in place. See [repeated timing and negation checks](docs/latency.md).
