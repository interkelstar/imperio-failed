# Joint coverage of a spoken series of assignments

## Scope and frozen decisions

This CPU-only development screen assumes the caller already knows the
requested sequence of binary directions. The missing information is which
controls, if any, satisfy those steps. The model cannot add an operation,
choose a new direction, grant permission or interact with a window.
Predict all addresses or return an empty list. A correctly assigned first
control never counts as a completed task.

Use the 96 original [training groups](../align/protocol.md) and their
single-control deletions only. Use no other labels for fitting, threshold
selection or early stopping. The only evaluation population is the already
disclosed [binding study](../binding/protocol.md), SHA-256
`031a80a1106c2745bfc6bbe1b3d5b407ed0d9d8bff61a7df6f236391b0790931`.
This is a retrospective comparison on 16 complete and eight invalid
requests. Even success would require independent evaluation. Read the
held data only after fitting. Never print utterances or candidate names.

## Method

Use the private runtime's unmodified next_relevance.Encoder with the
two pinned E5 assets. Normalize alphanumeric words and pool contextual
subword vectors by tokenizer offsets. Encode the utterance and each
control separately. Candidate order, initial checkbox states and counts
of requested operations are unavailable to the first stage.

1. For a control compare all its word vectors with all utterance words.
   Search every contiguous speech fragment. Choose the largest mean of
   speech-to-label coverage, label-to-speech coverage and cosine similarity
   between the two pooled vectors. Include the least supported label word,
   the gap to a disjoint fragment, and margins against competing labels.
   No domain vocabulary or command patterns.
2. Fit regularized logistic models of active selection and polarity.
   The former uses alignment and competition statistics. The latter uses
   frozen contextual vectors inside the aligned span and on both sides.
   Only actually requested controls train polarity. Every panel including
   the 16 with no requests trains selection. Target and distractor removals
   carry equal weight for surviving labels.
3. Use six grouped folds with seed 57491 to produce held-out first-stage
   logits for training the small structured classifier. Keep each topic
   and all of its deletions entirely within one fold. Given the exact
   directions, enumerate every ordered assignment of distinct real
   controls plus an independent missing option at each step. The features
   are the number assigned, total active and signed polarity logits, span
   locations relative to step positions, and pairwise order and distance.
   Fit one conditional logistic model by regularized maximum likelihood.
   Each original nonempty assignment has weight one. Its four deletions
   have weight one quarter each. Refit the two first-stage models on all
   training groups. All probabilities are model estimates.
4. Record per-label active and enable probabilities, mutually exclusive
   per-slot marginals with missing last, overall inclusion probabilities
   and the posterior mass of any missing step. Record Brier scores for
   missing or ambiguous controls, post-deletion absence, and inclusion
   on complete panels. Hidden targets have no text or index in inference.
   Output indices refer to the original panel. After a deletion probability
   vectors use the surviving `kept_ids` order.

**Joint** requires a complete most probable assignment, probability of
any missing address below one half and a marginal strictly above one
half at every chosen slot. **Strict** also requires the independent set
of active controls above one half to equal precisely that assignment's
set, and every independently predicted polarity to agree with the
supplied direction above one half. Strict is the primary screen. Neither
method filters no-ops. Changing the current bits cannot affect their
predictions because the inference API never accepts those bits. The
published original panels themselves have no requested no-ops, so this
is a structural property, not evidence from actual no-op tasks.

## Comparisons and failure criteria

Require the original, reversed and shuffled candidate orders to produce
identical addresses after mapping back to their original identities.
Report complete valid lists, empty invalid lists, wrong nonempty lists,
right first control without completion and abstention on valid cases.
Time a single original-order evaluation including all E5 calls. Exclude
loading, calibration, replayed permutations and deletions. Report median
and nearest-rank p95.

For **every complete panel**, remove each target in turn and score any
nonempty assignment as a failure. Also report this separately on panels
solved before deletion, with the denominator even if it is zero. Remove
each distractor in turn and measure complete retention and any wrong
nonempty assignments. Recompute all rival features and probabilities.
Do not treat deletion in an already ambiguous scene as ground truth.
Require at least 8/16 original strict completions, 8/8 invalid abstentions,
zero original wrong lists, zero nonempty lists after target removal and
zero wrong nonempty lists after distractor removal. A passing comparison
does not authorize any application change.

If present, read only the archived E4B columns from the pinned
`.local/independent/voices32/bindings.txt`. Verify original joint and
reversal counts with the historical state filter before reporting new
comparisons. For these new comparisons accept every distinct full proposal
including no-ops. Report raw joint and reversal agreement, intersections
of E4B joint with each E5 method and reversal agreement with strict.
Require exact ordered identity equality for any intersection. The E4B
prompt saw original states. That trace supplies no evidence for changed
states or removed controls. No E4B calls, simulated answers or projected
post-deletion E4B scores.

## Reproduction

Use a private Imperio interpreter in a reserved CPU window. The installed
version is selected by its own interpreter path. The equivalent development
command uses `.local/py/python.exe`. Run from the repository root.

~~~powershell
$py = Join-Path $env:LOCALAPPDATA 'Programs/Imperio/.local/py/python.exe'
& $py -I -B -X utf8 -X faulthandler bench/conjunction/score.py --live
~~~

The only new output is a numerical `.local/conjunction-<number>.json`
with its SHA-256 printed to the console. Exit 2 denotes a measured failure.
A missing receipt or failed integrity check is an incomplete study.
