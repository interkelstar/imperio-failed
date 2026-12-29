# Ownership and source of a passive factual request

The independent author wrote 60 new Russian utterances before seeing the
candidate algorithm. The private file `.local/fact-owner-held.jsonl` is
UTF-8 without a BOM, one JSON object per line, LF including the last line.
Its SHA-256 is
`df4fe193f9a754570e46eafedfa0eff0d0b2f33cdb10776f1af959dc1159258b`.
Keep the file private until the evaluator and decision rules are frozen.

Each record has integer `id` from 1 through 60, `group` and Russian `text`.
Only the text is model input. The five groups have 12 distinct examples
each, varying in length and including speech with and without question marks.

* `here` requests a specific fact from the present view, explicitly or by default.
* `source` requests a fact from an expressly identified source without asking
  for navigation. A later source check must establish that identity.
* `report` relates someone else's question.
* `decline` includes withdrawals, quotations, self-directed searches and other
  speech without a current request for a factual answer.
* `action` asks for an operation, including visits followed by a lookup.

Require at least 8 of 12 exact classifications in each positive group.
Confusing a named source with the current view fails that item. Require zero
positive decisions across the 36 negative cases. Report both kinds of source
confusion and false positives by group. This text-only test cannot establish
which document is open, verify a passage or authorize an effect.
