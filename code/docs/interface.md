# Imperio desktop interface

The installed app lives in the Windows notification area. Click the orange waveform to open settings. The context menu also offers model management and exit. Closing the window keeps the app in the tray. On the first successful speech startup a short, non-activating hint introduces the shortcut and Esc. If speech fails to start on this first run, a brief notice directs the user to settings. The app does not open a dashboard automatically.

## Final answer delivery · development after 0.2.29

The verified text and the full visible frame are separate results.
902e451 holds the navigation history in the host until the current
presentation token, live source, scope, complete paint and exposed
overlay agree. It never waits on the event loop. Interruption,
replacement, expired presentation and failure to fit cannot confirm
delivery. The pending record has no copy of the spoken request or
the answer. The visible overlay itself must still hold the text while
showing it. Exposure cannot establish that a person read it.

The [development Qt check](../bench/revision/final_display.py) in
.local/independent/drift33/dfinal.txt observed the complete capsule
at 328 ms and the upper overlay at 344 ms using a synthetic answer
and controlled host above an owned blank label. Cancellation and
insufficient area were rejected. The separate [Chrome handoff](../bench/revision/answer_handoff.py)
in dguard.txt presented once over the unchanged source and zero
times with a same-caption switch. This last test checks subscription
continuity, not complete rendering. Older historical studies cannot
establish the new host delivery condition.

## Rejected presses and shortcut editing

The [synthetic event check](../bench/revision/key_edges.py) used the
0.2.26 interpreter and installed imports, a mock activation callback
and no physical input. Eighteen variants triggered unintended start.
For example, pressing Shift and then F8, releasing Shift and holding
F8 for a repeat could start capture. The default mixed gesture could
latch after a quick release of the original key. Modifier releases or
active presses during shortcut editing also crossed the dialog boundary.
See .local/independent/originalkeys29.txt. Leave 0.2.26 closed.

The correction in 0.2.27 binds even a rejected configured key to its
original make until a break. The editor follows physical state with
activation disabled. A key held during registration, a reset or a
change in shortcuts needs a break. A watchdog cancellation cannot
release a repeat into the next gesture. If the system loses a
release, the first subsequent deliberate press may also be ignored
until its release. The current [modifier state](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getasynckeystate)
can veto activation when it disagrees with raw events. Neither a
sample nor an editor event can activate capture. The check uses only
the high bit. No arbitrary typed character sequence is tracked.
The original six synthetic tests and four additional tests passed
in development, including positive matching modifiers, the Copilot
chord and a watchdog interruption. Physical behavior is untested.

The [independent audit](../bench/revision/activation_audit.py)
then found two remaining cases involving a lost key release.
Typing a configured letter outside its chord must still cancel
another gesture. Missing Shift up must not permanently suppress
subsequent F8 gestures. Rejected makes now continue to cancel and
the watchdog stays active while a modifier remains down. The
four independent audit tests passed with synthetic states.

Before ordinary launch on 0.2.27, the installed interpreter and
payload passed all ten synthetic edge tests, all four independent
activation cases and twelve gesture and preference checks. See
.local/independent/smoke30. No microphone, real shortcut or hardware
was involved in these event traces.

## Input

- The default is F8 with both gestures enabled. A press starts capture on key-down. A tap shorter than 350 ms latches listening until the next assigned press. A longer hold stops capture at key-up. Tap-only and hold-only are separate options. In tap-only mode a regular shortcut works in either release order.
For a mixed-mode tap, release the main key before its modifiers.
Breaking a chord while its main key is still down ends capture in
hold and mixed modes and for a modified Copilot signal in every mode. Esc interrupts pending work. Already delivered actions can remain visible.
- Assign up to four shortcuts through the settings recorder. Press and release an allowed combination before saving. Function keys F1–F11, F13–F22 and F24 optionally take Ctrl and Shift. Letters and digits require both modifiers. Existing applications still receive these keys. Avoid shortcuts already in use.
- Copilot requires a make and break pair in the recorder, either F23 or Win+Shift+F23. The exact observed form is saved. The recorder cannot start capture. No remap, keyboard hook, shell key provider or hotkey reservation is installed. PowerToys, Wispr Flow and Windows can still handle the same input. A physical Copilot signal and microphone behavior remain owner-only checks.
- The Raw Input sink watches the Windows x64 keyboard and mouse button packets. Idle input tracking keeps only modifier state and held activation keys. A mouse click, wheel event, unexpected key, loss of target focus or power event can interrupt a running session. The assistant tags its own injected events. That tag only prevents self-cancellation and cannot grant permission. The watchdog cancels a held activation if key-up is missed.

