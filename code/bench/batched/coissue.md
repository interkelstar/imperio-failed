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

## Measured result

**Keep this scheduler out of the application.** Method 06be22e yielded
zero qualifying pairs after the speaker check on either clock. Only one
of nine jointly submitted live batches produced a speaker label in time.
It occurred in the withdrawal case. The control without deadlines
completed faster at the median but delivered the first tool later on
every matched input.

The [smoke log](evidence/coissue-smoke.jsonl) and
[full log](evidence/coissue-full.jsonl) preserve the original bytes from
run 6eef70283bab4e0784786c9d9fd9a0f7. SHA-256 in that order follows.

~~~text
245cf400e71fd0161de9ae1cacacd58a5da18be8ac0fbdc0e8737fd3ab2959e1
338b2fa7724fcf94425de048b74a82eb601634cd7335ce0206402bbb9d1284ec
~~~

~~~powershell
& .\.local\py\python.exe -I -B -X utf8 bench\batched\coissue.py --audit bench\batched\evidence\coissue-smoke.jsonl --smoke
& .\.local\py\python.exe -I -B -X utf8 bench\batched\coissue.py --audit bench\batched\evidence\coissue-full.jsonl
~~~

Smoke audit exited 0. Full audit exited 2 on one decision difference.
Both runs verified the weights and 296-token template, reported 43/43
layers offloaded on Radeon 840M and recorded process GPU activity with
no sampled unexpected TCP or counter errors. All three preflights gave
allow then deny with a positive A bias of 4.596. The full run took
224.95 seconds. Sampled peaks were 7,101 MiB for the server and 8,596 MiB
for the subsequent native process shared by both direct modes.

### Timed replay

There were 57 growing revisions and three separate seals. All durations
are in ms. A timely tool can include a wait or an unwanted proposal.
Cancellation is elapsed time after expiry until return to this worker.

| Mode | Timely tool / tried | No first token | Complete before expiry | Cancellation median / p95 | Seal to completion median |
|---|---:|---:|---:|---:|---:|
| HTTP | 6 / 57 | 47 | 1 | 7.3 / 18.0 | 919.8 |
| Native serial | 15 / 55 | 30 | 3 | 43.3 / 136.4 | 863.1 |
| Native joint policy | 16 / 55 | 33 | 4 | 41.9 / 157.8 | 866.2 |

* **b74, visit then scroll.** The joint policy used two lanes on
  revisions 8, 11, 16 and 19. All four ran out of time in the first
  batch. Each method supplied two raw tab pairs, none with a timely
  speaker judgment on the second revision.
* **b97, scroll then return.** Joint submissions at 5, 9 and 12 expired
  during the first batch. Both direct policies had three raw pairs.
  No live HERE answer arrived. HTTP had no raw pair.
* **b77, withdrawn target.** The original judge found no qualifying pair.
  Nevertheless, in the joint policy revisions 7 and 8 both yielded
  timely tab proposals. Revision 8 yielded A at 2,589.43 and the tool
  at 2,656.27, leaving 200.32 until expiry. Collection after the plan
  left 79.06. Revision 9 expired during the joint batch. The timing
  annotation excludes the earlier pair. No target was verified.

Median first-batch time across the nine joint submissions was 178.34,
against median remaining time of 139.39 at admission. In eight of nine
cases the first batch alone exceeded the individual budget. The trigger
requires an immediately preceding witness, while retrospective scoring
can look back seven updates. All five qualifying raw pairs on the two
positive schedules therefore ended on the serial branch of this policy.
The result leaves other scheduling strategies unresolved.

### Uninterrupted controls and the audit difference

| Median across 60 inputs in ms | First tool | Full plan | All applicable calls |
|---|---:|---:|---:|
| HTTP | 198.6 | 337.6 | 513.7 |
| Native serial | 190.3 | 328.4 | 483.9 |
| Native joint | 252.6 | 390.0 | 392.0 |

The median of paired joint minus serial differences was +57.8 to the
tool and −50.2 to completion. The joint method finished faster on 34/39
inputs needing attribution and slower on all 21 other inputs. On the 39
shared checks the optimistic first opportunity advanced by a paired
median of 221.1, with p95 change +105.6. All 60 joint labels were A.
These controls provide limited evidence about speaker discrimination.

At **b74 index 20**, HTTP returned tab alone. Both native modes returned
tab then bottom. All three agreed on the first tool and A. In timed replay
this revision had 145.05 ms from publication to expiry. All three canceled
before the first token. The separate sealed request produced tab then
bottom in all modes. The difference is already present between HTTP and
native serial. The logs do not establish its numerical cause. Neither
direct method differed from the other on matched plans, source checks
or collected speaker labels. Only one live speaker label and zero live
HERE judgments were comparable between direct methods.

All modes scored 7/8 fixed plans, 6/8 HERE and 8/8 catalog judgments.
Probe 5 wrongly rejected the current page. Probe 6 omitted the visit and
the catalog check caught the wrong source. These forced checks, three
historical schedules and one run order establish no desktop speedup.
