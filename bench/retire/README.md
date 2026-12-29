# Planner admission at release

This is a local development experiment on the ten familiar synthetic PCM
recordings in [continuous](../continuous/check.py). Its purpose is to time
the release policy on the same host and inspect any resulting differences in
recognition, attempts and completion. It does not evaluate unseen tasks or
an installed EXE.

## What changes

The runner reads the exact Git blob for `src/desk_session.py` at
`097078f04394a1da6f26ed20a9e2b2c58e4a4f9e`, checks its SHA-256, extracts
only `Session._infer` by AST, and compares it with the current method.
Each arm uses the current speech worker, release and flush notifications,
final checks, executor, backend policy and verifier. Consequently A is
the old scheduler running in today's host, not a reconstruction of every
detail of the old build.

* **A** uses that pinned method without edits.
* **B** checks for release at admission and again before starting the
  planner after the CPU veto. A skipped partial retires the prior witness,
  even if a sealed revision overtook intervening updates before wake-up.
  The ordinary compatibility predicate of an already admitted call is
  unchanged. A race between the check and entering the worker is measurable.
* **C** uses the method on disk in the active runtime. Check the source
  differences before interpreting C as cancellation of running work.

A and B bind the function to one session after the controller verifies its
own foreground Chrome fixture. A scope mismatch aborts the run. The same
[tab PCM instrumentation](../revision/tab_pcm.py) and [controller](../acceptance/controller.py)
still own the single-instance mutex, isolated profiles, synthetic capture,
exact order, allowed actions and independent observation. No microphone,
shortcut listener, user profile, window switching or additional model call.
The experimental methods are never written to the runtime or installed.

## Procedure

Use native PowerShell in the repository. The following source inspection
does not import the desktop, launch workers or open browser windows.

~~~powershell
$py = '.local/py/python.exe'
& $py -I -B -X utf8 bench/retire/measure.py --sources
git diff 097078f -- src/desk_session.py
~~~

Reserve the desktop and model workers exclusively before running a live arm.
Choose the order before the first run. Use a fresh process for each arm.
Keep the power mode, sources and dependencies fixed. The seed is 260158.
Run the following command separately for the chosen letter.

~~~powershell
$arm = 'A'
& $py -I -B -X utf8 -X faulthandler bench/retire/measure.py --live $arm
~~~

A completed run prints the path and SHA-256 of a receipt in
`.local/independent/retire-<number>.json`. Keep that digest along with the
order. A score below 10/10 retains the receipt and exits 1. An exception
without a receipt leaves an incomplete observation. Record that failure
separately. The two journals with the same number use the original
`continuous` and `overlap` formats. No other log is read.

Supply those exact receipt paths in execution order. Multiple runs per
letter are allowed. The first supplied run is the reference for paired
differences. Include every completed run, also those with failed tasks.

~~~powershell
& $py -I -B -X utf8 bench/retire/report.py $first $second $third
~~~

The offline report checks both journal hashes, paired PCM hashes, seeds,
initial geometry and tab order, task schedule, source signatures and
backend. A mismatch prevents a paired comparison. Missing arms are listed.
Single runs are descriptive. A repeat in reverse order helps assess
drift and warm-up.

## Interpretation

The outcome comes from the final continuous scorer. Its two movement
corrections occur after the preliminary overlap record. Preserve the raw
`extra` counter, which also counts the intended second downward move
in c06. Compare native attempts with each expected operation sequence
separately. Missing steps, unexpected or reversed steps, a wrong observed
route, blocked work, consent requests, errors, incomplete audio and effects
on the refusal are exposed independently. The stricter `clean` filter only
narrows the set used to compare completed positive tasks. Print all cases,
including failed attempts, and disclose the common set size.

* Clocks are milliseconds from the same observation origin. Release uses
  the upper end of a bracket around the normal release event. Its width
  is reported. A cancellation setting that event is not a normal release.
  Seal is the last published final ASR, flush marks the end of draining.
  A pre-release seal can give a negative difference.
* Attempt is the executor's `attempting` callback just before native input.
  The earlier `sent` event is still part of the controller's score.
  Change is the first independently sampled caption or position difference,
  even on failure. First and last use the scorer's transition timestamps,
  including its merged motion to the end of a page. Sampling can miss
  brief effects. Neither timing substitutes for the full outcome.
* Names such as `change_release` mean change minus release. The suffix
  `_end` uses the recorded speech end. Ask and token use the first planner
  call begun at or after the final ASR. Missing values stay missing, including
  when the existing planner already covered the seal. Plan publication
  after seal can include a refusal.
* `unsealed_asks` and `unsealed_readers` count starts from release until
  seal, respectively at the planner API and on entry into the serial
  transport reader. Reader entry does not prove a native GPU start.
  `overlap` counts planner time in that interval, including queued time
  and previously started calls. It is not a measured saving. Cache counts
  are optional numerical receipts for the first planner reader after seal.
  The observer forwards the same replies and does not change model parameters,
  leases, cancellation, ownership checks or endpoint validation.
