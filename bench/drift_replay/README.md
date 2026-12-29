# Drift visit diagnostics on installed 0.2.29

This is a repeatable diagnostic after disclosure. It cannot change the
[one-presentation result](../drift_holdout/results.md). Two retitling
pages exposed a correct destination followed by a changed-window refusal.
The control completed a visit and showed an exact passage on a static page.
These are different requests. A difference between them cannot isolate the
effect of retitling.

The frozen subject is 6c635dcd2150cb220bfcdc41d2408c9048b182b5. The
script pins the original inventory, manifest, input seal, synthetic bank,
trial ledger and two older timing helpers. An offline metadata check
audits the original receipts and runs the compact report on all three.
It does not load the application, create PCM or open windows.

~~~powershell
$test = 'bench/drift_replay/replay29.py'
& .local/py/python.exe -I -B -S -X utf8 $test --check
~~~

## Live diagnostic

Only run in an exclusive desktop window with Imperio and local inference
services stopped. Leave physical input alone. The following command runs
three presentations. Repeat keys in the same list to keep one warm Host
and use a new disposable Chrome profile for every repetition.

~~~powershell
$python = "$env:LOCALAPPDATA\Programs\Imperio\.local\py\python.exe"
$inventory = (Resolve-Path .local/delivery/release-a5uv7gci/installed.json).Path
$sha = '6d2a40e157ac7014022701417bd7f3a848b0e544c50d17b5556eab6166525ed4'
& $python -I -B -X utf8 $test --run $inventory $sha --backend auto --keys b2710 b2714 b2724
~~~

The supervisor checks all installed files. The installed windowed EXE
checks runtime and service identity again, takes the input mutex, rerenders
the full original bank for the deterministic selection sequence, and
verifies the selected PCM and fixture bytes before each gesture. The
original observer, Ctrl tap adapter, hold watchdog, focus and effect gates,
physical checks, and role proof are active. Capture has a synthetic source
and the microphone constructor is forbidden. No Qt board requests, new
approvals, global keyboard input or persistent settings are used. The
optional cpu and vulkan backend choices affect only the temporary test
preferences. A backend comparison needs separate processes.

The supervisor prints a new .local/drift-replay-* directory. Recheck
the resulting manifest, callbacks, service sequence, inputs and timing
records offline by substituting the reported path.

~~~powershell
& .local/py/python.exe -I -B -S -X utf8 $test --audit $output
~~~

## Interpretation

* Each line in receipts.jsonl has a zero-based sequence index, gesture,
  input hashes, compact independent result and timing. The result uses
  page positions, per-presentation document numbers and title versions.
  Check final_matches_baseline alongside flags. Equality to the first
  transcription and equality to the spoken request are different tests.
* In timing.events, follow sent and observed, remember, inputs and
  visit_strip in chronological order. A false rebound means the strip
  was unchanged. A true rebound means revalidation succeeded. An exception
  is separate. An empty visit list means this code path was not reached.
  decision_site is the installed _decide line invoking the inner check.
  The probe never requests extra snapshots or calls the validity callback.
* Inspect refusal.sites with its surrounding exception, ground, pin_visit,
  confirm_visit, execute and recheck events. Some refusals are caught and
  recovered. The first refusal alone does not establish the terminal cause.
  The printed source lines refer to the pinned installation. Input flags
  and scene comparisons are retrospective and cannot authorize an action.
* Scene tokens are local to the gesture. timing.arrival identifies the
  verified tab destination snapshot. timing.profiles reports field names,
  row positions and comparisons to that frame, including the mirror
  predicate. A missing named receipt or profile is distinct from a
  detected change. Raw scene names, identifiers and model text are excluded.
* Times use the Host clock relative to activation. Instrumentation may
  change scheduling. Compare the independent title and content samples
  with the internal timeline on the **same run**. Confirm that the second
  operation, if any, reached the intended document. A repeat cannot prove
  which internal guard fired in an earlier uninstrumented run.
