# Exact speech checks during a continuing request

**One testable scheduling hypothesis on one historical utterance.** The
projection leaves 43 and 56 ms for an early Select on two clocks under
one estimate of the missing cost. None of the 16 separate matched speech
cases supplied an eligible target. There is no measured early effect,
withdrawal decision or evidence of improved transfer. Keep the application
unchanged.

Run [analysis.py](analysis.py) from the repository root with native
PowerShell. It uses only Python's standard library, the historical
annotation readers and extracted pure predicates. Both replay journals
and their synthetic source records are digest checked.

~~~powershell
.local/py/python.exe -I -B -S -X utf8 bench/continuation_lab/analysis.py
~~~

## What survives a speech update

The [previous witness experiment](../batched/witness.md) kept a complete
single named visit with its own timely speaker judgment for up to seven
publications. The [retention calculation](../batched/retention.md) also
considered a perfect new classifier, even with an obsolete tool as a hint.
This proposal separates a concrete, non-executable prefix from an exact,
single-revision attempt. It changes admission, the batch and the placement
of a read. No timer is involved.

1. Retain the first visit only for scheduling. Keep the original horizon
   and all CPU checks on **every** publication, including skipped GPU
   work. A veto, missing agreement, changed subject, title, observed
   selection, foreground, history, gesture, acoustic epoch or a break in
   literal growth retires it. A new transcript invalidates every pending
   dispatch immediately. A candidate alone cannot reach a pattern call.
2. During that chain, if the GPU is busy **when speech is published**,
   cancel the superseded attempt and leave the speculative queue empty.
   The next publication gets a fresh chance. Never drop a safety signal,
   the unabridged text, a release or final planning. A dropped publication
   cannot contribute a positive semantic vote. Only use this for
   reversible named visits that already have independent target agreement.
3. On an admitted extension, evaluate the ordinary planner, independent
   speaker check and independent withdrawal check on the **entire exact
   current text** in three distinct sequences of the first Vulkan batch.
   Require a fresh unambiguous tab, speaker A and withdrawal B with the
   existing grammar and opposite calibrated margins. Keep all other
   [preview and execution checks](../../src/desk_session.py), including
   a fresh matching title, indirect-speech veto, eligibility and immediate
   invalidation on a conflicting plan tail. No previous veto result can
   stand in for the new one. An incomplete or inconsistent result cannot
   authorize anything. The earlier witness never reached execution and
   was never entitled to skip a veto on the executing revision.
4. After the CPU match, overlap **only the first read** on the owning UIA
   apartment. No pattern lookup, dispatch observer or provider use until
   all authority checks pass. Use only a still-current snapshot taken
   within the same revision. Keep the apartment responsive. If observation
   advanced, discard any superseded references. Keep the full
   [second read and final checks](../../src/desk_actions.py) after the
   observer, including provider comparison, focus and speech currency.
   Leave postcondition verification and replanning unchanged.

This design cannot infer a withdrawal still hidden in audio. A matched
withdrawal exposure is a failure even if later corrected. Independent
consent and revocation tests remain essential.

## Historical projection

The [seven-update logs](../batched/evidence/witness.jsonl) cover two
passes over three published speech clocks. Only b74 had the prerequisite
title and complete earlier vote. This [installed request](../../docs/desktop-transfer-holdout.md)
was one 5,400 ms take, longest internal quiet 220 ms. The original build
selected the requested tab and reached the page bottom after speech.
The [coissue archive](../batched/evidence/coissue-full.jsonl) and the
replay use its recorded text. Recognition errors remain in that text.

The earlier complete vote on index 10 finished 51.28 and 26.99 ms before
expiry. Indices 11–14 expired in their first batches. By index 15 the
original queue cost 107.05 and 70.82 ms from publication to start. That
update lasted 478.32 ms and expired 978.16 ms before the end of audio.
The drop policy admits 11, 13 and 15 at the median load below. Only 15
had an observed live tab callback and fresh A. The other clocks, b77
(withdrawn) and b97 (scroll), supplied no eligible predecessor. They
cannot establish safety for an actual competing revision.

