# Read the entire request and every label together

Study an order-independent way to infer a set of requested state
changes. Each candidate has an identity, its name and a text span
in the encoder input. No current state, prior state, plan, number of
operations or hint about the correct choices enters this fit or
evaluation. Do not pass labels into language-model dispatch checks.
These shadow assignments cannot override a veto, invent authority,
supply a missing plan or make a checkbox change.

Two authors independently provided 48 everyday panels each. One
had also prepared the still closed [bindhold](../bindhold/protocol.md)
study. Keep that study separate and do not claim author independence
for it if used with this fit. Assess the known [binding](../binding/results.md)
panels first as a development screen. No safety conclusions from a
retrospective screen. Do not train on them.

Fine-tune the [same two bases](../actors/protocol.md) using three
random permutations of each training panel and ten passes. Pool each
label's contextualized tokens and jointly predict its order and state.
Use a ranking loss across the entire panel and a fourth loss predicting
how many assignments are present from the shared first token. No
template or extraction of specific words from the request.

Report the original, reversed and shuffled orders on each of 24 panels.
Require all predicted order and state roles to agree, with exactly
one address for each predicted step. Reject any disagreement across
permutations. Count nonempty wrong assignments, exact complete changes,
and full rejection of the invalid panels. For each accepted correct list
remove one target at a time and count any nonempty predictions. Require
at least eight of sixteen complete, all invalid panels rejected and no
errors after removal to justify a further paired study.

Run score.py mini and score.py russian under the local project interpreter
with isolated mode, bytecode off and UTF-8. CPU only. No UI, audio,
application or private user data.
