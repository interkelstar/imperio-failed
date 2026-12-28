# Imperio for Windows · delivery state

## Resumption

Read the owner's FINAL PRODUCT DELIVERY brief at
`C:/Users/kelstar/.codex/attachments/9beb6399-8d4d-49a6-83db-b22a3055f9ca/Pasted text.txt`.
The goal is active in the Codex thread. Work locally on prototype/next.
The starting point of the desktop work was a9d1f61. Keep the older Alpha
and Next entry points intact. Preserve local history and user data.
Use native Windows, PowerShell and the project's .local/py/python.exe.
Do not publish. See [AGENTS.md](../AGENTS.md) for boundaries.

The laptop reports Windows 11 Pro x64 build 26300, HP OmniBook X Flip
14-kc0xxx, Ryzen AI 7 445 with six cores and twelve threads, Radeon 840M,
NPU Compute Accelerator Device in OK state and 24,439,604 KiB visible RAM.

## Current state · 28 December 2026

**Daily use has not passed acceptance.** Start with the
[delivery record](desktop-delivery-results.md) for the independent
tests, unexpected actions and capability gaps. [Earlier work log](delivery-history.md)
contains the chronological development evidence and [source review](delivery-history.md#reference-check).
Check [installation](installation.md) for active media and package history.
Only one host, model stack and input owner at a time. Never use personal
profiles, documents, microphones or real user keys for development.
The [interface](interface.md) describes the tray, gestures, settings
and the owner-only physical checks.

### 16:07 local

[0.2.16](installation.md#installed-upgrade-to-0216) from f7da10b
is installed and verified. Source, MSI, registration, installed
inventory, icons, settings preservation and previous product removal
passed. The correct directory is .local/delivery/release-uhl18m6h.
The primary evaluator has exclusive control for its synthetic trial.
Do not install the earlier release-hl92p2vi with the same version,
withdrawn after reproducing a preflight race. Preserve
release-htcwrq7r/setup as the base for the historical cabinet archives.

Keep the two independent reservations separate. First the primary
series faa378f6e9220d8533475c9c72b2a87c19fad284c7ad0b87d3d14e432202bab2,
then a second synthetic voice series
92c3e7d98f84fa505b275278aa07b7fad0b267d6d3697972988f15df6a5cad2c.
After both, repeat installed application, error, offline, ordinary
startup, idle and known PCM regressions. Preserve failures and distinguish
installed EXE trials from tests importing installed modules.

## Evidence map

* [Voice](desktop-speech.md), [latency](desktop-latency.md) and
  [interruption and dispatch](desktop-safety.md) include failures of
  early proposals, negative cases and the corrected motion preflight.
* [Local inference](desktop-engine.md) and [alternatives](desktop-alternatives.md)
  cover accelerated trials. The installed model runs on Radeon through
  Vulkan in automatic mode with a CPU fallback. Neither the [NPU speech
  experiments](../bench/omni/README.md) nor trained CPU probes have
  permission to act.
* [Postconditions and targets](desktop-ranking.md),
  [editing a goal](../bench/edits/README.md) and [structured
  answers](../bench/structured/README.md) separate locating a source
  from answering a question. Additional experimental readers can
  still select the wrong cell or an ambiguous record. Keep them out
  of the installed runtime.
* Begin code review at src/imperio_desktop.py, desk_session.py,
  desk_intent.py, desk_ground.py and desk_actions.py. The speech
  and model owners are independent. Watch UIA lifetime, current
  speech and scene, focus, packet age, postconditions and termination
  of every child. Leave the 850 ms audio-age budget intact.
