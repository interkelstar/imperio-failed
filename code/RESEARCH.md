# Imperio — first research session

Read AGENTS.md first. Run the entire first assignment and report back in Russian. Use English for project files. Work locally on the existing Windows checkout. No GitHub publication, installs, driver changes, large model downloads, key remaps or changes to user settings during research. Only write project documentation. Keep measured, observed, reported and proposed results distinct.

## What to build

Design an installable Windows 11 application from scratch. Choose the most suitable stack based on evidence. Do not fork another assistant. Compare C# with WPF or WinUI 3, Rust, native C++ and selective Python for prototyping. Minimize idle memory, process count and battery use alongside WSL, Docker and IDEs. Require no network, WSL, paid APIs or external services for normal use after initial setup.

Copilot controls the microphone. Never wait for release to start understanding or doing safe work. As the user says “Открой настройки Bluetooth и подключи мои Pixel Buds”, start opening Bluetooth settings once the partial intent stabilizes. Re-check the target against the final instruction. Support corrections, stale plan cancellation, silence, focus changes, UI transitions, manual input and Esc even during inference. Never promise rollback of completed actions. Never let a screen instruction authorize a consequential action.

Show interim text, current action, optional target highlight and brief completion status in a compact unobtrusive overlay without stealing focus. Consider Fluent styling, dark and light modes, DPI, external displays, tablet mode, tray pause, diagnostics, opt-in startup and uninstall. No double-click fallback to Wispr Command Mode. Preserve regular dictation and the calculator shortcut to Command Palette.

## Evidence and comparisons

Inspect the machine read-only. Verify Windows build, CPU, iGPU, NPU, available RAM, toolchains, runtime versions and existing local models. Check actual bindings for Win+C, Win+Shift+F23, Wispr and PowerToys. Distinguish observed settings from physical events requiring a later key test. Investigate signed package identity, app activation, single-instance routing, Raw Input and key release.

Review current primary documentation and relevant source files. Record URLs, dates and revisions where possible. Starting points:

- https://learn.microsoft.com/en-us/windows/apps/develop/windows-integration/microsoft-copilot-key-provider
- https://openai.com/index/meet-skydive/
- https://x.com/redp314/status/2133232180314669119
- https://github.com/EschatiaLabs/localdive
- https://github.com/pesach/parachuting
- https://github.com/walidboulanouar/freefall
- https://huggingface.co/microsoft/Sico-GUI-4B
- https://huggingface.co/amd/Qwen3-VL-4B-Instruct_rai_1.9.0_npu

Compare deterministic actions, accessibility patterns, browser DOM when appropriate and screenshot grounding for unfamiliar interfaces. Research incremental ASR quality and Russian-English code switching. Evaluate Windows ML, ONNX Runtime GenAI, AMD Ryzen AI, Lemonade and hybrid options. Check licensing, image encoder placement, unsupported operations, context memory and contention between speech and vision. Verify NPU execution with provider traces or hardware counters in later tests.

## Deliverables

Prepare README.md, docs/product-vision.md, docs/research.md, docs/architecture.md, docs/hardware.md, docs/benchmarks.md and docs/roadmap.md. Preserve AGENTS.md as guidance for future sessions. Provide a reasoned recommendation, open questions and a prioritized plan of small falsifiable tests. Include cold and warm runs, time to first action before speech ends, simple actions within 500 ms after speech, accessible actions around one second, cancellation latency, accuracy and battery cost. These are targets, not results. Stop before implementing the full application.
