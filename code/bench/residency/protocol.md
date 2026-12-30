# Public prefix placement for disputed visits

This design is fixed before worker measurements. No desktop, speech engine,
screen capture, input, confirmation, model training or actions. Only released
synthetic Russian text, public instructions and fixture labels enter the
authenticated worker. Nothing here changes the application's policy.

## Motivation

The [installed 0.2.29 replay](../drift_replay/README.md) at
.local/drift-replay-rbv7yg0t/receipts.jsonl has SHA-256
e55ca4a645db378e1ca4c0d8fb1a8b37997219d0575c0c5020a190de6476658d.
On the four repeated disputed visits, the first completed plan after
the sealed speech is followed by four requests in physical slot 2.
Their output allowances are 84, 6, 4 and 6. The corresponding sequence in
desk_session and desk_intent is scope resolution, checking for reported
speech and the proposal and purpose questions of ordinary corroboration.
These names are inferred from the call order, allowances and code. The
timing ledger does not record their private prompts.

| Key | Scope ms | Report ms | Proposal ms | Purpose ms | Sum ms |
|---|---:|---:|---:|---:|---:|
| b2710 | 1852 | 503 | 446 | 458 | 3260 |
| b2714 | 1984 | 511 | 488 | 482 | 3465 |
| b2710 | 2406 | 524 | 463 | 468 | 3861 |
| b2714 | 1854 | 534 | 479 | 489 | 3355 |

These are stream receiver durations. Paired totals include generation,
dynamic suffixes and transport. Only part of that 3410 ms median can be
saved. In the undisputed b2724 control, the next request used slot 1.
All five finals matched the corresponding published trial. The four
expensive requests successively displace the public attribution policy
and each other. Attribution must run again before dispatch.

The earlier [visit and scroll comparison](../revision/slot_cost.md)
studied different prompts and capacity. The [compact budget](../engine/memory.md)
study used the current thirteen cached checks but different task chains.
This study changes only the public check table through an Engine subclass.
Production launch, token accounting, routing, cancellation and reset logic
are inherited. There is no parallel decoding.

## Alternatives

| Arm | Slots | Policy |
|---|---:|---|
| A | 15 | Current public checks |
| B | 16 | A plus SCOPE_PRIME |
| C | 19 | B plus reported, ordinary proposal and purpose |
| D | 15 | C without dedicated ANSWER_PROMPT, CURRENT_FACT, AFTER_QUESTION and RESEARCH_SCOPE |

The last four are chosen to expose the cost of shifting residency away
from questions. All their original calls still run. D tests whether a
smaller initial reservation avoids emergency scratch use. The primary
hypothesis is that B recovers most scope prefill and C saves further
prefill unless budget spill or the extra reset cancels the gain.
The three in-function prefixes end before the first JSON speech value.
Two different inert markers must yield identical public text. No dynamic
catalog entry, role, number, language sample or proposal is primed.

## Fixed schedule

The workload SHA-256 is
b435b039b07d8a4d2e2bab5a449eb95a779cd0935911ffc9c27aeb7a3e8bc1ae.
Use original sealed ASR from the disclosed [receipts](../drift_holdout/evidence/trial/receipts.jsonl).
Tab order and active index come from those receipts. Titles and complete
candidate paragraphs come from the [deck](../drift_holdout/deck.json).
No dynamic browser caption, generated overlay, accessibility provider
or transient in-flight recognition is recreated. Freeze the prompt
sequence before model launch with the original prompt formatters, grammar,
output budgets, response prefix and biases. Continue the fixed schedule
even if an earlier answer was negative. The model never chooses a live
branch, a UI target or an action here.

* b2710 and b2714 are the primary disputed requests. Use scope, reported,
  proposal, purpose, catalog, reverse confirmations, attribution and
  withdrawal. The second confirmation and speech checks use the original
  synthetic utterance as an explicit surrogate. The actual alternate ASR
  was not logged. Then test passage retrieval and proof plus the single
  evidence veto, or the document-position check respectively.
* b2703 probes the current-page reader including the question fallback,
  source and line checks. b2715 runs the planner and reported speech veto
  only. b2724 is an undisputed visit with one independent reverse check
  and evidence lookup. b2717 tests an additional projected visit and its
  post-visit question and goal. The latter is a hypothetical continuation
  to measure displaced policies. No completion or quality credit is awarded.
* Each arm uses the same order b2710, b2703, b2714, b2715, b2724, b2717.
  Each row prepares its own catalog, runs its scripted calls, then pays
  for ordinary erasure. This yields 60 measured calls plus six preparations.
  After these timings cancel each candidate family independently on its
  first token. Require interruption and full restoration before continuing.

## Running and containment

The offline check parses source, verifies pinned LF-normalized input and
raw replay digests, constructs the schedules, checks prefix separation
and exercises the exact-capacity scratch fallback using a synthetic ledger.
It starts no child, UI, model or device and hashes no weights.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\residency\run.py --check
```

Only run in an exclusive compute window. For an exploratory pass use
ABCD, or AB, AC or AD for one pair. Use the mirrored schedule for a
decision. A reverse pass by itself takes DCBA.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\residency\run.py --live --order ABCDDCBA
```

The ordinary mutex excludes the app. Check the signed b13219 executable
and all four E4B shards against the pinned development digests. Reuse
the [transport witness](../engine/transport.py) and [monitor](../engine/memory.py).
Require the actual local peer, unique established connection on the owned
listener, authentication challenge, bearer token, sampled endpoint checks
and GPU activity. Native network monitoring is sampled. Never send inputs
to an unverified endpoint or retry an inference. One process per private
Job, kill on close, adaptive 6400–7808 MiB cap, at least 2048 MiB commit
headroom and 3072 MiB available RAM. A shortfall ends the attempt.

Each arm gets a new private environment and worker. Keep 14336 unified KV
tokens, 4096 per slot, microbatch 128, two complete plan and scratch
windows and a 6144-token public check pool. Only public instructions
are tokenized separately. Dynamic requests pay the complete UTF-8 byte
charge plus allowance and margin. Overflow goes intact to scratch.
Require dirty marking before sending and replacement of every used
context by its fixed public instruction or scratch marker, including after
cancellation. Verify the reset ledger, reader drain and process closure.
No prior interaction or disk prompt cache carries across rows.

## Interpreting the result

Each .local/engine-lab/residency-* run contains one profile.json per arm
and a summary.json after all arms finish. The profiles store hashes, slot
numbers, numeric telemetry and synthetic case keys. No response text or
credential is exported. A partial run stays incomplete. A signature
difference exits with status 2. Compare logical HTTP bodies with physical
slot normalized and complete response hashes, including repeat A.

Differences are arm minus A. In the mirror use the reverse section to
compare against the final A. Inspect medians on the two primary requests
and individual controls separately. Gate starts after catalog preparation
and covers through the final pre-visit speech veto. On read-only controls
it covers the whole request. Active includes the additional planned
queries. Cycle includes catalog preparation, active and actual reset.
Next TTFT adds the next catalog and plan TTFT to the preceding reset.
There are five transitions. Report public priming separately from load,
which includes launcher checks. Compare fresh and cached tokens, spill
families, startup, private commit peak, minimum reserves and reset cost.

Screen for a median primary gate saving of at least 300 ms in both orders,
a reduction in summed cycles in each pass and unchanged logical inputs and
answers throughout. Flag any control costing over 250 ms more per cycle
in both orders. Review startup cost and per-case spill before adoption.
These are engineering screens on a small sample. No result here measures
actual first visible effect, correction safety in speech, energy, end-to-end
success or transfer to a new interface.
