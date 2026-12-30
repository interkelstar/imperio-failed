# Retaining a complete named visit across live recognition updates

This is the historical scheduling stage of the [witness study](witness_ceiling.md).
It has no input path. It reads two published synthetic journals and the
original coissue log, verified by digest. It does not import the desktop
controller, actuator, UIA or audio modules. A qualifying pair is only a
chance to begin two fresh UIA checks. Nothing here measures a visible change.

## Frozen comparison

Use the coissue b74, b77 and b97 clocks, including their first incomplete
mentions and separate seals. Fixed captions come from the corresponding
synthetic page definitions, in the order and initial selection logged by
the independent observer. Actual browser annotations, focus changes,
per-update acoustic epochs, internal ASR flags and user interruption are
unavailable. The historical comparison assumes one unchanged scope and
turn. It cannot certify any opportunity as safe. The original 850 ms
packet limit is checked on the archived episodes. There is no live audio
load during these measurements.

The [inert check](witness_checks.py) includes the complete replay and
audit with an artificial decoder, tamper rejection and skipped or rejected
witnesses. The [optimistic projection](witness_rules.py) gives every
revision an idle worker and free title checks. It requires the complete
earlier single tab plan and its own timely A using the same-index cost of
either direct control. The current tool and fresh A use the uninterrupted
joint cost. Under these assumptions only b74 fits. Indices 10 to 15 have
223.43 ms spare. Indices 15 to 18 have 64.87 ms spare. Only the former
earlier proposal actually finished in the archived coissue run. Those
projections ignore CPU gates and queueing. They cannot bound a different
decoder or workload.

The [timed study](witness.py) measures these three policies in order and
then in reverse, resetting KV and title evidence between episodes.

* **coissue** keeps the original adjacent trigger, including earlier
  partial tools. It is scored with a complete immediately preceding
  witness, like the one-update control.
* **one** schedules a joint first batch only on a strict word extension
  of a complete single named visit with its own timely A and matching
  title on the immediately preceding publication.
* **seven** changes only retention. Allow up to seven further distinct
  publications. Every intermediate update must extend its predecessor
  and independently maintain the same title. A missed CPU deadline,
  forbidden text, changed first tool, conflicting continuation, B,
  changed scope, cancellation of the gesture or release retires it.
  Expiry of a single GPU call with no contrary result retires that
  call only. It cannot supply fresh evidence or extend the horizon.

All modes pay for a separate, concurrent CPU worker with real E5 speaker
filtering and MiniLM/E5 title agreement. The worker starts each text at
its publication, with the initial static catalog already encoded. The
planner waits for the current CPU result. A missing title cannot support
a witness. A speech veto or expired CPU check skips the model call.
The historical baseline did not include this CPU lane. Compare modes
within this run. The ordinary HTTP engine supplies the template, bias
and fixed probes, then exits. The direct b13368 Vulkan engine runs all
three schedules using five contexts, the original coissue path and no
guessed tokens. Store the costs of interrupted work as well as successes.

Only the exact current word extension with a fresh tab, its own A and
matching title can count. A joint A may be observed while the plan tail
is still decoding. Stop the opportunity at a conflicting streamed veto,
the next revision or release, whichever is first. Keep even pre-anchor,
wrong-target and withdrawn opportunities in the report. Compare all
available decisions to the old same-index uninterrupted direct control.
Score b97 as a negative control for tab opportunities. No scheduler
receives a case ID, anchor, correction onset, desired tool or target.
The budget columns charge 0, 100, 138.67, 208 and 300 ms of extra delay.
The illustrative two-read split is not a measured UIA latency.

Advance only if seven yields a new correct, timely opportunity relative
to the adjacent controls without additional adverse opportunities.
Any live follow-up must use separately reserved matched PCM, real paced
ASR, disposable local pages, exact turn and revision checks, all preview
vetoes, two fresh UIA reads, provider and foreground validation. Disconnect
input before Select. Reject any erroneous exposure or packet-age violation.
Do not treat these historical regressions as independent acceptance.

