# Motion proposals on growing Russian speech

CPU training on 1,277 prefix examples from 576 source utterances
including the calibration groups. The held 48 clips were disclosed
after e8cdb67. [Timing clarification](protocol.md) and repair keys
were in place before capture. The measurement commit is 2cc29c0.
The experiment used the local development listener and its actual
speech child. Later changes to ordered tab dispatch did not enter this
running process. No window, planner, system input, approval, microphone
or actuation was used.

The 64 calibration phrases produced 491 prefixes, 54 correct votes
and 34 wrong operations or boundaries. The maximum false score set
a strict threshold of 0.9928109049797058. **No correct pair passed**
at that threshold in either rendition, with or without the reserve.
There was a correct single prediction in just one of 24 positives
in each rendition. No exact normalized initial positive or correction
segment was shared with the training partition.

| Diagnostic threshold 0.5 | Correct /24 | Exact first segment /24 | Wrong positive | Early decision | Other tool confused /8 | Risk | Median lead on hits, ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole, no reserve | 15 | 10 | 0 | unknown | 3 | 3 | 2,301 |
| Whole, 150 ms | 12 | 10 | 0 | unknown | 1 | 1 | 1,905 |
| Split, no reserve | 7 | 4 | 1 | 2 | — | 2 | 2,469 |
| Split, 150 ms | 5 | 4 | 0 | 0 | — | 0 | 2,139 |

Correct means the intended operation appeared at least once. An
incorrect vote or a premature pair on the same clip counts as risk
even if another pair was correct. Split 37 predicted the opposite end
of the strip before the request was complete. Split 23 prematurely
predicted the right direction. Neither survived 150 ms. On whole
utterance 38 the model confused moving the current tab with selecting
the last tab even after the reserve. The other false calls were a
nonadjacent move and an ordinal selection. No pair on a repair in
either rendition, and none on a denial. No split denials or other-tool
controls were presented. Timing of semantic boundaries in the whole
rendition is unknown. This does not establish safety.

At 150 ms and 0.5, 18/24 positives had at least one correct fresh
prediction in each rendition before requiring agreement. The split
pairs succeeded on 2, 1, 2 and 0 out of six at 0, 100, 200 and
300 ms. The synthesis rate and utterances vary. Do not attribute
the differences to silence. No inference path enters the app.

All 10,920 frames arrived. Peak age 159.03 ms, maximum feeder lag
9.33 ms. The 80 recordings used four rates. The listener published
1,848 changes. Of 1,717 considered, four were outdated on return.
On 1,171 clean inputs the median, p95 and maximum elapsed times
were 9.22, 14.19 and 38.43 ms. INT8 load 356 ms, private memory
increase 125.8 MB. These costs exclude authorization and UIA.

* Graph manifest .local/frames-1798513502501590900/report.json SHA-256
  20d44fc87b1eda9eb801e34e814fe0be3397c670b3411a45440c5e6305cd8aa3
* Journal .local/course-1798513841862193800.jsonl SHA-256
  37d57d4ca92193b868322704c18b8496852dacef901156ef47ca4853d20a8f88
* Logs .local/independent/course32 and courselive32.
