# Keeping a scheduling witness across ASR updates

**One possible tab window, no established safe early action.** The
[joint study](coissue.md) measured no qualifying pair after the speech
checks. Reusing an earlier match to schedule work could plausibly help
one of two positive episodes. There is also a timing exposure during a
spoken correction. Keep the application unchanged. The one remaining
question is whether a complete earlier proposal and its own timely
speaker check can *schedule* a new, independently checked comparison.

## Reproduce without models or windows

From the project root on Windows, with the development interpreter

~~~powershell
.local\py\python.exe -I -B -S -X utf8 bench\batched\witness_ceiling.py
~~~

[The calculation](witness_ceiling.py) uses the standard library and
[published clause annotations](../latency/windows.py). It checks the
[coissue log](evidence/coissue-full.jsonl) against SHA-256
`338b2fa7724fcf94425de048b74a82eb601634cd7335ce0206402bbb9d1284ec`
and reads only the two published, digest-checked synthetic speech
series [Transfer](../../docs/desktop-transfer-holdout.md) and
[Native](../../docs/desktop-native-holdout.md). The log retains the
original audit discrepancy on a different revision, b74 index 20.
Only the two direct modes are compared here. Time is in milliseconds
from the original stimulus clock. Indices start at zero.

## Observed and projected time

The original [scheduler](coissue.py) co-submitted the speaker and
planner only on the next extending update. The [pair judge](../latency/handoff.py)
can use one of the preceding seven distinct publications. Both first
tools must have arrived on time, with an extending utterance at a word
boundary. Both texts must include the first retrospectively annotated
clause in the final ASR, even when recognition changed it. Repeated
identical text does not count again. In the actual timed joint run all
five raw positive pairs ended on the serial path. **Zero** included
timely speaker and applicable source checks. No target, UI or input
was involved.

For each annotated extension give the current revision the *same-index*
uninterrupted joint control's service time. Count only the requested
first type, a current A judgment and, for scrolling, a completed HERE
on that same text. Subtract the control's start time. The optimistic
clock takes the latest of these three completions. Collection waits
for the ordinary post-plan collection of A. Neither clock borrows an
earlier A judgment for the current text.

* **Immediate** starts on publication, with an independent idle worker
  for every revision and a free earlier witness. Requiring an earlier
  matching tool to fit its own interval using either direct control's
  service time leaves the same counts. These are conditional ceilings
  under fixed measured costs, not bounds on other workloads or models.
* **Retained** requires a real earlier timely tool in the joint run and
  charges the current revision's recorded wait to admission. The
  counterfactual changes only this one call at a time. A different
  queue could invalidate both the wait and its earlier witness.
* **Collected** uses the retained conditions but delays the result
  until the control actually collected its label. Using the earlier
  partial result would need a new cancellation-aware handoff.

| End revision | Earlier fresh vote | Revision length | Joint service | Original wait | Immediate spare | Retained spare | Collected spare |
|---|---|---:|---:|---:|---:|---:|---:|
| b74 15 | 10 | 478.32 | 254.89 | 26.40 | 223.43 | 197.03 | 58.07 |
| b74 18 | 15 | 329.55 | 264.68 | 64.52 | 64.87 | 0.36 | −141.10 |
| b97 4 | 2 | 318.78 | 672.64 | 14.13 | −353.86 | −367.99 | −368.39 |
| b97 8 | 2 or 4 | 287.21 | 773.17 | 41.90 | −485.96 | −527.86 | −528.41 |
| b97 11 | 4 or 8 | 317.96 | 1,205.57 | 60.18 | −887.61 | −947.79 | −948.32 |

Across **all** ten b74 and twelve b97 annotated opportunities, including
skipped and interrupted calls, only the two b74 rows above fit even
with immediate admission. b97 is already at least 353.86 ms short
before any further checks. The stored scroll path computes HERE after
the plan. This bound does not apply to a hypothetical alternative
source-check algorithm. Counts below are positive episodes out of two,
with strictly more time remaining than each assumed additional delay.

| Clock | 0 ms | 100 ms | 138.67 ms | 208 ms | 300 ms |
|---|---:|---:|---:|---:|---:|
| Observed, including early collection of available joint labels | 0 | 0 | 0 | 0 | 0 |
| Immediate | 1 | 1 | 1 | 1 | 0 |
| Retained | 1 | 1 | 1 | 0 | 0 |
| Collected | 1 | 0 | 0 | 0 | 0 |

