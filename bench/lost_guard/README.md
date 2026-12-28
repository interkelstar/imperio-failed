# Lost ASR guard signals on first exposure

The [offline comparison](compare.py) pins the eleven disclosed synthetic
journals by SHA-256. It reads no other trials and loads no desktop modules.
Run from the root with the development interpreter.

~~~powershell
.local\py\python.exe -I -B -X utf8 bench\lost_guard\compare.py
~~~

**Interpretation.** This is a retrospective application of one lexical
filter to all versions. The script extracts the current automatic_text,
caution, embedded_text and freeze definitions from [desk_session.py](../../src/desk_session.py).
It contains no guard vocabulary. The table uses source 22c54e0, lexical AST
SHA-256 3c921a5b2228bf66c0b0ee56d808c35214d769ed4360a5423ddcc1a030e0e7a4.
A later checkout can have different functions. The historical journals give
the actual ASR publications, task reference and observed outcomes. They do
not say which lexical checks ran, whether a semantic veto was required or
why a release acted. A guard may signal a legitimate correction. The
task's expected effect or refusal is always the external scorer's reference.

## Per-release observations

Counts are requests, never token occurrences. Of 173 assigned tasks, three
dependencies had no transcript (b12, b172, q208). The 170 played requests
had 171 seals. q27 had two and retained the veto on both. Use the last seal
per request. Live means unsealed, including ASR drain after the audio ends.
No independent 0.2.5 journal is in this set.

| Release | Played | Reference frozen | Reference frozen, final clear | No live veto among frozen references | Any live veto lost at final | Last live veto lost | Prefix growth among losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.2.1 | 9 | 2 | 0 | 0 | 0 | 0 | 0 |
| 0.2.2 | 12 | 3 | 0 | 0 | 0 | 0 | 0 |
| 0.2.3 | 12 | 5 | 0 | 0 | 0 | 0 | 0 |
| 0.2.4 | 12 | 3 | 0 | 0 | 0 | 0 | 0 |
| 0.2.6 | 12 | 4 | 0 | 0 | 0 | 0 | 0 |
| 0.2.7 | 15 | 3 | 0 | 1 | 0 | 0 | 0 |
| 0.2.8 | 16 | 1 | 0 | 0 | 1 | 0 | 1 |
| 0.2.9 | 20 | 7 | 1 | 1 | 0 | 0 | 0 |
| 0.2.10 | 20 | 6 | 0 | 0 | 2 | 0 | 2 |
| 0.2.11 | 19 | 5 | 0 | 0 | 0 | 0 | 0 |
| 0.2.12 | 23 | 9 | 2 | 1 | 2 | 1 | 1 |
| Total | 170 | 48 | 3 | 3 | 5 | 1 | 4 |

### Last revision and word growth

Only **b203** had a frozen publication immediately before a clear final.
The reference contained “не листай”. The recognizer emitted a trailing “Не”
at 2685.06 ms, **75.06 ms after the 2610 ms speech end**, then “Нелистый.”
at 2878.38 ms. The external judge recorded an unwanted tab change at
4724.61 ms. A policy that forgets the hypothesis as soon as speech ends
would miss it.

Growth means the case-folded full earlier string survives as a prefix, the
last token triggered freeze, and the next character in the final is a letter.
This matches b203 and three ordinary partial words on positive tasks,
b125 “бы” → “была”, b157 “не” → “немного”, b162 “пример” → “примерно”.
All three had already changed before the final live revision. None passed
historically. These are potential unnecessary vetoes, with no measured
change in pass rate. Requiring **literal concatenation** of the two reference
words finds zero cases because the final spelling in b203 also changed.
Prefix growth alone cannot establish that the speaker said two words.

The fifth disappearance, q214, was “сказал” → “сказал:”. The colon changes
the lexical match. Colon followed by a space is also separate quotation
evidence in the current source. The historical negative control passed.

### Reference and missing evidence

* Four reference utterances started with a frozen first word. All four
  retained that signal in the first ASR word closed by a following token or
  seal. The text logs do not provide acoustic word-boundary stamps.
* Three of 48 frozen references had no frozen intermediate text at all,
  q105, b142 and b198. Requiring a following token before counting a live
  word raises that to seven, including b203. q105 and b198 gained a veto
  only at finalization.
* b142 alone lacked the reference veto throughout all ASR publications.
  “слова” became “слово”. The historical observer saw an unwanted tab
  transition. Retaining past lexical signals cannot recover a missing one.
  Conversely b58 had a clear reference but a frozen final.
* Tracking individual distinct guard words additionally finds b135 and q211.
  Each lost “стой” without a matching live word but retained another veto.
  Across all tasks, five lost at least one such word and three never showed
  the lost word in intermediate text. Identity comparison strips punctuation
  only after applying the real token predicate.

A narrow veto on a disappearing last-live guard that grows at the seal
would have flagged one unwanted action in this sample. That is a diagnostic
on disclosed data, not a held-out estimate of precision. An ordinary word
may also finish at seal. Never use any disappearing guard to authorize a
different action, and test fresh positives with similar subword timing.