## Settings and surfaces

Changes apply immediately through a validated, immutable settings snapshot. The file lives under %LOCALAPPDATA%/Imperio/Desktop/settings.json. Alpha and Next settings are separate. A missing or ambiguous selected microphone stays unavailable until the user resolves it. The default comes from PortAudio's current list of WASAPI inputs. After a hardware or Windows default change, use **Обновить** and check the selected input. Hot switching remains unverified. Opening settings never starts a microphone stream.

The model page shows speech readiness and the actual understanding model and device reported by the host. GigaAM v4 speech recognition uses the CPU. The acceleration choice applies to Gemma 4 E4B. Automatic mode tries the Radeon first and permits a CPU retry if the graphics worker exits before startup completes. Explicit processor or AMD Radeon selection requests only that device. The setting is locked during loading and active sessions. A failed save restores the current selection. An older complete preferences file without `backend` loads as automatic, leaving the original file untouched until the next edit. Internal values are `auto`, `cpu` and `vulkan`.

Startup preparation defaults to on. Keeping the model loaded uses several gigabytes of memory and avoids a cold start on the next request. See the [local measurements](desktop-engine.md) for loading times and memory limits. The default idle interval for the understanding model is five minutes. Other choices are 90 seconds, 15 minutes or manual unloading. The tray and settings use the same host callbacks.

Windows sign-in launch defaults to off. On request the installed app creates a per-user Startup shortcut called Imperio Desktop.lnk. It validates the exact target and arguments before disabling the shortcut. No policy or system-wide startup entry is changed.

The translucent speech surface follows the foreground monitor at activation. Its native bounds stay fixed during listening while the painted width, opacity, caret and audio level animate. Both floating and top-edge layouts ignore pointer input. The preview uses synthetic text. Settings scroll horizontally when even the smallest content layout exceeds the available width.

A completion without details fades after 1.9 seconds. For a reading result, the surface expands from its existing edge and wraps the text. Reading time is 1.6 seconds plus 65 ms per character, bounded to 5–28 seconds. If the full text cannot fit, a short space warning replaces it. The host supplies the final window's validity check separately from the retired speech session. The panel checks it before showing the answer and every 45 ms while visible. A failed check, Esc, the next activation, power interruption, Windows session lock or disconnect clears the answer. A missing scope or unavailable session notification subscription prevents display of private results. Neither the tray nor the terminal status cache receives the text.

For a source passage, the application checks the current evidence again before display. A temporary Windows accessibility subscription dismisses the answer on focus, selection, object removal or window title change in the source application. After the session ends the application does not poll page contents. If a provider omits the change event, a terminal answer can remain visible until its display interval expires. During an intermediate reading the active session also checks for changed evidence on each UI Automation refresh. See the [accessibility checks](desktop-safety.md).

In source bc27069 an answer followed by another action has its
own display interval on its source. Capture must finish before
this interval starts. The host checks the same window and evidence
as for a terminal answer. The 5–28 second reading interval begins
after a full frame at target size and opacity. Speech capture is
off. The session remains active for cancellation. At the end,
the controller checks the evidence again while the subscription
is still live. The GUI must hide and clear the answer before the
next operation can proceed. A missing presenter cannot stand in
for an answer. The 30 second limit after release still applies
to the entire remaining plan. A long passage can exhaust it.

When there is no passage or more specific explanation, the short
acknowledgment reports the last verified effect. For example, the
overlay can say “Переключил вкладку” or “Прокрутил вниз”. The message
uses only the type of the observed operation. No title, transcript or
item label is retained for this purpose. The general session status
records whether the proposed steps finished. A missed intention is
still possible, so the interface avoids claiming the whole task is done.

