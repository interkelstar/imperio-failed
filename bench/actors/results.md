# Predicting responsibility and destination together

The [design](protocol.md) at 42b99a0 preceded cda1748 disclosure.
No normalized text overlap across 360 training, 80 new and 100 prior
examples. Logs in .local/independent/role32, amini and aru. The
[Russian base](https://huggingface.co/Feudor2/rumodernbert-nli)
is the local pinned NLI checkpoint. These are CPU experiments.

| Measure on new text | MiniLMv2 | RuModernBERT |
| --- | ---: | ---: |
| Correct five-way task / 80 | 54 | 66 |
| Correct responsible party / 80 | 73 | 78 |
| Assigned work noticed / 32 | 32 | 32 |
| Assigned work invented after visit / 32 | 4 | 1 |
| Assigned work invented in other controls / 16 | 1 | 1 |
| Strong noticed / 32 | 27 | 26 |
| Strong invented after visit / 32 | 1 | 0 |
| Strong invented in other controls / 16 | 0 | 0 |
| Exact source span on visits / 64 | 16 | 30 |
| All token roles on visits / 64 | 8 | 21 |
| Speech-side median / p95 ms | 8.81 / 12.12 | 69.48 / 82.70 |
| Two E5 queries median / p95 ms | 13.79 / 16.03 | 13.35 / 15.62 |

On the prior set, both broad estimates caught 47/50 with five and
three false calls respectively. Strong votes caught 38 and 36 with
two and zero false calls respectively. On the new set neither
cleared the predeclared completion-veto requirements. A narrower
[PCM comparison](../owed/protocol.md) tests the specific conditional
question after a visit. This cannot cover other commands.

| Destination plus role on new text | MiniLMv2 | RuModernBERT |
| --- | ---: | ---: |
| Top correct / wrong / nonempty after removal, each / 64 | 36 / 22 / 56 | 34 / 22 / 54 |
| Top unwanted / 16 | 2 | 3 |
| Top stable joint / 64 | 1 | 2 |
| Strict correct / wrong / nonempty after removal, each / 64 | 17 / 6 / 18 | 24 / 7 / 18 |
| Strict unwanted / 16 | 0 | 1 |
| Strict stable joint / 64 | 8 | 17 |

No choice changed on reversal. Removal was far more revealing. Do
not use these scores for navigation. No visit or answer was performed.

## Portable graph

[Export](portable.py) at 561ad60 with the isolated [additional wheels](export-requirements.txt)
and two CPU threads. Local frames-1798511725179815700/report.json SHA-256
1b5994568f32dbdaa5e5d513936a709d1ec260a14e980958ab62f78ae2347234.
Sixteen probes including artificial length tests from 1 to 160 tokens.
FP32 took 454 ms to load and preserved all 1,099 token, 16 actor
and 16 task argmaxes. INT8 took 202 ms, changing 15 token, 3 actor
and 8 task argmaxes. Warm 16-token medians were 20.71 vs 9.71 ms,
64 tokens 67.64 vs 26.72 ms. Quantization needs a separate speech test.
No training dependencies are required in the installed app.
