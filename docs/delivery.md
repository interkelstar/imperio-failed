# Imperio desktop delivery

## Owner directive and resumption

The full owner brief is in the local attachment 9beb6399-8d4d-49a6-83db-b22a3055f9ca/Pasted text.txt under the owner's Codex attachments. Read it on resumption. It supersedes the earlier trial scopes. The product goal is active in the Codex thread. Work locally on prototype/next, starting at a9d1f61. Do not publish, request routine decisions or stop at milestones. Use AGENTS.md and the owner's actual brief. Report an unfinished state honestly on forced interruption.

## Current state · 28 December 2026

Delivery is in progress. No desktop release has been verified yet. Keep the Alpha and Next trial entry points intact. The old trial achieved roughly three seconds to a first visible change, variable early selection, reliable recovery in the last stress run and incomplete semantic transfer. It required a temporary browser and rigid clause detection. Those are unsuitable for this product.

The host reports Windows 11 Pro x64 build 26300, HP OmniBook X Flip Laptop 14-kc0xxx, Ryzen AI 7 445, six cores and twelve threads, Radeon 840M, NPU Compute Accelerator Device in OK state, and 24,439,604 KiB visible physical memory. Recheck current capacity before large installs. The embedded Python environment is .local/py/python.exe. Never run two input owners or two NPU model servers.

### Active work and ownership

- Main thread owns native observation, typed execution and verification, the streaming controller, semantic plan and approval policy, src/imperio_desktop.py, integration and installed acceptance. Reuse the isolated GigaAM worker and bounded ingress. Do not import win32ui in a multithreaded process. Keep COM references on a dedicated worker.
- The UX worker owns desk_ui, desk_keys, desk_preferences, related surface modules, UI tests, assets/imperio.ico and docs/interface.md.
- The engine worker owns desk_engine, isolated inference experiments and docs/desktop-engine.md. Coordinate benchmarks with this worker before using the accelerator. Contracts include current-revision checks, streamed chunks, cancellation and close.
- The installation worker owns packaging/ and docs/installation.md. The runtime entry point is src/imperio_desktop.py. Per-user install location is %LOCALAPPDATA%/Programs/Imperio. Preferences live separately in %LOCALAPPDATA%/Imperio/Desktop. The main thread coordinates actual installation and final testing.

### Current baseline and gates · 03:20 local

The MSI build at .local/delivery/release-a959jm0k is the first desktop candidate, based on the code through 8a1add3 including the acceleration selector. Do not treat it as a tested release. The target is %LOCALAPPDATA%/Programs/Imperio/bin/Imperio.exe. Prior checks found no existing install, settings or shortcut. The six external cabinets must stay beside the MSI. The packer and verifier are documented in [installation](installation.md). No signing policy changes. Confirm setup, activation through Start and direct launch, installation content and clean removal before any handoff. Startup tests can call src/check_desktop_install.py. Supply the installation root to src/check_desktop_host.py and the --app argument of bench/acceptance/controller.py to use package-private runtime files. Use exactly one owner at a time.

The current engine is Gemma 4 E4B QAT on Vulkan with CPU fallback. See [measurements](desktop-engine.md) for the other engines including the AMD NPU. GigaAM v4 e2e at 160 ms preserves more punctuation but sometimes invents quotation marks, and it can overload under competition. The original Next path keeps raw 320 ms. The current mechanism vetoes unsafe actions, supports keyboard cancellation, distinguishes toggle direction and uses named foreground scopes. [Interface](interface.md) covers the tray and activation preferences. The development Qt host test passed with generated audio, a tab change, bottom and return via retained history across unloading. Startup to fully warm 18.47 s, shutdown during work 875 ms, all descendants gone. Updated window identity checks passed on a new temporary Explorer folder, Chrome, Calculator and back, including minimize, maximize and restore. Public OS indexing for Settings is tested separately, the owner's existing Settings window was left alone.

