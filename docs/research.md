# Design evidence · 2026-12-17

[Microsoft](https://learn.microsoft.com/en-us/windows/apps/develop/windows-integration/microsoft-copilot-key-provider) specifies a packaged com.microsoft.windows.copilotkeyprovider extension for picker eligibility. Activation is a launch contract. It supplies no reliable hold duration. Plan a trusted signed MSIX with single-instance routing, opt-in StartupTask and package removal. First observe [Raw Input](https://learn.microsoft.com/en-us/windows/win32/inputdev/about-raw-input) make/break on this keyboard without suppressing input. Reject repeat as a new press. Test sleep and missing releases.

[Skydive](https://openai.com/index/meet-skydive/) demonstrates mid-task steering and visible actions on macOS. Its vendor speed comparison is no Windows latency baseline. [Post](https://x.com/redp314/status/2133232180314669119) inaccessible. Ascend identity unresolved, no attributed claims. Read upstream code directly, no imports or forks:

- [localdive instant.py](https://github.com/EschatiaLabs/localdive/blob/9e6217feba50e05bdad009c0b4962cd95613381b/src/localdive/agent/instant.py) dispatches parsed commands directly and emits progress.
- [parachuting interrupt.py](https://github.com/pesach/parachuting/blob/979f24f956bc1ff3a039a66e16fc63320fc5c341/src/freefall/act/interrupt.py) distinguishes physical and tagged events on macOS. Use a single Esc here.
- [freefall FrameGate](https://github.com/walidboulanouar/freefall/blob/301ada2acee930cbfc0c39f4c65ed1cbb7081da7/app/Sources/FreefallClient/FrameGate.swift) describes stale frames with sparse sampling. Prefer OS state.

[Windows AI Speech](https://learn.microsoft.com/en-us/windows/ai/apis/speech-recognition) has experimental local streaming, requires compatible deployment and language checks. [Vosk](https://alphacephei.com/vosk/models) small Apache 2.0 models allow incremental CPU decoding now. Separate vocabularies limit mixed speech. [Parakeet v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) CC BY 4.0 multilingual candidate for chunk tests. [Whisper](https://github.com/openai/whisper) MIT multilingual candidate for final revision, overlapping windows cost compute. Compare on identical accents and technical terms.

[AMD Qwen3 VL](https://huggingface.co/amd/Qwen3-VL-4B-Instruct_rai_1.9.0_npu) targets Ryzen AI via Quark and ONNX Runtime GenAI, card lists Apache base and MIT terms. Check encoder placement and CPU partitions per execution trace, including unsupported operators. Windows ML can manage providers but acquisition must finish during setup. Lemonade simplifies local model hosting at a process and memory cost. Bound KV context and benchmark contention with ASR. [Sico-GUI](https://huggingface.co/microsoft/Sico-GUI-4B) MIT GUI model needs Windows DPI and localization tests. No screenshot or model response may authorize execution.

C# WPF is attractive for UIA and tray, WinUI adds deployment work. Rust or C++ could reduce residency at higher COM and lifetime complexity. Given toolchain and trust checks, prototype with embedded Python, Qt and native inference. Revisit signed native host after measuring.

## Local dependency provenance

- [Embedded Python 3.12.10](https://www.python.org/downloads/release/python-31210/), [PySide6 Essentials](https://pypi.org/project/PySide6-Essentials/6.8.3/), [sounddevice](https://pypi.org/project/sounddevice/0.5.2/) and [pywin32](https://pypi.org/project/pywin32/310/). Review Qt LGPL/commercial distribution obligations before packaging.
- [Vosk native library 0.3.38](https://www.nuget.org/packages/Vosk/0.3.38) and the three small models above. The setup modifies only each private extracted model config to use smaller chunks.
- Optional offline tests use [Piper](https://pypi.org/project/piper-tts/1.3.0/), [Irina medium](https://huggingface.co/rhasspy/piper-voices/tree/main/ru/ru_RU/irina/medium) and [eSpeak NG loader](https://pypi.org/project/espeakng-loader/). Keep GPL tools and voice artifacts test-only and verify each voice license before any redistribution. Repository is local. No dependencies or weights are checked in.
