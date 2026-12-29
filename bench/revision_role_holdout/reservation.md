# Russian speech revision holdout

The SHA-256 digest of the complete file is `4384a72a274840df6d8317ca92cbd2d5ad75891a411b5dce8da279caced7b256`.

## Format

The local holdout contains 100 UTF-8 JSON Lines records without a byte
order mark. Each line ends with LF, including the last. Each object has
three fields, an integer `id` from 1 through 100 in file order, a string
`group` and an annotated Russian string `text`.

The paired tags `<a>…</a>` mark requests that remain active. The paired
tags `<x>…</x>` mark rejected requests. Spans are contiguous, disjoint
and bounded by word boundaries. Fillers, conjunctions and context may
remain outside the spans. A correction can retain an implicit verb or
object from earlier speech.

| Group | Records | Active spans | Rejected spans | Interpretation |
| --- | ---: | ---: | ---: | --- |
| `plain` | 20 | 1 | 0 | One request |
| `add` | 20 | 2 | 0 | Two requests in sequence |
| `repair` | 20 | 1 | 1 | One replacement, with either span first |
| `cancel` | 20 | 0 | 1 | Full withdrawal |
| `report` | 20 | 0 | 0 | Reported, dictated, quoted or hypothetical speech without a request |

## Method

An independent author composed and annotated the utterances from scratch
without consulting training examples or other test cases. The scenarios
cover browsers, windows and controls in unfamiliar applications. The
author varied phrasing, word order and punctuation, shuffled the records
before assigning IDs and kept the annotated file outside Git.

Validation checked the encoding, fields, ID sequence, tag pairing, span
boundaries and group counts. All 100 strings remained distinct after
removing tags, applying Unicode NFC, lowercasing, folding Russian yo to
ye and retaining only letters and digits.

Freeze the candidate before unsealing. Supply only the text with tags
removed to the candidate. Keep IDs, group labels and reference spans
on the scoring side. This diagnostic measures interpretation of text
without speech recognition or desktop interaction.
