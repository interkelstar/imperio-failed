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

## Completed technical retry

**Keep the retained witness out of the application.** Method 1456506
completed all 32 paced trials on the same 16 independent utterances.
The [unaltered journal](evidence/dry-witness.jsonl) has SHA-256
`1b6132c0e9ff95d542cc1405a43f53cc3ce568f3c9d8a16304c0d040020aefb8`.
The fixed audit exited 0. Neither horizon produced a qualifying earlier
proposal, joint batch, speech-triggered UIA check or pre-Select boundary.
Zero adverse boundaries with zero opportunities cannot establish safety.
The retention policy never had a witness to retain, so the small timing
differences between modes cannot be attributed to longer retention.

~~~powershell
& .\.local\py\python.exe -I -B -S -X utf8 bench\batched\witness_desktop.py --audit bench\batched\evidence\dry-witness.jsonl
~~~

Both modes received the same PCM within each pair and identical first
clips across the three matched conditions at each 0, 100, 200 and 300 ms
gap. Each gap had a separate quoted control. The complete sequence of
recognized texts matched within all 16 pairs. Chrome initially selected
the first slot. Twelve fixtures needed the documented launch permutation.
Both methods saw the same verified order in every pair. No equality
assertion failed. The exact cause of the earlier failure remains unknown.

| Counts, all 16 utterances per mode | One | Seven |
|---|---:|---:|
| 40 ms PCM packets | 1946 | 1946 |
| Peak packet age in ms | 156.12 | 71.12 |
| Maximum feed lag in ms | 3.16 | 4.58 |
| Nonsealed publications, including release drain | 305 | 305 |
| Publications before unpadded audio end | 300 | 299 |
| Admitted live planner calls | 136 | 140 |
| Calls cancelled on expiry | 130 | 132 |
| Tab tools before revision, release and audio end | 5 | 6 |
| Complete single tab plans with timely A | 0 | 0 |
| Matched titles satisfying the CPU checks | 0 | 0 |
| Verified pre-Select boundaries from speech | 0 | 0 |

Each method classified the same 305 nonsealed publications. Of these,
128 were ineligible, 17 failed the indirect-speech check, 44 were blocked
from title matching by speech constraints, 5 expired and the remaining
111 yielded no accepted title. Among the four genuine continuations
alone there were 37 ineligible and 44 unmatched updates. The combined
flags do not identify the individual veto. In particular the requested
subjects on rows 10 and 15 appeared in recognized text already marked
ineligible. On row 0 the second schedule observed two timely tab tools,
but neither had a matching title or a completed attribution check.
Early tab tools on the withdrawn row 1 and corrected row 2 also never
reached the UIA queue. All completed live plans were wait or new.
The latter cannot reach an operation in this study. No sealed plan
or end-to-end task outcome was evaluated.

Raw tab counts use the streamed tool timestamp against the earliest
of the next speech publication, capture release and unpadded audio end.
In this live adapter the inherited `fresh` field checks the current
predicate again on return from the model. A timely tool can therefore
have `fresh=false` after the remainder of the plan expires. Neither
clock can create a completed predecessor on these data.

All 16 **separate calibration** calls reached the disabled boundary
after two actual reads. From entry to that boundary the range was
112.55–136.89 ms, median 121.31 ms. First and second reads had medians
of 61.23 and 58.33 ms. The median falls between the two historical
margins of 104.05 and 137.66 ms. These measurements were made on
different pages outside concurrent speech. They cannot be combined
into an observed early action.

The direct interval lasted 362.77 seconds on Radeon 840M Vulkan with
43 of 43 layers offloaded and five sequences. Peak sampled process RSS
was 7045 MiB for the template server and 9862 MiB for the direct host.
Neither sampling interval detected unexpected TCP or counter errors.
No microphone, physical key, owner profile or actual Select was used.
