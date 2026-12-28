# Development CPU comparison

This separate entry point runs the development Host with the working tree's
interpreter, code, libraries and local assets. Use the existing
[installed replay](README.md) for the installed EXE. An outcome from this
adapter is never an installed acceptance result.

The following only checks paths, sealed data, adapter syntax and the schedule.

```powershell
& .local/py/python.exe -I -B -X utf8 bench/estuary_replay/dev.py --check --keys b853 b858
```

For an actual comparison, first obtain exclusive control of the test
desktop and models. Keep the desktop runtime sources unchanged across
conditions. These commands start three separate resident Hosts sequentially
and apply the same order within each. Stop on any technical failure.

```powershell
$python = '.local/py/python.exe'
$test = 'bench/estuary_replay/dev.py'
$order = 'b853', 'b858', 'b858', 'b853'
& $python -I -B -X utf8 $test --run --backend cpu --keys @order
if ($LASTEXITCODE) { throw 'Baseline failed' }
& $python -I -B -X utf8 $test --run --backend cpu --skip-engine-prepare --keys @order
if ($LASTEXITCODE) { throw 'Engine comparison failed' }
& $python -I -B -X utf8 $test --run --backend cpu --skip-evidence-prepare --keys @order
if ($LASTEXITCODE) { throw 'Evidence comparison failed' }
```

Compare to the installed CPU run using the same key order. Match input
hashes, source digests, actual backend and position within the Host.
Match repeated keys by occurrence. If repeating the three conditions,
reverse or rotate their order to check for drift. Inspect all attempts,
including failed activations and incomplete recordings.

The dev child checks its isolated search path and interpreter. After checking
the Estuary seal it relocates the single app root assignment in a private
in-memory copy of the Marina adapter. Its normal interpreter, module path,
Chrome, input ownership and scope checks still run against the selected
root. The shared controller uses the same transient preferences, private
gesture callbacks, mic block, PCM reconstruction, protected action path,
disposable profiles, corrected independent observer and judge. The dev
manifest identifies the actual Python executable and source hashes. A
source change during the run invalidates the comparison. The dev runtime
does not attest equivalence of its native dependencies to the installed
inventory.

In the ignored `.local/estuary-dev-*` directory, `request.json` identifies
the chosen condition. The additional `engine_warm` and `evidence_warm`
intervals in `diagnostics.jsonl` count only calls directly from
`Session._prepare`. The two skip switches are mutually exclusive. Skipping
returns the normal no-work value and leaves foreground evaluation, ranking,
verification and all other callers untouched. The ordinary `prepare` span
still measures executed Engine.prepare calls. Evidence intervals report
the size of the gesture cache before and after each call. A warm call can
return without populating the cache. Zero skipped calls means that the
requested intervention did not run for that gesture.

Neither a time overlap nor an improvement on a small number of repeated
inputs proves the cause of an intermittent stale packet.
