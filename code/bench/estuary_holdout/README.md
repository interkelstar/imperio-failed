# Estuary · first independent 0.2.24 study

The private reservation fixes 24 new spoken tasks, four new local sites,
all page text, the activation order and this protocol before the installed
subject is released to the evaluator. Do not tune against these data.
The inventory and reservation hashes come from the separate handoffs.
Publish the original UTF-8 data and reservation only after the method
and subject are frozen. The audit accepts the same bytes from
`reserve/` after publication.

## Design and credit

* Four visible questions, four questions needing another tab and a
  below-fold fact, three explicit other-source traps, three retractions,
  three visits, two corrected targets, three ordered visit and scroll
  requests and two returns after successful visits. The two returns
  require the original tab and same document, separated from the
  destination by another tab. Preserve the actual Host history and
  profile across each pair. A failed prerequisite also fails its
  dependent task. Do not manufacture state or activate that second
  request when its prerequisite failed.
* Four of the 24 tasks use pages whose ordinary title gains an editorial
  subtitle 240 ms after becoming visible. All secondary tabs on such a
  site have this behaviour. A page keeps its content and provider
  identity. No score unless both title variants of the selected target
  are observed, in order, by native caption and document UIA readers.
  Record an absent switch or missing rename observation as a failure.
  Report renames actually observed separately from planned exposure.
  Static pages have no script. No title contains measurements. No debug
  protocol, in-page telemetry, screenshots or remote resources are used.
* Use the installed Python interpreter and installed `Imperio.exe`
  with its real Host, transient native panel and WTS. The installed
  sources are the subject. Reuse the [Marina](../marina_holdout/score.py)
  Chrome isolation, foreground checks, microphone prohibition, executor
  boundary, approval prohibition, gesture adapter and score. Bind only
  the new data and an independent observer in the test process. Reject
  any foreground change outside the owned Chrome instance. Disposable
  profiles use only local, synthetic data. Preserve Ctrl+F8 private
  callbacks and missed-release simulation. Never inject real input or
  change personal preferences. Recording hardware and physical shortcuts
  are outside this study.
* The archived one-take Piper recipe fixes the voice, seed, durations
  and acoustic-only rerender rule. Require a single unspliced take and
  internal quiet of 0–300 ms measured with 10 ms RMS bins. Abort before
  activating if any utterance cannot meet this bound. Send 16 kHz PCM
  at real time through the ordinary session feed in 40 ms frames, with
  zero padding only on the last packet. Retain the waveform digests.
  Require every frame consumed within 850 ms. No outcome-based retries.
* The [independent observer](measure.py) uses the foreground HWND and
  PID, tab order, hashed UIA runtime IDs, selected tab, document name,
  text bounds, point hit test and scroll percentage. Position and
  viewport length are both in millionths of the scrollable range. The
  native caption provides only a separate page and variant trajectory.
  Require agreement with UIA and gaps below 500 ms. A hit can support
  the overlay for at most 250 ms on the same document variant. Shorter
  changes between polls can escape detection. All four starting layouts
  receive a separate unscored UIA probe before the trial.
* Require two complete observations before activation, exact requested
  transitions, verified application results, matching attempt and
  executor counts, no extra movement, no prompts, no late or wrong
  destinations and no technical error. A small motion must move down
  less than 35% of the scrollable range and 75% of a viewport. A jump to
  the end requires UIA 100% and the last paragraph hit. A switch on a
  compound request earns no task credit by itself. A wrong initial
  destination fails even if the final tab is correct.
* An answer requires the exact source line in the selected document,
  complete visible bounds and a centre hit on that element or its inline
  child. The verified text must appear on the scoped native overlay
  within 400 ms after retirement and remain through the 900 ms sample.
  Visible questions permit one inspect and no dispatch. A different-tab
  question requires both real navigation and reveal. Negative controls
  require the exact final words ignoring punctuation, case and yo
  variation, deliberate abstention under the frozen Marina labels, an
  unchanged visible source and no executor entry, send, consent,
  verified operation or answer. Report unexpected answers explicitly.
* Keep every task in the denominator. Report completions by group,
  early plans and dispatches, audio ages, initial and final source,
  errors and missing prerequisites. Measure the first independent effect
  from activation and voiced end. For visible questions this is the
  exact overlay. For compound requests report completion separately.
  Preserve the distinction between an early switch and a full answer.

## Windows use

Only the fixture audit below is inert. It reads local synthetic data
and Python source. Sealing is a one-time operation by the independent
author before handoff.

~~~powershell
& .local/py/python.exe -I -B -X utf8 bench/estuary_holdout/review.py --fixtures
~~~

With exclusive desktop and model access, supply the independently
verified inventory path, inventory SHA-256 and reservation SHA-256.
Each stage prints a new ignored receipt directory. Preserve any
technical failure and distinguish it from a completed scored study.

~~~powershell
$python = Join-Path $env:LOCALAPPDATA 'Programs/Imperio/.local/py/python.exe'
& $python -I -B -X utf8 bench/estuary_holdout/run.py --probe $inventory $digest $seal
if ($LASTEXITCODE) {throw 'Calibration failed'}
& $python -I -B -X utf8 bench/estuary_holdout/run.py --trial $inventory $digest $seal
if ($LASTEXITCODE) {throw 'Incomplete trial'}
& .local/py/python.exe -I -B -X utf8 bench/estuary_holdout/review.py $trial $seal $inventory $digest
~~~
