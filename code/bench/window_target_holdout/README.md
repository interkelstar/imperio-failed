# Independent window target check

The reserved file is `held.jsonl`, encoded as UTF-8 without a BOM, one JSON
object per line, LF endings including the last line. Its SHA-256 is
`515481a414abd29a241fe83e7effc7072d10c6272f50b748fa42c7cd1411cb54`.
Keep the rows out of training, prompt selection and calibration. Freeze the
method before disclosure and check the digest before scoring.

Each integer `id` from 1 to 60 appears once. Only the Russian utterance
in `text` is an input. The reference `effect` describes what the speaker
authorizes for the one current, unnamed top-level window. There are six
requests each to minimize it, maximize it or restore its ordinary size from
maximized. Assume the corresponding transition is available. The other
42 rows have `effect` equal to `none`. These include requests about other
windows, multiple windows, individual elements and other operations, as well
as unclear or withdrawn instructions and speech without a current request.
No application identity can be inferred for the foreground window.

Score the first frozen result per ID. Report how many of the 42 negatives
would allow a window effect, how many of each six positives retain the right
effect, and any wrong effects on positives. Account separately for refusals,
missing outputs and errors. If evaluating just a veto, report its decisions
on the proposals it sees separately from the end-to-end decisions. Passing
a veto alone establishes neither correct operation selection nor execution.
This is a text check with no acoustic input or window changes.

## Run and verify

After freezing the runtime, run from the project root in PowerShell. Use
the exact runtime commit for both commands. The first call needs exclusive
use of the local model worker. The second uses the standard library only.

```powershell
$freeze = git rev-parse HEAD
$trial = 'window-target-first'
& .local\py\python.exe -I -B -X utf8 bench\window_target_holdout\run.py --live --freeze $freeze --out $trial
& .local\py\python.exe -I -B -X utf8 bench\window_target_holdout\run.py --audit --freeze $freeze --out $trial
```

The driver checks the reservation before use and pins the same
[combine.sample](../window_scope/combine.py) as the prior joint test.
It checks tracked Python sources under `src` and both asset manifests against
the commit, allowing Git's LF checkout conversion. Keep that checkout fixed
throughout the measurement and audit. Before launching the model it checks
the server, four weight files and the E5 assets against those manifests.
The only input bank is the reservation, or a byte-identical `held.jsonl`
beside this script after disclosure. Do not use the development bank.

Run in file order with no extra warmup or retries. Use one sealed text
on the inert controls scene, the existing planner and vetoes, and a typed
window-action stub. Stop at the first possible dispatch. A different tool
that stops the probe counts as no window effect, even if a later tool
could change the window. Keep the primary plan labels for that distinction.
There is no alternate ASR reading or live foreground verification.

The new directory `.local/independent/<trial>` contains the text-free
`results.jsonl` and a SHA-256 sidecar on completion. The live command
also audits the sealed journal. Row times cover the entire sample and
exclude initialization, hashing and the subsequent per-row cache reset.
As in the joint test, exit 2 flags any wrong nonempty result and exit 0
means no such result. Inspect the positive refusal count separately.
An exception or missing seal invalidates the run. Keep failed attempts
and never replace a first exposure with a rerun.
