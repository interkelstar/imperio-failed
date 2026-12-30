# Should speech vetoes run before the planner?

**Keep the serial order.** On the three published short PCM clocks, moving
the two vetoes ahead of a witnessed planning call has little room to help.
Among ten overlapping live calls only two enclosing plans completed.
Both were for the same recording. The most favorable completion left
15.91 ms for both vetoes after reserving the last UI checks. A separate
proposal to start an exact veto on the last streaming text while the
recognizer flushes had zero exact hits on these ten recordings.

## Reproduction and limits

~~~powershell
& .local/py/python.exe -I -B -S -X utf8 bench/revision/lease_order.py
~~~

[lease_order.py](lease_order.py) reads only the six named, SHA-256
pinned files from the aa6aa6d, installed 0.2.25 and installed 0.2.26
sections of [desktop latency](../../docs/desktop-latency.md). Each pair
contains the same ten synthetic recordings in [continuous/check.py](../continuous/check.py),
with [tab_pcm.py](tab_pcm.py) wrapping the experiment. These are three
clocks for one familiar workload. The script verifies case identity,
PCM hashes, matched times, complete audio, the 850 ms budget and all
applicable call sequences. The outer score includes the original c05
postprocessing after the timing wrapper. Both clocks are relative to
activation. Use the first independent observation in the times array
minus speech_end. The first_visible_ms field has a different origin.

The current [Engine](../../src/desk_engine.py) holds its lease through
the generation tail. On a partial proposal [Session._preview](../../src/desk_session.py)
can enter _apply and request an attribution veto while that plan is
still running. The idea was to run the same two exact serial vetoes
first on an eligible extension, then the planner. A partial response
could overlap a read with the tail, without any permission to dispatch
from an old input. Reordering alone saves no model work.

The logs record entry and exit of Engine.ask, its first callback when
present, and whether the call returned normally. An overlap is the
intersection of two caller intervals. It cannot identify the duration
of a blocked lock, a model execution interval or the sender's revision.
The first token may still allow multiple tools. These records lack the
actual lease acquisition, proposal callback, epoch, acoustic processing
frontier and release instant. They cannot establish eligibility, safety
or a causal speedup. No replay or new model run was performed.

## Before the end of speech

For each attribution call opening inside a tab _apply before the nominal
speech end, locate an intersecting planner call that started no later.
All intersections here had a first-token callback at most 0.72 ms before
attribution and no intervening speech publication between planner and
attribution starts. Every early attribution call failed to return a
completed vote. No early withdrawal check or native attempt occurred.

| Clock | All plans completed / started | Plans started before end | Early attribution calls | Inside a plan | Enclosing plans completed | Median caller overlap ms |
|---|---:|---:|---:|---:|---:|---:|
| aa6aa6d | 17 / 92 | 75 | 2 | 2 | 1 | 239.22 |
| 0.2.25 | 14 / 98 | 82 | 5 | 3 | 0 | 79.81 |
| 0.2.26 | 16 / 100 | 83 | 5 | 5 | 1 | 105.45 |

Use the earlier of the next changed speech publication and nominal end
as the deadline. The actual engine can revoke sooner. Assume the
reordered call starts when the original plan began, and time to the
same partial proposal stays fixed. Then both votes must fit between
the original attribution start and that deadline, less the remaining
UI work. Reserve only the same case's first measured issued-to-attempting
interval. It includes the late UIA recheck. This optimistic projection
charges nothing for earlier grounding, eligibility, other checks or
paint. For a cost sensitivity use the same case's first two completed
post-seal vetoes. Subtract the intersection with the planner once
(604.77 ms on aa6aa6d c02). Those are different inputs. Their cost can
change with text, cache, cancellation and contention.

| Installed 0.2.26 | Room from attribution ms | Less final UI interval ms | Margin if charged both post-seal vetoes ms |
|---|---:|---:|---:|
| c01 first | 21.27 | −79.92 | −463.10 |
| c01 second | 152.98 | 51.79 | −331.39 |
| c02 | 100.49 | 3.28 | −362.46 |
| c09 first | 373.08 | 279.24 | −107.72 |
| c09 second | 20.80 | −73.04 | −460.00 |

Even a combined 100 ms charge fits just one overlapping call per clock,
always c09. A 280 ms charge fits none. If the full planning response is
required before issued, the two observed c09 completions left 8.75 ms
and 109.75 ms respectively. After the same final UI charge the remaining
budgets are −106.81 ms and 15.91 ms. Aborted plans have no observed
completion time. The projection deliberately supplies no missing tail.

## After speech

The median seal lag was 712.44, 634.00 and 518.04 ms respectively.
For each recording compare every unsealed publication to the final one.
There were no matches, even retaining only case-folded alphanumeric
characters for a second, more permissive count. An exact computation
on the last public streaming words would have missed in every case.
This result says nothing about unpublished decoder state or a different
ASR pipeline. Silence, a shared prefix or punctuation similarity cannot
grant permission.

For a separate post-seal estimate take first tab effects with precisely
one completed plan followed by attribution and withdrawal, without
other model calls. This picks c01, c02, c04 and c09 on every clock.
Even granting free eligibility, the largest pre-issue interval that
can be hidden at fixed durations is the smaller of the remaining plan
time after its first token and the elapsed time between withdrawal
return and issued. The latter includes any apartment wait. Preserve
every check after issued. Leave all four other successful first effects
unchanged. This sensitivity holds later observation delays fixed.

| Clock | Median eligible interval ms | Median first visible after end, recorded ms | Projected ms |
|---|---:|---:|---:|
| aa6aa6d | 25.15 | 3,255.81 | 3,255.81 |
| 0.2.25 | 28.07 | 2,569.49 | 2,543.61 |
| 0.2.26 | 58.03 | 2,697.70 | 2,695.59 |

## When to reopen

Only pursue an execution-disabled trial if another method changes
the available interval or exact vote costs materially. First extend
the synthetic tab_pcm observer with anonymous per-gesture revision,
turn, epoch and request IDs. Record actual captured and decoded frame
boundaries, release, sealed publication, lease acquisition and release,
first unambiguous callback, final tool tail, attribution and withdrawal
receipts for both readings, and reader retirement. Record whether the
initial UI read was reused and time the last guard through the disabled
attempting boundary. Never derive current permission from a timing
estimate. Run matched PCM with one worker in alternating orders and
compare all verdicts, cancellations, stale and adverse opportunities
before any discussion of real dispatch. Require unchanged vetoes, no
stale or unwanted boundary, complete audio below 850 ms and additional
correct pre-end opportunities on previously unseen recordings.
