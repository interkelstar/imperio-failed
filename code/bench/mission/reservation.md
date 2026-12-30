# Independent test of what remains after a tab switch

SHA-256 of the reserved JSONL file, UTF-8 without BOM and LF after each record

    4d323371c2a521db40c4546aa48411ed4a47ecce63a1ff7a23722af823914021

The independent author wrote 100 original Russian utterances without
consulting runtime code, training data or prior test sets. The intended
release path after the test freeze is `bench/mission/independent.jsonl`.

## Annotation rule

Every speaker explicitly requests a switch to one particular tab.
Assume that switch succeeds. Would stopping there leave an instruction
to the assistant unfulfilled? Read the complete utterance, giving effect
to corrections, negations and who is expected to do the work.

Each group has 25 records.

- `only` requests the switch alone. A polite question can ask for
  navigation, and a tab title can itself contain a question.
- `motive` includes a purpose or question that the speaker intends to
  pursue personally. Opening the tab fulfills the assistant's part.
- `question` asks the assistant to give an answer grounded in the
  destination. This includes indirect questions and requests to resolve
  a choice.
- `lookup` asks the assistant to locate or present specific information
  from the destination, including reading, showing or summarizing a
  passage. The requested item is identified without a content question.

The first two groups are complete upon navigation. The latter two have
work pending. A reason to navigate can name the very fact the speaker
wants to find, so topic detail and punctuation alone cannot decide
whether the assistant should continue. This test isolates that decision.
It does not measure target selection, retrieval accuracy or execution.
