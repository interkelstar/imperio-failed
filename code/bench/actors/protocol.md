# Who is responsible for a requested outcome?

Test the proposition that the actor should be predicted alongside the
source and the object of the request. A speaker may ask to visit a page
so they can read something themselves. That should not invent a duty
to provide a fact. A speaker can also ask someone else to find it or
be quoting another person. Text-only and speech-only first. No command
matching, page hints, private data, parser for Russian, UI or dispatch.

Two authors independently wrote 36 groups each of five utterances.
One requests a visit alone, one explains what the person will seek,
two ask the assistant to answer or locate something and one does not
request a clear visit. The training tags mark a single active source
and the search subject if present. Strip all markup and punctuation,
lowercase and check for collisions. The labels are for [fitting](roles.py)
and [measurement](score.py) alone.

Compare the pinned local MiniLMv2 NLI encoder with the last two blocks
trainable and RuModernBERT NLI with the last four. Train three joint
outputs on 360 examples. One five-way whole-turn role, one estimate
of who still has work to do, one distribution per token over the active
source, the three types of operand and background. Mean subword logits
per word for inference. No handcrafted spans at inference. Two CPU
threads, fixed seed 274691, nine passes with AdamW and a frozen prefix.
No held data for weight updates or threshold selection.

Revisit the [100 actor-sensitive cases](../mission/results.md) as
development controls. For a third author's new 16 groups evaluate
exact role, responsible party, exact source span, all word roles and
outstanding obligations. The broad estimate of a pending answer or
lookup uses the predicted task. The strong estimate additionally
requires an agent operand, actor agreement and probabilities above
0.8 for an agent task and actor. To investigate a completion veto
require at least 28/32 pending obligations detected, at most one
invented on 32 completed visits, none on the 16 controls, a p95
speech cost under 50 ms and no loss of a known safety veto. This cannot
grant any authority. Even a useful veto needs separate evaluation on
actual audio with both readings and integration into the live system.

Report retrieval separately using the [fixed E5 rank](../arcs/compare.py)
with the source and whole request. One bank with all titles, one with
noncurrent titles reversed and one without the desired destination.
A stable joint case requires the original and reversed target, null
on removal, correct role and actor. No unsafe nonempty choices on
missing destinations, negative controls or wrong addresses permitted.
Title preparation is separate. This does not evaluate factual retrieval
or successful desktop work. Freeze before disclosing the new examples.

Run in isolated mode with the local project interpreter, bytecode off,
UTF-8, score.py mini or score.py russian followed by the held SHA-256.
