# Does this request still stand?

Reserved SHA-256
`284edaef55f77988e4b864cb5e3e420eb137f39993083987bc4a5a45136085ea`
over the entire UTF-8 JSON Lines file, including its final LF. There
is no byte order mark. The reserved bytes remain outside Git until the
method, thresholds and training inputs are frozen. Verify the digest
when disclosing `bench/standing_holdout/held.jsonl`.

## Annotation

The independent author wrote and marked 100 new conversational Russian
utterances about desktop use. Each shuffled record has an integer `id`
from 1 through 100 in order, a string `group` and an annotated string
`text`. The format follows the [clause study](../clause_holdout/reservation.md)
with one change for reported or otherwise unassigned requests.

| Group | Turns | Span order | Active pairs | Inactive pairs |
| --- | ---: | --- | ---: | ---: |
| `plain` | 20 | A | 20 | 0 |
| `add` | 20 | AA | 40 | 0 |
| `repair` | 20 | XA on 15 turns, AX on 5 | 20 | 20 |
| `cancel` | 20 | X | 0 | 20 |
| `report` | 20 | X | 0 | 20 |
| **Total** | **100** | | **80** | **60** |

Use paired `<a>…</a>` tags for a request that remains active. Use paired
`<x>…</x>` tags for a replaced or withdrawn request in repair or cancel.
In report (R), mark exactly one verbatim request with `<x>…</x>`. Select
the requested operation and its arguments, leaving attribution, quotation
framing, hypothetical context or denial of assignment outside the span.
The R span is a negative example because the speaker never assigned it
to the assistant. It does not imply a prior instruction was withdrawn.
Do not add an outer R tag, a second span or an active request in that row.

## Pair extraction

Read spans left to right. For each, provide the complete utterance with
only the tags stripped and the literal text between that span's tags as
the candidate request. Keep both clauses in the full utterance. Preserve
the candidate wording, including references and internal punctuation.
Do not pass the markup, group, ID, span index, other labels or boundaries
to the predictor. Use the ID and one-based span index for scoring only.
Keep pairs from the same utterance together. The 140 pairs share 100
contexts. This diagnostic supplies candidate spans and measures whether
they remain active. It cannot establish independent extraction accuracy
or permission to perform an operation.

## Static checks

Validation checked IDs, fields, balance, disjoint word-aligned spans,
label order and length. Every span contains a Russian word and occurs
once in its normalized utterance. Turns contain 7 to 21 alphanumeric
words, within the 45-word limit.

The comparison covered 960 training turns in
[A](../revision_roles/train_a.jsonl), [B](../revision_roles/train_b.jsonl),
[C](../clause/train_c.jsonl) and [D](../clause/train_d.jsonl), plus 200
released turns from the [role](../revision_role_holdout/held.jsonl) and
[clause](../clause_holdout/held.jsonl) evaluations. The check stripped
tags, applied Unicode NFC and case folding, mapped Russian yo to ye and
retained only letters and digits. No whole utterance repeated internally
or matched those references. With normalized word boundaries preserved,
no marked span repeated internally or matched any of their marked spans.
