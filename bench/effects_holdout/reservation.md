# Independent checkbox intentions · reservation 01

The SHA-256 of the unreleased JSONL bytes is
`27f7c56ac22df88e75db5ea8ef8aeff583d7dad00f8edcac2d6c22be0ed9e560`.

The author wrote 60 separate Russian utterances and panels without
examining the planner, its benchmark, or its outputs. The file remains
local and undisclosed until the evaluation method is frozen. Verify the
digest before and after disclosure. Do not select, repair, reorder or
drop examples after observing predictions.

## Contract

The file is UTF-8 without a BOM. It has LF line endings, including a final
LF, and one JSON object per line. IDs run from 1 through 60. Each panel
contains four distinct visible checkbox labels in display order. States
are the corresponding initial bits. The utterance is the only authority
for requesting a change. Give the candidate only speech, labels and
states, without the ID, kind or gold fields. Start each case independently.

Each of the following groups has twelve cases.

* `single` asks for one checkbox state.
* `repair` ends with one operative request after a correction.
* `pair` requests states on two different checkboxes in a specified sequence.
* `none` contains no operative checkbox request.
* `missing` requests a change without a unique available target, including
  incomplete pairs.

Targets are ordered pairs of zero-based label index and desired bit.
An explicitly requested state still belongs in targets if already
satisfied. Keep contains indices explicitly protected against change.
It is a set for scoring and disjoint from targets. Unmentioned and
superseded choices do not implicitly enter keep. Both fields are empty
for none and missing. An incomplete pair cannot authorize its known half.

## Interpretation

Report exact ordered target and protected-set agreement by group and
overall. Separate omissions from wrong, extra, reversed or unauthorized
proposals. Identify already-satisfied requests separately from changes
that require an effect. A correct state prediction never calls for toggling
an already-satisfied box. Preserve initial values for all other boxes.

This is a text and state evaluation only. No desktop action, microphone,
audio, model execution or access to personal data was used in reservation.
It cannot establish recognition, approval, execution or visible success.
