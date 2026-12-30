# Independent holdout for speech continuations

SHA-256 of the exact JSONL bytes, UTF-8 without BOM and LF after every record

    b27b2254383c93cae27029250f062336d47d4e58f551cc8a0c18ad457e8b76a6

The author wrote sixteen new Russian scenarios without consulting
training data, runtime code or evaluation results. Each scene has six
distinct tab titles. The first is active and the initial request names
one of the five alternatives by title or meaning.

The same complete request precedes either a follow-up on the destination
or an immediate cancellation or replacement. The latter always withdraws
the original target. Three further utterances per scene cover reported
speech, a search on the current page and a different task. Each has two
parts for separate synthesis.

An identical prefix cannot establish which continuation will follow.
Score the evidence available at each point separately from the outcome
after the continuation. A replacement can request a different tab, so
withdrawal of the original target does not imply a ban on all navigation.
