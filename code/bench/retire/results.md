# Releasing the planner before the final speech revision

Development f7258d7, [measurement](measure.py) at 16e9974. Three
successive isolated runs on the same local ten-clip browser fixture,
A then B then C. [Report](report.py) confirmed identical code hashes
outside the compared method, PCM hashes, request order, initial pages,
initial scroll offsets and extents, and backend. Terminal ASR was identical. All arms include
the new confirmation overlap and the extra wake on release and flush.
A runs the earlier _infer from 097078f. B prevents starting a fresh
unsealed plan on release. C also cancels one already in progress.
The acoustic recognizer receives every final packet in each arm.

| Median on eight paired complete positives, ms | A | B | C |
| --- | ---: | ---: | ---: |
| Release to sealed reading | 684.5 | 391.5 | 351.5 |
| Planning overlap with decoder drain | 672.2 | 64.9 | 4.8 |
| Seal to first new token | 219.2 | 245.3 | 216.9 |
| Seal to plan publication | 763.7 | 841.8 | 760.2 |
| Speech end to first attempt | 2,253.7 | 2,080.6 | 1,989.3 |
| Speech end to visible change | 2,273.1 | 2,103.9 | 2,009.1 |
| Speech end to last visible change | 3,215.6 | 3,091.1 | 2,954.0 |
| Paired first change difference from A | 0 | −251.9 | −275.6 |
| Paired last change difference from A | 0 | −200.1 | −293.7 |

All arms scored 9/10 including one negative. The same multi-movement
positive c06 refused before input. No early or unexpected attempts, no
extra actions, no timeout. Peak packet ages 125.8, 106.7, 173.3 ms.
Across all ten, A launched eight planning calls during the final audio
drain, B and C launched none. Reader start times also include previously
queued work. Twelve, one and zero native stream readers started during
that interval. One run per arm cannot isolate thermal effects or
scheduling noise. C was not always faster. c07 took 6,716 ms from
the end of its first part in C, 6,255 in A.

UIA and the speech-only follow-up actually overlapped. On c01, c02,
c04 and c09, C began the next inference 485, 422, 425 and 529 ms before
the selection executor returned. In the previous installed 0.2.28
[comparison](../../docs/desktop-latency.md) each began about 1 ms
after return. This is not a paired isolation of the overlap effect.
The selection, receipt, scope and postcondition remain mandatory.
No second UI operation starts during the check. Independent review
after these runs found that a failed UIA response could sit in the
queue until the vote completed. A separate failure event now cancels
that check and leaves the original response for the caller. Recheck
the installed program separately.

## Local manifests in .local/independent

* retire-1798513156606243300.json SHA-256 ed7168e488a08a3636f354a240b8d854499c735a6ca083e67116dc8597927a20
* retire-1798513274986549200.json SHA-256 b89af816954ad3519d69989d4427b3a526ba03e75c27e81f263eb7fa9a3b07f3
* retire-1798513387234694000.json SHA-256 3096bb1c2eb3d2675f2e2c288ddf945414560092f79a1dc81254e0aa948fb169

Logs in retire32, retire32bc and course32/retreport.txt. The measurement
entry point exits 1 for any incomplete goal. It still writes the full
checked manifest. These arms are comparisons on familiar material,
not new acceptance.
