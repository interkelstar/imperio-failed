# Dry preflight under synthetic PCM

Follow-up to the [historical comparison](witness.md), frozen before
opening the independent 16-row reserve. The UTF-8 Python literal has
SHA-256 `591963121d5ab622df2c54886b684bc225156c70ef4a6e1af881c09a4de2899a`.
The [driver](witness_desktop.py) reads only the pinned bytes after the
method commit. The inert checks never read the reserve.

## What is measured

Compare retention of one or seven publications, using the same real
GigaAM decoder, MiniLM and E5 ranking, attribution filters, concurrent
plan and speaker batch, title stability and current speech conditions.
Each utterance runs once per mode, reversing the order on alternate
rows. Prewarm the same four public prefixes in the five-sequence
Vulkan context before every case. The controls differ only in retention.
Each uses freshly paced 40 ms frames, including a final zero-padded
packet where necessary. Reuse identical PCM in memory. Each of four
groups shares the first rendered clip across continuation, withdrawal
and correction. A reported utterance is the fourth control. Join clips
with 0, 100, 200 or 300 ms of silence after trimming at 10 ms resolution.
Measure correction onset at the first sample of clip two. The scheduler
receives no future text, answer, clip boundary, correction flag or gap.

This is a developer experiment on the frozen 0.2.21 release payload in
`.local/delivery/release-1gk_y5sv/app`. Its interpreter and desktop modules
are pinned to the inventory. This keeps changes in later working sources
out of the speech, access and preflight paths. It is not a run of the
installed GUI. The driver deliberately does not start the normal decision
thread. It uses the actual decoder, packet queue, watchdog and observation
apartment. It replaces the scheduling and ranking workers. Speculative
proposals are confined to one still-current, unselected tab. Require
the exact speech revision, turn, acoustic epoch, foreground, fixed strip,
both title encoders, no competing title, all applicable preview vetoes,
a complete earlier plan containing only one tab and its own timely A.
A fresh A and tab callback can start a read-only check before the plan
tail has completed. A subsequent conflicting tool or veto cancels it.
No post-release planning or action is credited.

Chrome uses an isolated profile, local static pages without scripts,
the existing trial mutex and a lifetime job. An unrelated input event
or foreground loss during the trial invalidates it. No keys, microphone,
mouse, real browser profiles, tab selection or window focus instruction
are used. If Chrome initially activates another slot, relaunch a fresh
profile with those two launch positions exchanged, log the resulting
permutation and score against the original indices. Both modes use the
same actual arrangement. Check all names, the selected page, window
and document before and after each trial. The browser is closed by the
fixture owner. A separate dry calibration per strip times preflight on
the first unselected item after both trials, outside the speech score.

The [read-only adapter](witness_boundary.py) gives execute only a dummy
Select that raises. It resolves the original UIA pattern, preserves the
provider checks, refreshes the strip, verifies the identity and aborts
in the attempting callback after the last guard. Only this timestamp
counts. Queue admission and issued are earlier. Record both reads and
provider timings, all speech publications, cancellation, packet age,
queue delay and all candidate boundaries, even erroneous ones.

A correct boundary must match the final target and precede the end of
speech. Report pre-first-clip completions separately as premature. For
a replacement require the corrected target after onset of clip two.
Any boundary on withdrawal, report, superseded or wrong destination,
invalidated or late request is adverse. Record revoked preflights even
when the final boundary was prevented. A packet at or beyond 850 ms,
missing episode or incomplete journal invalidates the run. Reject
promotion on any erroneous boundary or absence of new timely correct
opportunities. A positive result could justify a separate controlled
experiment only. This study measures no effect, successful task or paint.

## Reproduce

Only the check is inert. Live requires exclusive desktop, CPU and GPU.

~~~powershell
& .\.local\py\python.exe -I -B -X utf8 bench\batched\witness_desktop.py --check
$log = ".local\dry-$([guid]::NewGuid().ToString('N')).jsonl"
& .\.local\py\python.exe -I -B -X utf8 bench\batched\witness_desktop.py --live > $log
if ($LASTEXITCODE -ne 0) { throw 'Incomplete study' }
& .\.local\py\python.exe -I -B -S -X utf8 bench\batched\witness_desktop.py --audit $log
~~~

## Initial technical failure

The first attempt on a6e960a with d9be64e exited 1. The equality
assertion in `check_frame` at line 254 failed when the first trial
returned to the observer at line 239. The same fixture had passed
the initial check. The code compared the window, caption, ordered
tab identities, labels, selected flags and visible document identity
and name. The assertion did not identify which field changed. The
[incomplete journal](evidence/dry-startup.jsonl) is preserved with
SHA-256 `4bb1484099e2eeefaabfef2c473279a2a57e9a666fbc1e15eea8078de88babe2`.
It contains only inventory, placement and model metadata. No scored
trials or calibration records were emitted. It cannot be used to
claim either success or absence of adverse opportunities.

For the technical retry, leave four fixed seconds after the first
successful UIA read and verify all initial labels and the intended
selection again before establishing the baseline for both modes.
This tests whether initialization had not settled. No capture is
in progress then. The scene equality assertions before and after each
trial remain exact. A failure now logs which categories changed without
logging their values. Keep all original inputs, clocks, guards, order
and score criteria. The reserve was already open when this fixture
change was made.
