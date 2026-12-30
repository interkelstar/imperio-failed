# Which spoken requests still apply?

This speech-only comparison follows the [failed word-tag experiment](../revision_roles/results.md).
Here the unit is the obligation. No commands, object names, grammatical
cues, operation labels or known utterances are supplied to the model.
The reference distinguishes a single live request A, two live requests
AA, a replacement XA or AX, complete cancellation X and reported speech R.
An X identifies an abandoned obligation. These are annotations of the
limited study, not an execution grammar. There is no actuator.

The two candidate neural networks receive the whole normalized utterance.
No markup, punctuation, preselected clause, candidate function or object.
For a pair, any word gap between the last token of the first obligation
and the first token of the second counts as correct. Optimize total
probability of this interval and the correct order. Do not select one
arbitrary gap as truth. At evaluation, sum over all gaps of each order,
then take the single highest-scored gap within the strongest order.
Retain all probabilities. The extra training loss predicts live, retired
or unmarked words without requiring exact outside boundaries.

Use the previous two training banks and two additional 48-group banks
from different authors. No previous test data for fitting, no common
normalized utterance across splits. Fix the two local encoders, last
layers, seed, nine epochs and loss before disclosure. No tuning on this
set. Compare both models once on the same independent 100 utterances.
The previously published Strata transcripts are secondary only, with
no scoring of boundary or proposed targets.

Count all unfiltered classes and interval matches. A strong repair
requires predicted XA or AX with marginal probability at least 0.85.
An incorrect gap, incorrect order or repair proposed anywhere else
is a false positive. Require at least 15 of 20 correct strong repairs
and zero false positives. Separately test a veto on the sum of X and
R probability at least 0.85. Require at least 36 of 40 true holds and
at most one spurious veto across 60 actionable requests. For possible
use during speech require median CPU inference below 120 ms and p95
below 160 ms with batch one. Report misses separately. No relaxation
of existing vetoes, no rewriting speech to feed the controller and no
extrapolation from an interval to a request for a particular action.
Even a pass here would still require new independent speech and
controller tests.
