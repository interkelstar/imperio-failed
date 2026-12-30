# Can both speech checks get ahead of the next publication?

29 December 2026. **Do not implement this scheduler.** Even perfect
knowledge of the immediately following text gave the current planner
and both checks no timely matching proposal on the measured recordings.
A different proposer could gain one plausible Cirrus opportunity with
the current tool choices. The forecast required there is unverified.

Run the read-only projection from the repository root in PowerShell.
It has no live mode and uses only the standard library. The earlier
[audit](../revision_floor/audit.md) checks both output hashes, all
120 pairs, the recorded source pins, original clocks and summary.
No new inference, training, model loading or desktop interaction.

```powershell
& .\.local\py\python.exe -I -B -S -X utf8 bench\interleave\ceiling.py
```

## What would be different

The [old acoustic branch](../speech/anticipate.py) asked for a first
tool on the projected text. Its relay mode could carry a forecast over
intermediate subwords. [Continuation](../continuation_lab/README.md)
batched three jobs after a publication. [Compass](../compass/results.md)
prepared an earlier segment and asked for fresh growing CPU votes.
[Floor](../revision_floor/protocol.md) prepaid exact KV but left all
sampling on the critical path. None of those studies tested scheduling
the two serial, speech-only negative judgments on the *next complete
reading* while acoustic context is arriving, then independently obtaining
a new full-text proposal at publication. This is a feasibility study of
that arrangement. No access to future audio would be available in use.

1. CPU GigaAM continues normally, including every update, lost guard,
   onset and release. A separate low-priority branch could flush only
   an immutable snapshot of the already available decoder state. Never
   wait for that branch in the primary recognizer. Use one candidate for
   exactly the next publication. Do not retain a lattice of live jobs.
2. After an eligible earlier proposal, use the idle GPU for one serial
   speculative chain on the projected **full** text. Keep the existing
   owner, local endpoint, epoch, memory limits, per-slot reservations,
   bias, grammar, cleanup and cancellation. The first screen charges the
   full E4B plan plus both checks. A second sensitivity would schedule
   only the unchanged E4B speaker and withdrawal checks. Never authorize
   an operation from an old reading or a speculative result alone.
3. On the very next publication rebuild the exact check requests. Require
   byte equality of the complete text and both bodies, same epoch, turn,
   history, scene and request context, and no new caution, competing or
   alternate reading. A discrepancy, skipped update, interruption,
   backlog or release immediately drops the job. No normalization-only
   hits, partial matches, intermediate revisions or extension credit.
   The prospective values would be internal model calculations only.
   Evaluate both vetoes in the new revision. Never cache an approval.
4. Require a new causal proposal on the complete **actual** publication
   and independent current evidence of operand, scope, status and
   continued intent. A CPU proposer and a separate XDNA full-input
   verifier could run beside the GPU. Any disagreement, ambiguous
   operand, changed source, actual plan conflict or failed current check
   withholds. Keep both live witnesses, all policy, user priority, UIA
   preflight and postconditions. A replacement proposer is a separate
   research question. No measured alternative here warrants omitting
   the original planner in the product.

## What can be known

The [desktop decoder](../../src/next_giga.py) requests 160 ms future
context. [Session._listen](../../src/desk_session.py) publishes the
live result immediately after feed. The extra four packets are for final
release only. There is no queue of confirmed live words available 160 ms
early. New audio may change the result. A clone can generate guesses
from current PCM, never infer the missing samples with certainty.

