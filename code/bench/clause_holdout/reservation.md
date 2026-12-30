# Transfer test for spoken revisions

The reserved file has SHA-256
`f6535d12c4f5cd3de3104d15a9d79a0fc059fd559ad20395ae3f999f68e2f920`.
This digest covers all bytes, including the final LF.

## Design

An independent author composed and annotated 100 new Russian desktop
requests and remarks. The test asks whether the listener can distinguish
keeping both requests, replacing an earlier request and withdrawing it
entirely. The turns cover browsers, windows and controls in unfamiliar
applications. They include spoken corrections, implicit references,
reaffirmations and negation. Some speakers hesitate and still want both
steps. Each addition and replacement contains two explicit parts.

| Group | Turns | Active spans | Withdrawn spans |
| --- | ---: | ---: | ---: |
| `plain` | 20 | 1 | 0 |
| `add` | 20 | 2 | 0 |
| `repair` | 20 | 1 | 1 |
| `cancel` | 20 | 0 | 1 |
| `report` | 20 | 0 | 0 |

Five repairs mention the active request first. The other fifteen mention
the withdrawn request first. Reported speech, quotation, dictation and
hypotheticals in the report group contain no assigned request.

## Format and independence checks

The shuffled UTF-8 JSON Lines file has no byte order mark. Each line ends
with LF and holds an integer `id` from 1 through 100 in order, a string
`group` and an annotated string `text`. Paired `<a>` and `<x>` tags mark
active and withdrawn spans respectively. The spans are disjoint and
start and end at word boundaries. Connectors may remain outside them.

Checks covered field names, IDs, markup, span counts and ordering. The
turns contain 3 to 32 alphanumeric words, within the limit of 45.
After composition, an automated comparison checked the [earlier 100
turns](../revision_role_holdout/held.jsonl) and the 480 training turns
in [set A](../revision_roles/train_a.jsonl) and [set B](../revision_roles/train_b.jsonl).
The check removed tags, normalized Unicode to NFC, folded case and
Russian yo to ye, and retained only letters and digits. No whole turn
repeated within the file or matched those references. An additional
check preserving normalized word boundaries found no repeated annotated
span within this file or against those earlier spans.

## Disclosure

Keep the reserved bytes outside Git until the evaluation code, scoring
and training inputs are frozen. Verify the digest on disclosure. Give
the candidate only speech with the tags removed. Keep IDs, groups and
reference spans separate for scoring. This is a text interpretation
test with no desktop actions.
