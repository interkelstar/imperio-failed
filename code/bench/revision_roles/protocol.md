# Which parts still express a request?

[Strata](../strata/results.md) found no matching plan on six corrections
and three active plans on six negative controls. Four of those corrections
generated a sequence starting with a withdrawn step. Test a separate
speech-only encoder, trained on subjects outside this evaluation, with
no access to plans, UI, history or actions. This diagnostic can neither
edit the transcript for execution nor grant permission to act.

## Design

Two authors prepare 48 contrast groups each. Five related utterances
per group distinguish a single request, two live steps, replacement,
complete withdrawal and reported or otherwise unassigned speech.
One author works with everyday physical tasks. The other uses editing,
music, graphics and maps. All strings are human-language training data
only. A third author makes a [private 100-turn evaluation](../revision_role_holdout/reservation.md)
on ordinary desktop tasks. Freeze weights procedure, examples and scoring
before disclosure. Require 480 distinct training inputs and 100 distinct
evaluation inputs with no overlap after lowercasing and stripping
punctuation. Check separate overlap with the released Strata ASR inputs.

[Training](tag.py) uses the [two previous offline encoders](../actors/roles.py)
and their unchanged joint training schedule. The three heads now predict
the five speech classes, zero to two surviving obligations, and token
labels for outside, beginning and inside a live or withdrawn span. Use
class order plain, add, repair, cancel, report. BIO codes 0 through 4
are in the stated order. Average subword logits per word. Train on CPU,
two threads, nine passes with seed 274691. No label, tag or boundary
is passed to the predictors. No weight update on Strata or test cases.

For a proposed repair require a valid complete set of spans with one
active and one withdrawn, class repair, count one, and at least 0.80
probability on both global answers. Advance this detector to separate
tests only if 15 or more of 20 replacements match every word label and
there are zero other such proposals, including imperfect boundaries.
Separately a veto is any prediction of report, cancel or count zero.
Require at least 36 of 40 true negatives withheld with at most one
spurious refusal on 60 positives. Keep actual vetoes in force. Even
passing these gates would not establish target identity or safe execution.

Use the released Strata final speech only for a secondary development
comparison. No inference on future audio in streaming, no claim of
speed before speech ends, no use of examples in product dispatch.

## Reproduction

Run tag.py through .local/py/python.exe -B -I -X utf8 with --check
for the released records, --inputs for the training checks or --live
followed by mini or russian and the sealed SHA-256. No download,
model server, actuator or speech hardware. Record exact and strict
counts, incorrect positive and negative outcomes, timing and logs.
