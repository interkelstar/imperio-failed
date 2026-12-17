# Imperio

A local Windows 11 push-to-talk prototype. Hold **F8**, wait for **Listening**, speak, then release. **Esc** cancels. Release closes the audio stream and permits the decoder to finish queued audio. Hold F8 again to replace the current request. The tray icon is a mint waveform.

## Start here

On this checkout double-click **Run.cmd**. No administrator rights, internet, LM Studio, NPU server or WSL needed. Start only one instance. If the console-free launcher fails, run `.local\py\python.exe -X utf8 src\imperio.py` from the repository in PowerShell.

For a new x64 checkout use `.\Setup.ps1` once with internet, or `.\Setup.ps1 -Tests` for the synthetic voice suite. Close Imperio before setup. Packages live under .local and bin. Setup verifies archive hashes and uses pip with binary wheels. See [research](docs/research.md) for sources. No signing certificates or security exceptions needed here. If application control blocks a dependency, stop and check its publisher.

## Try it

1. Choose a neutral foreground window. F8 and Esc still reach that application. On HP hardware try Fn+F8 if the function row sends a media command. The tray menu **Test F8 / F23 without mic** reports observed down and up events without listening. Other applications can still react.
2. Hold F8 and say “Открой загрузки и покажи последний пэ дэ эф, нет, второй”. Pause slightly after the folder. Explorer can open before you finish. The overlay sorts by last modification descending, ties by name. Explorer retains its own view preferences.
3. Release. Check the exact selected filename. Click the mint button to open via Windows, or press Esc. You have 12 seconds. While the preview is pending you can hold F8 again and say “Нет, второй”. A changed selection aborts opening.
4. For a synthetic demonstration without your microphone or real Downloads, run `.local\py\python.exe -X utf8 src\demo.py` from PowerShell. It opens a temporary folder, selects a placeholder, cancels and closes that folder. Wait for PASS without interacting.

| Say in Russian | English |
| --- | --- |
| Открой настройки блютуз | Open Bluetooth settings |
| Открой калькулятор | Open calculator |
| Открой блокнот | Open notepad |
| Открой проводник | Open explorer |
| Открой документы | Open documents |
| Открой рабочий стол | Open desktop |
| Разверни окно / Верни окно / Сверни окно | Maximize / restore / minimize window |
| Покажи последний пэ дэ эф | Show the latest PDF |

Right-click the icon for language, free transcription without actions, early Downloads opening, pause or exit. Russian is the default. English uses a separate model. Polish is experimental. The command grammar can mishear out-of-domain speech. Avoid sensitive foreground windows. The free transcription mode has no clipboard or typing side effects. Bluetooth opens settings only.

## Privacy and removal

No screen capture, audio files, persistent transcripts, cloud inference, startup entry, key remaps or app telemetry. Window handles and local folder metadata are used during requests. The launcher leaves Copilot, Wispr and Calculator mappings alone. Windows and launched apps have their own history and network policies. Confirm PDFs only if you trust their origin. Esc cannot undo an action Windows has already accepted.

Exit from the tray. To remove the runtime delete this checkout's generated .local and bin directories after exit. Keep the Git repository for source and documents. No installed system service.

[Vision](docs/product-vision.md) · [Architecture](docs/architecture.md) · [Hardware](docs/hardware.md) · [Benchmarks](docs/benchmarks.md) · [Roadmap](docs/roadmap.md)
