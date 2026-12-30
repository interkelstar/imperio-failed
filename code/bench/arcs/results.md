# Directed speech roles · 29 December 2026

**Do not use the model to operate an application or select evidence.**
The more restrictive linked decision got 9 of 32 sources right
and proposed five unwanted changes on 32 controls. On removing each
requested destination in turn, it proposed a remaining destination
in six cases. It recognized that a question was outstanding on all
16 fresh requests about another page. It also suggested a question
on four of eight simple visits. This motivates a separate negative
check for incomplete work. None of these scores grants any authority.

Two authors created 288 distinct training utterances in 8d6060f and
48c093a. The [comparison](protocol.md) was frozen in 71ae653.
The [reservation](reservation.md) at 035aa66 and [disclosure](fresh.jsonl)
at 2f96802 match SHA-256
fbba3bc3a57a69b8cbc7cadda6527843ddd7b3158eadf18c4b4fa51b5db2ce52.
Training and comparison ran offline once at 02:07 local, without
an application, input, server or saved model. No previously exposed
or fresh request matched a normalized training utterance.

| Fresh proposal | Right / 32 | Wrong | Unwanted / 32 | After removal / 32 | Joint new / 16 | Joint current / 16 |
|---|---:|---:|---:|---:|---:|---:|
| Flat whole | 18 | 8 | 11 | 25 | 3 | 3 |
| Flat roles | 17 | 7 | 9 | 22 | 4 | 3 |
| Linked whole | 16 | 8 | 13 | 23 | 3 | 3 |
| Linked roles | 15 | 7 | 11 | 21 | 4 | 3 |
| Flat whole strict | 6 | 1 | 1 | 6 | 3 | 3 |
| Flat roles strict | 9 | 0 | 3 | 7 | 3 | 3 |
| Linked whole strict | 6 | 1 | 2 | 6 | 3 | 3 |
| Linked roles strict | 9 | 0 | 5 | 6 | 4 | 3 |

Each joint column includes four cases with missing evidence. Among
twelve available passages per group all four strict approaches got
only one correct joint answer per group. No reordered choice changed
on the new set. On the existing questions set all four unconstrained
rankings changed a choice once after reversing the other candidates.
A raw maximum cannot resolve ambiguity.

On the older 48 source prompts the linked roles strict variant
gave eight right, one wrong and four unwanted choices. The older
48 question prompts yielded two right, one wrong and four unwanted
choices, with zero joint results on the 19 requests about another
page. Each head noticed 42/43 cross-page questions over the three
sets. The flat head raised five false alarms on 18 simple visits
and the linked head six. All comparisons use complete synthetic
text. Acoustic errors, cancellation, observation and subsequent
steps are outside this comparison.

Training including E5 startup took 8.71 s. Speech-only median and
p95 across 160 requests were 8.06 and 13.83 ms for the flat model,
8.12 and 14.41 ms for the linked model. Including query encodings
these were 22.74 and 38.73 ms, 23.58 and 40.16 ms respectively.
The linked path missed even the 40 ms target for cached pages.
Journal .local/arcs-1798506432465308500.jsonl, SHA-256
2528ed1cb186a46c37da063f0cbe732952a55b03b4cdb97d5e38d8ad0caa477a.
See .local/independent/arcs30/arcs.txt for counters.
