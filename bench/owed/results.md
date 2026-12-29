# Speech and the unfinished visit

Frozen comparison 8380efc, disclosure a26461d. Logs voices32 and
oresults32 in .local/independent. The installed 0.2.28 listener
processed 6,026/6,026 real-time synthetic frames. Maximum packet age
96.30 ms and feeder lag 16.00 ms. All turns sealed in the active epoch.
One personal-search request and one show request were blocked by an
existing speech safeguard. Keep them in the denominator. The 48 primary
texts had 27 exact matches after normalization, 9 visits, 5 explanations
of what the user wants to do, 7 factual requests and 6 show requests.
Five additional readings, all 53 timed. These share one recognizer.
Local transcript journal owed-1798511857028615600.jsonl, SHA-256
9910aaaf32414c1274ecc3d842c7c0bace1f56bf92e5bce209f2e7e33068152a.

| Model | Primary task /48 | Broad either /24 | False either /24 | Strong either /24 | Strong all /24 | Median / p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MiniLMv2 | 34 | 23 | 1 | 17 | 17 | 8.04 / 11.33 |
| RuModernBERT | 41 | 23 | 1 | 19 | 18 | 74.91 / 86.84 |
| Portable FP32 | 41 | 23 | 1 | 19 | 18 | 32.06 / 38.07 |
| Portable INT8 | 41 | 23 | 1 | 18 | 17 | 13.67 / 15.90 |

The broad primary classifier caught 24/24 with one false alarm in
each case. Eligible broad counts agree between all and either. No
strong false alerts. MiniLMv2 flagged a personal search, the others
flagged a visit alone. Initial private memory deltas for FP32 and
INT8 were 440.58 and 126.42 MiB. Load 708 and 352 ms including
tokenizer. Model load is separate from timed inference.

[Follow-up](baseline.py) in oestimate32 compared the established
speech-only visit_question verdict to the union with INT8, assuming
a visit has already happened and the user may have requested more.
Conditional on 46 eligible clips the original E4B verdict caught
11/12 facts, 6/11 show requests and had no false alarms. Median
287 ms, p95 524 ms with the usual public reset. The union caught all
23, with one false alarm on a visit alone. Requiring clear speech,
the separate visit_goal answer and requests_evidence on both readings
still retained one false and only one true among the additions.
Do not infer a lookup, a destination or any input from these votes.
No screen was read and no goal was completed in these measurements.

The [historical screen](history.py) in .local/independent/base31
found 37 past examples with a final tab-only plan, at least one
sealed recognition and just one observed verified visit. These are
not independent. They include repeated stimuli and old policies. On
the last sealed text, INT8 flagged six of eleven reported completions
that did not pass, one error that did not pass and three of 25 that
did pass. The latter three were all mistakes. The stronger rule
detected only three of eleven missed completions, plus the error and
none of the 25 passes. A broad veto would harm real simple visits.
Do not treat every classifier disagreement as an unfinished task.