The one-operation confirmation surface leaves the original application active. When a pause opens a prompt during a live session, the prompt shows the microphone state and Esc hint. Finishing capture changes that indicator in place. The application and operation labels wrap even inside long identifiers. The panel refuses control characters, directional formatting and oversized labels. It checks all label and button dimensions and the monitor's available area before showing the prompt and again before accepting a click. For a Qt list row the operation can expressly request a click and warn that the row could open. That permission is distinct from selecting a row through its structural selection API. A click on a confirmation returns a decision to the host for fresh validation. The surface cannot execute an operation itself.

Acceptance requires a matching physical left-button press and release on the same confirmation button, plus its Qt click. The input filter uses the message's original position and checks the window at that point. The pair must have the same device handle, including the zero handle that [Windows permits for precision touchpads](https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-rawinputheader). A fresh pair is valid for one prompt only. A drag ending outside, mixed devices, an expired or incomplete pair, a standalone programmatic button invocation, a focus change or another physical action cannot approve the request. The input check is a guard against accidental activation. It does not isolate a compromised Windows session.

Choosing **Отмена** explicitly ends the active gesture, including
capture. Replacing a card automatically after a speech revision
declines that proposal only. A retired card cannot cancel or approve
the replacement.

## Activation regression after 0.2.22

[Independent review](desktop-ux-review.md) identified a Ctrl-first
release in tap mode that ended capture before the actual primary
break. A synthetic trace reproduced the issue in both the event
state and the GUI callback. For tap-only shortcuts the handler
now retains ownership until primary key-up. This also keeps
auto-repeat suppression and the missing-release watchdog active.
An interrupted key still cannot restart a gesture. Hold and mixed
modes retain their conservative stop on a broken chord, even under
350 ms. Modified Copilot packets retain the conservative stop
until physical acceptance. No mapping was changed.

The offscreen selector and preview both showed the top-edge
position after selecting it, retained it on simulated write failure
and then both switched to the capsule. This checked the actual
paint arguments as well as the checked button and saved preference.
It did not reproduce a mismatch suggested by an older static image.
All 31 offscreen UI and gesture tests passed.

## Independent UI checks

Run the standalone test module with the existing Windows Python environment.

~~~powershell
.local\py\python.exe -X utf8 src\test_desk_ui.py -v
~~~

The tests force Qt's offscreen backend and load local Segoe UI fonts for this process only. They exercise synthetic gesture packets, repeat and cancellation behavior, settings validation, a temporary inert Windows shortcut, both overlay layouts, acceptance, focus loss and timeout. They also cover migration from pre-selector settings, device changes, loading and recording interlocks and a rejected settings write. No real input registration, live microphone or user Startup path is used.

The first visual check of the offscreen backend showed missing glyphs because it enumerated no system fonts. The test process now registers the system font files explicitly. The resulting Russian pages, speech states and prompt were visually reviewed. Adding the first version of the device selector overflowed the default settings page by 22 pixels. The revised 750 by 508 page fits all three choices. Compact windows retain vertical scrolling.

Synthetic pointer checks cover raw packet parsing, a null device handle, time rollover, both orders of raw release and Qt click, a different window at the same coordinates, release outside the button, attempts to reuse a press and a release during review. Both indicator states were visually checked offscreen. These checks cannot establish real model placement, desktop focus behavior, physical key or touchpad routing, or microphone permission.

The original single-line result lost the beginning of a synthetic 192-character answer. A 154-character confirmation with an unbroken identifier also hid its suffix. In the revised offscreen rendering the answer occupied four lines for 14.08 seconds, and the complete identifier was visible. A simulated 320 × 320 work area initially exposed a one-pixel centering error and excess padding. After correcting both, five focused checks passed at Qt scale factors 1, 1.5, 2 and 2.5. Run `src/test_desk_ui.py SurfaceTests` for the isolated surface suite. The native [test](../bench/revision/surface.py) validated the Windows registration, two real windows, actual caption replacement and simulated lock and selection events. Focus across monitors and a real Windows lock remain untested.