## What the UIA budget means

For b74 index 15, observed admission was at 3,969.92. Projected joint
readiness at 4,224.81 leaves 197.03 until revision at 4,421.84, but
1,175.19 until the end of audio. The relevant deadline for a new native
call is the earlier one. Verifying an already issued effect can finish
later. A completed call also does not timestamp the first visible frame.

The separate [32-transition Chrome exercise](../revision/strip_live.py)
after c086aff and 03dcaf0 had a reported median near 208 ms per complete
call with three snapshots. This is a supplied sensitivity input, outside
the coissue log. The exercise times the complete call only. In
[execute](../../src/desk_actions.py) one fresh snapshot precedes pattern
lookup and a second checks the whole strip, provider identity and focus
after the dispatch observer. The final guard precedes native Select.
The third snapshot checks the result, with additional reads possible
for lagging captions. A sent event is too early to time that boundary.

Charging all 208 ms before expiry gives a deficit of 10.97 ms on the
retained clock, versus 15.43 ms spare with instant admission. An
illustrative equal split across three snapshots charges 138.67 ms before
Select, leaving 58.36 ms retained, or a deficit of 80.60 ms if collection
waits for the plan. There is **no measured split**. Loading the apartment,
scoring speech and titles, revocation, pattern acquisition and provider
checks could consume the remainder. Do not waive the second read.

Retaining a witness can also add work. Starting idle at revision 11 and
issuing joint work on each still-live extension through revision 14,
all four first batches would overrun their intervals. Charging only
[non-preemptible batch time](decode.py) from the matching controls and
zero cleanup leaves 51.93 ms backlog at 15. Charging instead through
the speaker callback leaves 72.11 ms backlog. These scenarios **replace**
the observed wait. The respective margins are 171.50 and 151.32 ms,
or about 33 and 13 ms after the illustrative two reads. Different KV
state, absent title support or contention may change them.

## Correction risk and one falsifiable check

No annotated window on b77 fits the immediate projection. Its best
margin over twelve such windows is −90.87 ms. But the annotation
excludes a real pair at indices 7 and 8 where the first mention was
incomplete. Its second A and tool were both available at 2,656.27.
The [stimulus](../transfer_holdout/route.py) had 2,240 ms in the first
clip and 120 ms of explicit quiet. This is 296.27 ms **after** the
nominal start of the correction clip but 200.32 ms **before** its first
new ASR text. The danger window is longer than the promising retained
margin. The original installation made no move on b77. The joint
benchmark cannot establish whether a title would have matched. b74
also has an excluded earlier pair, 7 to 10, with 61.83 ms remaining.
Neither early pair may be discarded from risk monitoring on the basis
of a retrospective phrase boundary.

Only b74 index 10 among the five positive pairs' observed earlier
witnesses had both a completed single-tool plan and its own timely A.
That earlier check finished at 3,227.95 before 3,289.78. b77 index 7
had neither a complete plan nor A before expiry. This suggests one
**post-hoc shadow experiment**, without permission to ship or move.

1. Compare immediate-predecessor coissue and retention for at most
   seven further publications. Require a completed single named visit
   and timely A as the earlier witness. Never renew a vetoed witness
   or reuse it as the new A. Require an unbroken [title agreement](../../src/desk_match.py),
   exact current input, unchanged turn, acoustic epoch, foreground and
   catalog, and every [preview veto](../../src/desk_session.py). Discard
   on broken agreement, changed intent, cancellation or release.
2. Freeze the scheduler and scorer before separate synthetic material.
   Include matched continuations and withdrawals sharing identical
   first audio, reversals, quoted requests, reordered and competing
   titles, and 0–300 ms internal gaps. Use ordinary paced ASR and
   isolated, disposable local pages. Keep the three historical examples
   separate as engineering regressions. Use no future boundary to
   schedule work.
3. Keep all input disconnected. Stop at a dry-run boundary immediately
   before Select, after both real reads and final guard. Time the queue,
   both proposals, attribution, target identity, each snapshot, provider
   check, invalidation and hypothetical dispatch. Count **every**
   erroneous or revoked opportunity, including before the annotated
   anchor. Reject on any such exposure, packet-age violation or absence
   of new correct timely opportunities. A positive result could justify
   a separate, controlled visible-effect trial only. It would provide
   no measured action latency or proof of general safety.