The [first blind acceptance](desktop-acceptance.md) scored 8/20. The next regression with Gemma and new inference slots scored 9/20 (2/10 Qt and 7/10 Chrome, .local/independent/trial-1798423952269313800.jsonl). No early independent success and peak age 679 ms. The model found some control names but proposed reading instead of setting them. The third, narrower diagnostic with desired-state proposals ran concurrently with an MSI build. Four audio-age failures, 3/15 passes including two toggles in one utterance, and a mismatched runtime manifest invalidate that run as acceptance. Keep the 850 ms guard. Revisit ASR load, stable target grounding, ambiguity and corrections. Rerun from frozen bytes with new speech. UIA selection alone can miss the current item of a list, and a toggle can change its name. An automatic check should verify these independently.

### Required closure

1. Research available inference and interactive agent designs against local hardware. Compare measured outputs, resource use and offline behavior.
2. Integrate and verify the streaming desktop engine, UI, cancellation and conservative capability policy on isolated real apps. Observe goal postconditions independently of internal decisions.
3. Exercise an independent set of unseen tasks after freezing each candidate. Return to implementation on substantive defects. Include concurrency, cross-window transitions, negative cases, privacy, restart and unattended idle tests.
4. Verify the installer, package content, ordinary windowed startup, shortcuts, installed registration, removal and clean reinstall. Leave the verified installed build available. Keep release locations and evidence here. Final reporting must distinguish verified capabilities, unresolved failures and physical checks reserved to the owner.

### Integration log · 03:00 local

The application exists in the working tree. Start from src/imperio_desktop.py, desk_session.py, desk_intent.py, desk_ground.py and desk_actions.py. The speech worker stays available and the understanding model can be unloaded. The installer uses a signed PSF windowed host in bin, an isolated path configuration and a WiX MSI. Windows Code Integrity refused a custom PE and Inno's temporary installer. No security change. Production installation still pending. The tray and two overlay positions are committed. The independent worker froze 20 unseen cases under .local/independent prior to testing.

Run the development checks with .local/py/python.exe -B -X utf8 -X faulthandler and one src/check_desktop_*.py script. Never use personal data. Native UIA Chrome tests succeeded without debugging or forced renderer accessibility. The caption update lagged UIA by over 100 ms. Separate tests with a temporary Explorer folder, Chrome, maximize, restore, minimize and Calculator passed after adding a fallback to focus only the single new matching launch window. Do not exercise an existing personal Settings or Calculator window.

First synthetic flow through the actual bounded ingress, GigaAM, q4b and ordinary Chrome observed a tab switch 657 ms before speech ended, followed by verified bottom. New tab and return worked after speech. Another request moved only a little instead of going to the top. An in-flight ordinal correction failed. Maximum observed audio age 189 ms in that six-request series. The first model prompt also accepted a hypothetical command. Do not release this baseline. Compare grounding and semantic representations, correct the failures and prevent stale work on continuation. The two-slot model server is being integrated to avoid evicting speech context during scene reasoning. Renderer latency, postcondition handling, safety, transition cancellation, independent acceptance, stability and actual installer verification are still open.

## Reference check

[Skydive](https://openai.com/index/meet-skydive/) describes native audio and continuous video during work. [MiniSkydive](https://arxiv.org/abs/2612.35593) separates perception from execution and shares context between fast and deliberate work. [Skydive-Neo](https://arxiv.org/abs/2612.36607) reports trained audio adaptation, with materially different hardware assumptions from this laptop. [Skyfall](https://github.com/skyboardsoftware/skyfall) and [Skyfall Desktop](https://github.com/alvarolordelo/skyfall-desktop/blob/main/docs/latency.md) are separate projects. They are references, not bundled dependencies. Direct reads of the three supplied X posts and the supplied YouTube ID were unsuccessful. No phone latency is treated as a measured Windows result. See the [earlier source audit](realtime-research.md).

Use a dedicated [UIA thread](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-threading). Respect [input integrity boundaries](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput). System navigation can address validated [Windows Settings pages](https://learn.microsoft.com/en-us/windows/apps/develop/launch/launch-settings-app) without delegating arbitrary launches to model output.
