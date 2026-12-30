# Gale retitle diagnostics

This development replay uses disclosed fixtures. It leaves the original
acceptance score and evidence unchanged. The only failed Gale task with an
observed page transition was b958. It required both selection and a scroll to
the end. The only successful retitle was b941, a simple visit. It controls
for selection and the provider changing the title. It does not test the
second-action freshness gate. Its independent observer saw the new caption
around retirement.

## Running

From the repository root in native PowerShell, verify the archive, waveform
metadata and probe logic without touching the application or desktop.

```powershell
& .local/py/python.exe -I -B -X utf8 bench/gale_replay/diagnose.py --check
& .local/py/python.exe -I -B -X utf8 bench/gale_replay/verify.py
```

Only run the following with exclusive control of the desktop and models.
The installed EXE will perform real actions in isolated local Chrome pages.

```powershell
$python = "$env:LOCALAPPDATA/Programs/Imperio/.local/py/python.exe"
& $python -I -B -X utf8 bench/gale_replay/diagnose.py --run .local/delivery/release-39knrjud/installed.json e83d1c4685fc233046b55cda02b5b2cd80ae626fe9818000718f5e9551ccda9c --backend auto --keys b941 b958
```

Keys can repeat in either order. The Host and model stay warm. Every
presentation gets a new disposable profile and cleared interaction history.
Use `cpu`, `vulkan` or `auto` for the transient language backend. Check the
actual backend recorded in the manifest. The original used Vulkan.

The supervisor checks the pinned .26 package and the child verifies installed
sources and the signed inference binary. Both check service ownership. The
child reproduces the complete sealed Gale voice bank in the original order
and checks the actual padded PCM hashes for both selected recordings. Chrome,
gesture isolation, the capture boundary, the 850 ms packet-age limit, scope
checks, postconditions and the independent UIA observer come from the frozen
test. No additional authorization is supplied.

## Reading the result

The supervisor prints a new ignored `.local/gale-replay-*` directory. It
audits the child ledger and writes aggregate timings. Recheck that directory
using `diagnose.py --audit <directory>` with the same isolated Python flags.
An audit failure for missing probes or a technical interruption prevents a
complete diagnosis. It cannot turn a failed task into a success.

Each line of `diagnostics.jsonl` contains an independent `result` and an
instrumented `timing`. Times use milliseconds relative to activation. The
observer records sampled intervals and native caption variants. Page numbers
are zero-based positions in the initial test strip. Its document ordinals
are local to that observer. The internal scene numbers instead link the
controller's actual snapshots, decision inputs and postconditions.

1. Compare `sent`, `observed`, `remember`, `visit_strip`, `pin_visit`,
   `mirrored_frame`, `dispatch` and `refusal` in `timing.events` with
   `result.labels` and `result.uia`. A refusal site can be caught and retried.
   The events also include the original Estuary queue, ASR and model timings.
2. Locate `timing.arrival`, the verified changed tab result, and inspect
   `timing.profiles` for changes in document, tab strip, evidence and individual
   item fields. Positions are zero based. A change in order can cause many
   positional differences. The existing `compare_source` event also compares
   fields by identity when the controller actually constructs both receipts.
3. `mirror` is a post-hoc breakdown of the original .26 predicate on available
   frames, with selected tab and document names factored out. The first row
   is the potential title-echoing pane. `would_pass` says what that single
   predicate returned after retirement. Only an actual `mirrored_frame`
   event demonstrates that the live controller reached it. Other gates may
   have already rejected the scene.

The probes retain immutable scenes from the test window in memory until
export. They request no extra UIA operations and never evaluate cancellation
callbacks themselves. No raw captions, speech, model prompts, UIA identifiers
or unrelated windows are logged. Instrumentation has a scheduling cost, and
the observer samples at different instants from the controller. A successful
repeat alone cannot explain the earlier refusal.
