# Does an instrumented title affect finding a fact after a switch?

The [installed 0.2.23 comparison](results.md) found two complete
answers on plain titles and none on instrumented titles. One pair
matched the planned operations, transcript and input exactly.

This is a development comparison on disclosed inputs. The independent
acceptance records, controllers, frozen scoring rules and installed
application stay unchanged.

The [steps study](../../docs/desktop-steps-holdout.md) recorded b523
selecting the correct page and stopping before a reveal. Its browser
caption changed as the scroll range grew while the position remained
zero. The [atelier study](../../docs/desktop-atelier-holdout.md)
recorded a similar range change in b455. The question is whether
writing these measurements into the page title changes outcomes.

## Design

* Run four requests for facts below the fold on another tab. The
  planned order is b523 marked/plain, b516 plain/marked, b523
  plain/marked, b455 plain/marked, b461 marked/plain. b523 has two
  paired comparisons with reversed order. All ten trials count.
  Selection alone is incomplete. Report the first observed change,
  position, role of the selected page, execution and answer separately.
* Use the original private browser fixtures in both arms. In freshly
  generated files only, the plain arm replaces the single title
  assignment with evaluation of the same expression via `void`. The
  page keeps its ordinary title. The marked arm retains all original
  bytes. Record per-page original and actual SHA-256 hashes. This
  compares both the initial presentation and later mutations of the
  numeric title. It cannot isolate those two effects.
* In both arms the same read-only UIA observer verifies foreground
  PID, tab order, selection, matching native and document title,
  vertical scroll percentage, full paragraph bounds and exact
  sentence. At the centre of that sentence, require the owning
  top-level HWND and the same accessible element or an inline child.
  The Qt overlay must be exposed with the verified answer through
  the 900 ms sample. UIA observations remain on their own COM
  apartment. The panel can reuse a hit only for 250 ms on the same
  page. Fail a positive score on any observation gap of 500 ms or
  more, or a tab trajectory differing from the caption history.
* The position in `independent` uses millionths of the UIA scroll
  range. The position in `uia_changes` uses UIA percentages. Only
  `raw_labels` can contain the instrumented CSS pixel counters. These
  numbers do not establish position or answer visibility. The watcher
  may miss transitions between polls. There are no screenshots,
  debugging APIs, network endpoints or remote resources in this test.
* One installed windowed host per study runs the original synthetic
  adapter with the original tap/hold gestures. Preserve the controller's
  microphone prohibition, focus and process checks and refusal of
  browser approvals or external operations. Use a fresh disposable
  profile on each activation. Render the original speech stream once
  in the original order per study and retain the four selected inputs
  in memory. Before activating, compare audio length, take metadata
  and SHA-256 of the entire padded waveform against each published
  request. Both arms receive the same bytes. Capture no personal data.
* The supervisor checks the specified installed inventory hash and
  every listed file before a scored run. Each child rechecks bin,
  sources and the Python host files. Record source and harness hashes,
  model, backend, product and executable identity. No app or model
  changes between arms. This small, nonrandom development sample
  cannot establish general accuracy or rule out inference variability.

## Running

Use native Windows PowerShell from the repository root with exclusive
desktop, input and accelerator ownership. Verify the per-user release
and replace the inventory path and SHA-256 below for any different
build. The probe checks the centre hit on an initially visible sentence
from each fixture in both arms. It does not activate the subject, open
an audio device or synthesize speech. A fresh ignored result directory
is printed by each command.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs/Imperio/.local/py/python.exe'
$inventory = '.local/delivery/release-17gcnvvq/installed.json'
$expected = '2b9684c3bc328e01640755537edddfcdee848c3d0fed7490d118e60d890bc92a'
& $runner -I -B -X utf8 bench/stable_observer/paired.py --probe $inventory $expected
if ($LASTEXITCODE) {throw 'Inconclusive UIA probe'}
& $runner -I -B -X utf8 bench/stable_observer/paired.py --run $inventory $expected
if ($LASTEXITCODE) {throw 'Incomplete comparison'}
```

Audit the scored output without a desktop, model or installed subject.
Supply the directory printed by the scored run as `$result`.

```powershell
.local/py/python.exe -I -B -X utf8 bench/stable_observer/review.py $result $inventory $expected
```

Do not treat a successful launcher exit as a passed case. The audit
prints each receipt, execution entries, confirmation status, visible
route, answer timing, title sample count and maximum UIA gap.