Use the recorded CPU completion and residual handoff cost on each update.
The queued control starts at the later of CPU completion or GPU return,
plus handoff. The treatment skips the attempt if the preceding batch has
not returned at publication. Charge recorded cancellation service plus
the assumed extra cost to each admitted expired call. Check that these
calls would still expire within the first batch. Assume unchanged CPU
votes, GPU outputs and service costs apart from that increment. Altered
cache state and contention could invalidate the projection.

Assume the additional withdrawal judgment agrees and finishes within the
first batch. Charge the increment once per admitted attempt in the chain.
The cost of a **third** sequence is unknown. As a sensitivity input the
observed two-minus-one first-batch difference on all 57 live unsealed
uninterrupted controls had median 56.835 ms and nearest-rank p95
107.423 ms. The 177 ms scenario uses the [separate warm withdrawal
median](../safety/withdraw.md) as a high-cost input. None of these
values establishes the actual third-lane cost. The historical adapter
does not implement that third check.

Let readiness be the shifted later time of the first tab callback and A,
plus the assumed load. Stop at the next revision or the shifted limit of
observed decoder history, whichever is earlier. This prevents a shifted
start from manufacturing unobserved, conflict-free plan time. For each
of 16 [separate dry UIA calibrations](../batched/witness_desktop.md)
charge the entire pre-Select interval (median 121.31 ms). In the overlap
variant start the first read at CPU completion. After both readiness and
first read, charge the full lookup-to-boundary interval (median 60.65 ms).
The samples come from other pages without concurrent load. Every pair
stays intact. The table gives projected median remaining ms at disabled
Select, with the two replay blocks separated by a slash.

| Extra cost per batch | Admission | Sequential reads | First read overlaps | Fitting UIA samples out of 16 with overlap |
|---|---|---|---|---|
| 0 | Queue | −17.26 / 16.34 | 43.40 / 77.00 | 16 / 16 |
| 56.835 | Queue | −71.63 / −63.36 | −10.97 / −2.70 | 0 / 5 |
| 56.835 | Drop when busy | −17.26 / −4.76 | 43.40 / 55.90 | 16 / 16 |
| 107.423 | Drop when busy | −67.17 / −55.35 | −6.51 / 5.31 | 0 / 16 |
| 177 | Drop when busy | Miss / miss | Miss / miss | 0 / 0 |

These are repeated sensitivity samples on **one** utterance. Queue
admission, extra cold prefill, a lost title, a contrary vote, actual
pattern acquisition, a later veto, acoustic load or rendering can remove
the benefit. Neither block supplies a measured three-way decision.

## Check against the matched corpus

On both clocks in [dry-witness.jsonl](../batched/evidence/dry-witness.jsonl),
all 16 requests had zero confirmed target publications. This mechanism
would do no work there. To distinguish lack of grounding from timing,
reuse the retrospective branch divergence in [retention.py](../batched/retention.py).
Give the hypothetical system a free perfect candidate, CPU work, earlier
vote, idle GPU and zero extra withdrawal cost. Charge only the two b74
blocks' median current service of 268.53 ms and the respective fixture's
lookup-to-boundary cost. Best remaining ms after branch divergence follow.

| Gap in synthetic input | Continuation on one | Continuation on seven |
|---|---:|---:|
| 0 ms | −21.70 | −3.65 |
| 100 ms | 6.67 | 2.16 |
| 200 ms | −7.91 | −8.32 |
| 300 ms | 158.61 | 144.43 |

Even that comparison gives positive time on three of ten matched
non-continuations per clock. With an additional 56.835 ms only one of
four continuations and two of ten adverse branches fit each clock.
Two reports with different opening PCM are excluded only from the
divergence calculation. Timing cannot discriminate consent.

## Falsification

The smallest useful follow-up is a disconnected comparison against the
same queued control. First verify three-sequence agreement, privacy reset
and cancellation on unchanged speech checks, including veto cases and
the [current context routing](../../src/desk_engine.py). Then freeze
the policy for independent uncut PCM, identical openings with 0–300 ms
gaps, competitors, replacements, reports, ordinary continuations and
withdrawals. Never use an annotated clause or branch time for scheduling.
Count all attempted and revoked checks through the disabled native
boundary. Reject any adverse boundary, changed veto, missed current
check, packet age at or above 850 ms or absence of new correct
opportunities on independent requests. Only a separate subsequent
test could establish a visible effect and a completed task.