The [published branch study](../../docs/desktop-latency.md#speculative-acoustic-endings)
matched a later live reading on 97 of 236 forecasts, at a median lead of
205 ms on matches. That allowed more than just the immediately next
reading. Branch service median and maximum were 40.55 and 88.44 ms.
Neither exact forecasts nor branch phase were recorded on the present
clocks. Applying that match rate to these recordings would be invalid.

## Bound on a fixed clock

Use the ordinary Vulkan cost for that exact revision. There is no free
prompt prefill. The CPU/NPU sensitivity charges 17 ms after publication
and before starting speculative work on the next reading. This is an
optimistic scale based on the [16.72 ms XDNA p95](../rai_motion/results.md)
and [concurrent CPU measurements](../compass/results.md), not a measured
latency for a new classifier. The XDNA graph actually changed token
outputs. Do not use its votes for authorization.

Let G be the time from the immediately preceding publication, or zero
without literal growth. Let F and P be at least 17 ms each, increased
to the observed latest and preceding CPU vote costs on Compass. B is
the branch time if started exactly at the prior publication in parallel
with P. L caps the usable lead after prediction. For service D in a
window W, count only

```
hidden = min(L, max(0, G - max(P, B)))
max(F, D - hidden) + 150 ms < W
```

Use the earlier of update, end or recorded revocation. Count a turn at
most once per column. Assume an idle GPU, no wrong forecasts, no serial
debt, a free earlier Cirrus witness and favorable unobserved checks.
Do not charge the first tab match. These optimistic assumptions do not
replay authorization. Durations were measured once, so the results bound
only this specific schedule and service table. The first five columns use
B = 0. The final two allow unlimited lead subject to the given B and G.

| Cirrus matching turns /11 | 0 | 80 | 160 | 205 | All G | B 40.55 | B 88.44 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Serial | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Serial without plan tail | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Checks only, same tool | 0 | 0 | 1 | 1 | 1 | 1 | 0 |
| Checks only, perfect new tool | 2 | 2 | 3 | 4 | 4 | 4 | 3 |

Across all 89 eligible Cirrus readings and nine recorded Compass windows,
both serial rows still scored zero with the added 17 ms removed. On the
recorded Compass windows **every** mode scored zero, even then. The
no-tail mode removes time after the first tool callback using hindsight.
Checks only subtracts the full plan cost, retaining both original
judgments and their combined time. Different cache or concurrency could
change the actual outputs. Same tool requires the ordinary plan to
agree retrospectively. Perfect new tool assumes the correct target type
even where the baseline said Wait, Find or Open. It is an upper
sensitivity and cannot justify overriding any refusal.

The one same-tool opening was b2120-26. The two checks needed 411.75 ms.
After reserving 150 ms the 414.87 ms window required more than 146.88 ms
of advance. Its preceding gap was 200.98 ms. Even starting a 40.55 ms
branch exactly at that prior publication leaves only 13.55 ms of slack.
Waiting for a 160 ms grid, a nonmatching guess, a busy GPU or any
additional check can consume it. Two openings from the perfect alternative
(b2109-21 and b2114-24) need no forecast at all. The main obstacle there
is a different tool choice. b2105-19 would need
over 163.2 ms and the original planner waited.

## Adjacent Compass votes without a prepared segment

To separate a new proposal strategy from the earlier nine-window filter,
also count every observed pair of adjacent clean, timely, agreeing CPU
votes above the published diagnostic floor in the same epoch and job
with a new word boundary. Require actual full-input votes. Ignore the old
segment response as a source of authority. Count any wrong, control or
early split vote as risk. Whole-utterance semantic boundaries are unknown.
Most of these readings lack ordinary E4B measurements. Apply a **constant
cost sensitivity** of 340.074 ms, the median two-check time over all 120
readings, granting a pass to every candidate. This is neither an observed
negative verdict nor a bound for unpriced vetoes.

| Episodes | 0 | 80 | 160 | 205 | All G | Free checks at any lead |
|---|---:|---:|---:|---:|---:|---:|
| Whole correct /24 | 0 | 1 | 1 | 2 | 2 | 6 |
| Whole risk /48 | 0 | 1 | 1 | 1 | 1 | 3 |
| Split correct /24 | 1 | 2 | 2 | 3 | 4 | 5 |
| Split risk /32 | 0 | 0 | 0 | 0 | 0 | 0 |

Even those favorable assumptions gave fewer than three whole positive
turns at the median cost and included one adverse exposure. Improving
the current proposal on longer windows merits investigation before
spending more compute on exact next-text prediction. A live test would
first have to demonstrate independent proposal and target agreement,
no adverse opportunities, actual immediately-next exact hits, identical
check results versus serial work, and uninterrupted packet delivery.
No owner data, synthesis or live work went into this calculation.
