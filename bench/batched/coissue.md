# Planner and speaker in one native decode

[coissue.py](coissue.py) compares the authenticated HTTP reference, a
direct serial control and joint native inference. Follow the [existing
isolation and placement requirements](README.md). Use one idle desktop
model stack at a time. No UI, microphone, actual operation or new model.

The native treatment batches the two different prompt suffixes in the
first Vulkan pass, with distinct sequence IDs 0 and 2, the usual five
contexts, original grammars, terminal A bias and no guessed tokens. The
speaker prompt never receives screen or planner output. A result belongs
to one request only. The original source judgments remain serial.

Timed replay schedules joint work only on a strict word extension after
a timely reversible first tool on the immediately preceding revision,
unless that earlier check already vetoed. Scheduled seals stay serial.
Fixed probes and the unscheduled matched-input comparison always exercise
both lanes, even when a plan would have needed no speaker judgment.

Run the inert check first. With exclusive model access, use fresh files
and check each worker exit before opening its log.

~~~powershell
$p = '.\.local\py\python.exe'
$opts = '-I','-B','-X','utf8','bench\batched\coissue.py'
$id = [guid]::NewGuid().ToString('N')
& $p @opts --check
& $p @opts --live --smoke > ".local\joint-smoke-$id.jsonl"
& $p @opts --audit ".local\joint-smoke-$id.jsonl" --smoke
& $p @opts --live > ".local\joint-$id.jsonl"
& $p @opts --audit ".local\joint-$id.jsonl"
~~~

Audit exit 2 indicates decision differences. Check the named fields
and which comparison changed. Other errors invalidate the run. Compare
raw pairs with the original post-plan collection clock and an optimistic
clock using the first tool, actual A completion and applicable HERE
completion, even for an interrupted tail. Inspect the 100 ms margins,
withdrawn b77 exposures, censored starts and cancellation p95. The
optimistic count cannot authorize a dispatch. These three historical
schedules omit acoustic contention, E5, title binding, intervening plan
revisions, UIA and paint. A shorter median alone cannot establish
continuous speech or transfer to a new task.
