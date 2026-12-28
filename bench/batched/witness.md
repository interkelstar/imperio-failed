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