## Commands

Only the first command is inert. Run the measurement with exclusive model
access. Optional smoke uses b74 once per mode and requires the same flag
on the audit.

~~~powershell
& .\.local\py\python.exe -I -B -S -X utf8 bench\batched\witness.py --check
$log = ".local\witness-$([guid]::NewGuid().ToString('N')).jsonl"
& .\.local\py\python.exe -I -B -X utf8 bench\batched\witness.py --live > $log
if ($LASTEXITCODE -ne 0) { throw 'Worker failed' }
& .\.local\py\python.exe -I -B -S -X utf8 bench\batched\witness.py --audit $log
~~~

## Result on the archived clocks

**One distinct opportunity on b74 in both repetitions.** The seven-update
policy cleared its speech and title checks with 104.05 and 137.66 ms
remaining. Both adjacent controls had zero opportunities. No adverse
opportunity qualified. These observations support testing a real two-read
boundary with the actuator disconnected. They do not establish that there
is enough time for it or that a user could see any change during speech.

Method ace658b, [original journal](evidence/witness.jsonl), SHA-256
`829f8574016cf5980aca7b122f07e9ead40dd331859f3dac81f02e0a5dc746a1`.
Audit exited 0. No comparable live decisions or sealed plans differed
from the archived uninterrupted **native joint** controls. This does
not resolve the earlier HTTP difference. Unfinished comparisons do
not enter agreement counts.

~~~powershell
& .\.local\py\python.exe -I -B -S -X utf8 bench\batched\witness.py --audit bench\batched\evidence\witness.jsonl
~~~

Each mode saw 114 live updates and six seals on the same three schedules.
Each matched 22 live titles, rejected 24 texts for the title path and
found no title for 68. CPU title and speaker work took about 23 ms at
the median in all three modes. Times below are in ms. A timely tool can
be a wait or the wrong type. Joint A counts include calls without a
valid earlier witness. Cancellation measures the cost after expiry.

| Policy | Timely tools / admitted | Joint A / joint calls | Opportunities | Cancellation median / p95 | Median seal to completion |
|---|---:|---:|---:|---:|---:|
| coissue | 31 / 114 | 2 / 20 | 0 | 49.22 / 86.23 | 884.47 |
| one | 28 / 113 | 0 / 1 | 0 | 57.01 / 137.74 | 893.06 |
| seven | 30 / 111 | 2 / 14 | 2 | 53.86 / 154.34 | 902.85 |

* **b74.** Stable title index 6 from revisions 9 through 18. In the
  seven-update runs the earlier revision 10 completed at 3238.50 and
  3262.79, before expiry at 3289.78. Each scheduled revisions 11–17
  jointly. Only revision 15 produced both required judgments in time.
  Published at 3943.52, it waited 107.05 and 70.82 to start the model.
  The new A arrived at 4249.71 and 4195.57. The tab proposal followed
  at 4317.79 and 4284.18, both before expiry at 4421.84. Neither current
  plan completed. Waiting for post-plan label collection would lose both.
  Both opportunities survive an added 100 ms. Neither survives 138.67 ms,
  the illustrative two-read split. The second adjacent-only control
  also lost its earlier witness to expiry, so run order and variability
  remain relevant.
* **b77.** Only revision 8 matched the withdrawn title. Original coissue
  obtained both A and a tab tool there twice. No earlier complete,
  matching proposal existed. This single withdrawal tests a missing
  predecessor, not the case where a valid witness precedes a reversal.
* **b97.** No tab matched any revision. This negative control contributes
  no evidence of improved scrolling.

Total wall time was 153.75 seconds. The 296-token template, attribution
bias 4.596, direct and reported-speech probes and fixed browser plan
agreed across preflights. All 43 layers were on Radeon 840M Vulkan with
five contexts. Peak sampled process RSS was 7069 MiB for the template
server and 9718 MiB for the subsequent combined CPU and Vulkan process.
Neither sampling interval detected unexpected TCP or counter errors.
No browser, microphone, input, visible latency or installation was tested.
