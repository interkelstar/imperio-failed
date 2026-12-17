# Local Computer Use runtime

## Session ownership

Embedded CPython 3.12 and Qt own the mutex, tray, non-activating overlay and Raw Input filter. Capture runs only during a press. Shared WASAPI or local default, mono 16 kHz, 40 ms frames, bounded queue and 30 s limit. The current session object acts as a generation identifier. Re-press, Esc, intervening keys, clicks, wheel input and loss of focus invalidate work. The confirmation click is exempt. Release closes capture while queued audio drains. Native calls already dispatched may outlive cancellation.

The default mode bypasses commands.py. Unrestricted Vosk produces partials. Whisper base int8 revises the utterance on CPU from an in-memory buffer. During speech a worker snapshots the active HWND and starts the local NPU model. If time permits it computes a provisional target from the partial. Only a fresh plan from the final utterance can request execution. The original reversible early execution path remains available in Quick commands. General-mode execution still waits for final recognition and approval.

## Observe → understand → plan → act → verify

- **perception.py** walks the UIA control view in a worker COM apartment. It records hierarchy, roles, names, bounds, enabled, checked and selected states and advertised patterns. The walk is bounded at 140 nodes and depth 14. Password elements are skipped. Known password or truncated trees disable image capture. Custom-rendered secrets cannot be detected reliably.
- **local_ai.py** starts FastFlowLM on a random loopback port, checks listener ownership before sending inference requests and discards server output for normal sessions. No external API or proxy. The controller serializes model use and closes the process after each session's inference work. Repeated cold starts are costly.
- **agent.py** asks Qwen3.5 to decompose the user utterance independently of screen content. For each of up to four operations it asks the model to select a control from the current observation. Only one exact, case-insensitive, unambiguous name is eligible. Screen strings supply data only. Model output never becomes a shell command or code. Prompt instructions alone cannot prevent prompt injection.
- **controller.py** obtains a fresh click approval per proposed control. The worker rechecks foreground window, PID, full snapshot and cancellation, resolves a fresh UIA pattern, issues Toggle, Select or Invoke and polls for changes. Reject duplicate names, stale approvals and repeat actions. A toggle must change its state. A generic delta does not prove semantic success. There is no autonomous permission for consequential work.
- **Visual path.** PrintWindow captures the bound window in memory. Qwen3.5 answers image questions. Deixis runs in a separate CPU process on a PNG pipe and returns normalized coordinates. The overlay displays a proposed marker. A missing first UIA match can request explicit permission for visual fallback. Compare both UIA data and image bytes before displaying results. Animations can invalidate a result. Blank or protected surfaces remain a limitation.
- **Isolation.** Automatic approvals live in test harnesses and require their own spawned fixture PID and foreground window. Production has no unattended generic action switch. The local inference runtime trusts installed binaries and the machine's user account. Never use it on sensitive workflows without stronger policy and isolation.

## Remaining engineering risks

Large trees require cached properties and event subscriptions. The bounded walk may omit the relevant subtree. Identity by window plus snapshot cannot rule out every race. Screen labels can be deceptive, a model can hallucinate and a changing UI can defeat pixel equality checks. CPU grounding incurs interpreter and model startup. Keyboard make/break and microphone timing need physical tests. Signed MSIX activation and optical or DOM extensions are separate future projects.
