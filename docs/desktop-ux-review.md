# Desktop UX review · 28 December 2026

Sections 6 and 8 of the delivery brief. The five interface modules and
[interface guide](interface.md) at 01cb577 matched the 0.2.21 source
revision 7c42d33. This review used source and 15 earlier synthetic PNGs.
It did not inspect the installed files, run the app or observe live input.

## Activation issue

**The release order can end a tap.** With Ctrl+F8 assigned, press Ctrl,
press F8, release Ctrl after 80 ms and release F8 after 110 ms. In
[Gestures.feed](../src/desk_keys.py#L49) losing a required modifier
ends capture immediately. Releasing F8 first instead consults the mode
and elapsed time. Only the latter order leaves listening latched in
tap mode or a short mixed-mode press. [Panel.key](../src/desk_ui.py#L259)
forwards the release. A user can therefore lose the beginning of a
request despite following the activation guide. This is a static trace
of a configured chord. The default unmodified F8 lacks this ambiguity.

Exercise both release orders in all three modes, including the 350 ms
boundary. Classify the first break of the chord once. A hold must stop
on that break. Verify that a subsequent key-up cannot end a latched tap
and that Esc still interrupts immediately.

## Visual evidence

* The five local `.local/desk-final-*.png` settings pages have a clear
  Russian hierarchy, visible selection and consistent spacing. The
  four-shortcut example leaves the Esc hint near the lower edge.
  `desk-final-2.png` shows the capsule selected below a top-edge preview.
  Current [preview](../src/desk_surface_settings.py#L256) and
  [selector](../src/desk_surface_settings.py#L395) read the same preference.
  Check their agreement after a real selection and a failed save before
  treating the old image as a current defect.
* `desk-final-3.png` shows an obsolete Qwen/NPU example. The six
  `.local/desk-accel-*.png` views show Gemma, device choice, loading,
  failure recovery and compact scrolling. They illustrate the controls,
  without proving runtime model placement or successful recovery.
* The four `.local/desk-overlay-*.png` images show legible top-edge
  states with little clutter. Listening and processing share orange
  bars. The caret is the clearest static difference and disappears for
  empty text. [Overlay](../src/desk_surface.py#L147) also changes the
  waveform and animates the painted bounds on a 16 ms timer. A still
  cannot demonstrate smooth frame delivery or reliable recognition
  of when the microphone has stopped. These images do not show the
  current floating capsule in use.

## Acceptance boundary

The [tray and panel](../src/desk_ui.py), [settings](../src/desk_surface_settings.py)
and [preferences](../src/desk_preferences.py) cover both overlay positions,
three gesture modes, multiple shortcuts, input selection, warm-up, idle
unload and optional sign-in. Raw Input passes keys through. A Copilot
binding in a synthetic image proves neither delivery of the physical
chord nor coexistence with another key owner. These materials cannot
establish live capture, cancellation under load, actual effects or
complete user intent. They do not support daily-use sign-off.
