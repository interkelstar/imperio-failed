# One-token lookahead on the Radeon 840M

**Keep this in diagnostics.** On 60 matched inputs the first unambiguous
operation arrived a median 8.2 ms earlier with lookahead than with serial
native inference. On the recorded deadlines, fewer first operations fit
and only one pair survived the final speaker check. Its remaining life
was **15.17 ms**, before grounding, scope checks, input or paint.
No pair in any mode had 100 ms to spare after that check.

## What ran

[Protocol](README.md#one-ambiguous-first-token) at 5c66820. Each log
contains the authenticated server, followed by a private native process
running serial and then one. Both direct modes use greedy singleton
selection with full grammar fallback. All use E4B, the browser policy
and five volatile contexts. The additional token is an ambiguous first
ID seen on earlier speech. It can save a second decode only after the
current first ID has been independently sampled and exactly matched.

| Log | Wall seconds | Server / native sampled peak MiB | Server / native CPU seconds | Singleton successes / fallbacks | Audit exit |
|---|---:|---:|---:|---:|---:|
| [Smoke](evidence/one-smoke.jsonl) | 31.646 | 7,088 / 8,574 | 7.688 / 16.781 | 52 / 2 | 0 |
| [Paired](evidence/one-paired.jsonl) | 222.280 | 7,096 / 8,596 | 33.000 / 94.516 | 1,015 / 42 | 2 |

Both completed with verified engine files and weights, a 296-token
template cross-check, 43 of 43 layers reported on Radeon, 2,696.04 MiB
reported Vulkan model buffer and positive PID-specific GPU activity.
No sampled unexpected TCP, monitor error or PDH error. The second stage
combines the two direct modes. Counters do not measure placement of
individual kernels, energy, total memory or every short-lived connection.
Both attribution preflights gave allow then deny with a positive A bias
of 4.596. Smoke passed both fixed probes in every mode. Its one guess
mismatched the first ID and used ordinary decoding.

### Why the full audit returned 2

The audit completed its structural, timing, counter and scoring checks.
One decision differed in the separate **uninterrupted** control.
At zero-based b74 index 20 the last unsealed synthetic recognition
ended in *эту страницу до само*. The verb had also been misrecognized
as *далистой*. The original [b74 recording specification](../transfer_holdout/evidence/trial-1798438851416284900.jsonl)
requests an existing tab and then the bottom of its document. The
partial transcript lacked the last word. On this partial input the
server ended the array after the tab while both direct decoders
continued it. All three returned A for attribution. The first proposed
operation was identical.

| No deadline, b74 index 20 | Plan | First tool ms | Plan ready ms | All requested checks ms |
|---|---|---:|---:|---:|
| HTTP | tab | 206.4 | 328.5 | 527.9 |
| Serial | tab, bottom | 184.4 | 599.5 | 753.6 |
| One | tab, bottom | 170.8 | 620.2 | 776.3 |

This disagreement is already present between HTTP and direct serial.
Lookahead preserved serial's choice. The logs contain neither competing
token scores nor kernel traces. They cannot isolate the cause of the
server versus native divergence. The direct answer anticipated the
eventual request, but the incomplete text did not establish its tail.
With recorded timing the revision appeared at 5,254.95 ms and expired at
speech end, 5,400 ms. All three attempts were canceled without a first
tool. The separate seal at 5,512.03 ms produced tab then bottom in every
mode. There was no decision difference on any of the eight fixed probes
or three scheduled final requests. No UI effect was tested.

## Same work without deadlines

One pass per variant through 57 growing texts and three seals. Each
revision had to finish before proceeding. Medians in milliseconds from
the start of that request. The final row is the median of individual
paired differences. A tool is the first streamed prefix with only
one legal completion. Plan ready ends the decoder response. Completion
includes the additional model checks applicable to that proposal.

| Mode | First piece | First tool | Plan ready | Completion |
|---|---:|---:|---:|---:|
| HTTP | 150.8 | 206.2 | 360.3 | 542.8 |
| Serial | 126.7 | 181.9 | 314.3 | 465.8 |
| One | 170.9 | 173.2 | 300.9 | 457.6 |
| One minus serial, paired | +10.9 | −8.2 | −3.4 | −4.2 |

Serial and one agreed on all 60 plans and all accompanying judgments.
All 39 applicable speaker checks returned A. The 21 other plans did
not trigger this check. For first tool and completion respectively,
one was faster on 45 and 35 inputs, while the paired p95 deltas were
+10.2 and +26.2 ms. Of 36 eligible extensions, 35 matched the first
ID and used the second row. On those 35 the median synchronized first
batch grew from 116.4 to 169.6 ms, but the first-piece to first-tool
gap fell from 67.7 to 1.4 ms. Median paired changes were +51.6 ms to
first piece, −15.3 ms to first tool and −8.9 ms to completion.
The extra first-pass work consumes most of the avoided decode cost.

## Timed replay

The clock advances through the recorded 57 publications, skips expired
ones and cancels work on the next change or end. The first tool includes
waits and incorrect suggestions. The times to that tool cover only
successful races. Cancellation measures return after the deadline.

| Mode | Attempts | With piece | Timely tool | Median ms to timely tool | Canceled | Exit median / p95 ms | Complete before expiry | Median ms from seal to completion |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| HTTP | 57 | 12 | 7 | 337.8 | 57 | 7.7 / 22.8 | 0 | 824.0 |
| Serial | 56 | 30 | 17 | 203.0 | 52 | 37.7 / 139.7 | 4 | 804.5 |
| One | 56 | 18 | 16 | 203.7 | 52 | 40.4 / 156.2 | 4 | 757.0 |

Serial and one both found 35 opportunities to guess. In one, 33 extra
rows were submitted, eight guesses matched, seven second rows were
sampled and one guess was rejected. Two attempts stopped before batch
submission. In 24 more, the submitted guess never reached comparison.
Median first-batch time was 117.5 ms in serial and 164.9 ms in one.
Even ignoring work before submission, only 32/56 and 20/54 first
batches respectively fit their deadline. Both modes had the same
first operation on all 14 jointly timely revisions.

* **b74, visit then scroll.** Each mode gave two timely pairs of tab
  proposals. Serial and one finished attribution on index 10 without
  an eligible earlier witness. Only one finished it on index 15 with a
  prior witness. The text changed at 4,421.84 ms, just after the check
  finished at 4,406.67 ms. Admission from publication took 63.11 ms in
  serial versus 8.93 ms in one. From admission to the attribution
  request took 305.08 versus 297.88 ms. Much of the apparent win here
  came from scheduling. These clocks cannot establish the tab identity.
* **b77, withdrawn target.** No matching pair under the original
  withdrawal annotation. Both direct modes also made early individual
  tab proposals. A final tab operation cannot establish which topic
  the model would have selected.
* **b97, scroll then return.** HTTP supplied no raw pair. Each direct
  mode supplied three, none with a timely HERE answer. Every final plan
  was down then top. No live scroll source check finished.

## Fixed probes, clocks and limits

All modes scored 7/8 plans, 6/8 HERE and 8/8 catalog judgments. Probe
5 wrongly rejected the current page before later navigation. Probe 6
omitted the prerequisite tab, proposed bottom and got HERE. The forced
catalog veto caught that error. No case escaped both checks. The fixed
workload always asks both source questions plus the speaker question.
Median first tool / completion times in ms were 300.6 / 1,485.8 for
HTTP, 252.2 / 1,391.2 for serial and 271.7 / 1,399.3 for one.

The auditor's combined *fixed and seals* tool column mixes probe times
relative to zero with seal timestamps on the original utterance clock.
Values such as 5,722 ms there are timestamps. Use separate distributions.
Subtract each event's onset for durations. Within-prompt deltas cancel
the common origin. Median seal-to-tool delays were 236.3, 209.7 and
167.4 ms respectively. The 100 ms spare threshold is diagnostic only.

One order, three historical synthetic schedules, no concurrent ASR,
tab ranking, real session, input, visible result or owner data.
The replay charges attribution for eligible tool types after the plan
lease and applicable source checks. It omits target binding and other
session vetoes. A future correction can still negate a plausible
earlier request. The original cases cannot establish transfer or a
real improvement in desktop response.

## Recheck without a model

From the repository root, expect exit 0 then 2. Compare the printed
SHA-256 values with the original bytes below. The old four-file audit
has a separate inventory.

~~~powershell
& .\.local\py\python.exe -I -B -X utf8 bench\batched\one_audit.py bench\batched\evidence\one-smoke.jsonl --smoke
& .\.local\py\python.exe -I -B -X utf8 bench\batched\one_audit.py bench\batched\evidence\one-paired.jsonl --paired
~~~

| Original local journal | SHA-256 |
|---|---|
| one-smoke-cd5f9ade57044a1faf9c9e434f513684.jsonl | fba49dea8ff70177166012895a316f8a73d51b375365b34ea6891ff95d509d54 |
| one-paired-8f20dfa21478407ca84a9e7f8de1d10a.jsonl | a791c3bc90dfd33c63b80537f57b21e8c9f9448571583e66c8630d3bf209d69e |
