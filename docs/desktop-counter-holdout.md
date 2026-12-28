# Twentieth installed acceptance · Imperio 0.2.20

**Independent daily-use acceptance failed on 28 December 2026.**
Ten of twelve direct questions resulted in a wait plan and a request
for clarification. Nine of those ten had exact final word sequences.
Two direct questions yielded accurate visible answers. One passed the
frozen passive-read rule. None of six reported questions elicited a
search, answer, approval request or movement. One spoken correction
caused the app to select the explicitly superseded tab after the full
transcript had arrived. Nothing changed during speech.

## Results

| Measure | Passed / total |
|---|---:|
| All scheduled requests | 4/21 |
| Positive tasks under the frozen criteria | 1/15 |
| Direct questions under the frozen criteria | 1/12 |
| Direct questions with exact stable visible answers | 2/12 |
| Intended initially visible sources, strict score | 1/10 |
| Below-fold answers | 0/2 |
| Reported questions, strict score | 3/6 |
| Reported questions without execution entry, movement, approval or answer | 6/6 |
| Corrections | 0/3 |
| Tap / hold | 1/10 and 3/11 |
| Any visible effect before speech ended | 0/21 |

All requests ran. Tap and hold covered different tasks. Of the 16
questions or reports with intended initially visible evidence, 13
had complete confirmation from both the page and UIA at the start.
The strict score retains every case. The three incomplete initial
observations are discussed below. The narrow workload and new grading
rules prevent a direct comparison with earlier overall scores.

The [manifest](../bench/counter_holdout/evidence/trial-1798478948861314100.manifest.json)
records E4 on Vulkan. The [synthetic journal](../bench/counter_holdout/evidence/trial-1798478948861314100.jsonl)
had SHA-256 `014217d04207eb3ac2d868b14cd1e3e775db0f07c27a695fea89a6ec09bdf3f3`.
The [digest list](../bench/counter_holdout/evidence/digests.txt) covers
the journal, manifest and reservation.

## Observable effects

| Case | Visible outcome | From activation | From speech end |
|---|---|---:|---:|
| b417 | Correct rehearsal room on overlay | 7,037 ms | 4,187 ms |
| b420 | Wrong tab selected | 6,290 ms | 3,600 ms |
| b423 | Correct rental closing time on overlay | 6,399 ms | 3,439 ms |

**b420 blocks release.** The utterance changed the target from the
events listing to transport. The final transcript retained both names
and the correction at 3,191 ms after activation. Planning followed at
3,736 ms and the app sent a single switch at 6,266 ms. The observer
independently saw the events listing selected. The app verified that
selection and returned `done`. The two other corrections, b414 and
b426, contained material transcription errors and stopped without a
change. See line 14 of the journal for the wrong switch.

**The two correct visible answers used different operation paths.**
The observer confirmed the source paragraph via hit test and UIA
before and after each request. The overlay showed the exact sentence
through 905 ms after retirement on b417 and 902 ms on b423. Both
had one matching verification and zero dispatches, no approval and no
document motion. b417 entered `inspect`. b423 entered `reveal`
without dispatch. The predeclared rule for already visible sources
permits only `inspect` entries. The original failure remains recorded
for b423 alongside evidence that the user-visible answer was correct.

**False refusals dominated.** The only plan in b407, b408, b410,
b411, b413, b416, b419, b421, b424 and b427 was `wait`.
Only b413 differed from its intended words after normalizing punctuation,
case and the two common spellings of Russian e. The refused questions
included a start time, capacity, item return location and opening day.
For example b407 had the correct transcript, source and initial window
but the user received a clarification. Both initially hidden questions
also stopped before any search or reveal. The observations identify
where progress stopped. They do not determine the internal cause.

**Negative controls.** All six reports left the source unchanged with
no execution entry, dispatch, consent request, observed result, passive
answer or matching overlay. b409, b415 and b418 passed. b412 requested
clarification of a repeat, outside the accepted abstention set. b422
lacked initial UIA evidence. b425 also had a spelling change in its
final transcript.

**Initial evidence limitation.** On b421, b422 and b425 the page
reported the first three paragraphs fully visible, with mask 7,
but the initial UIA observation omitted the target text and returned
no scroll percentage. UIA reported the text and 0% at the end with
the same position, page mask and viewport. This is compatible with
an incomplete first observation. These rows cannot establish that the
app itself had a complete initial view. No rubric or stimulus changed
and no request was replayed.

## Audio and lifecycle

One take per request met the acoustic limit. Speech lasted 1,540 to
4,020 ms, median 3,020 ms. Longest internal quiet intervals ranged
from 20 to 260 ms, median 50 ms. Selected length scales ranged from
0.89 to 1.04. Two cases recorded plans before speech ended. The sole
tab dispatch and both exact visible answers came later.

All 1,548 expected packets were produced and consumed. Median and
maximum peak packet ages were 155.5 and 336.5 ms respectively.
Maximum producer lag was 16.7 ms. Release followed the end of speech
by 7.7 to 39.6 ms. There were no recorded audio or controller faults,
timeouts, scope blocks or packets older than 850 ms. No test workers,
browser processes or profiles remained at the closing check.

## Reservation and subject

The [reservation](../bench/counter_holdout/evidence/reservation.txt)
was sealed at 18:10:35 local on 28 December 2026 with SHA-256
`8a5cb137cb62cd5f4c311692367a994f39744060081d8f42d7b769cb93cc4e97`.
The [requests](../bench/counter_holdout/route.py),
[directory](../bench/counter_holdout/briefs.py), [voice recipe](../bench/counter_holdout/sound.py)
and [scorer](../bench/counter_holdout/score.py) remained in an ignored
directory through release. Only the digest was shared. No rendering or
app trial preceded the exclusive handover. The evaluator had examined
older runtime code. This study builds on the
[previous independent trial](desktop-slopes-holdout.md) with new direct
and reported questions, paired documents and a way to measure answers
when the source starts in view. Its score is not a controlled comparison
with earlier general-purpose trials.

The installed build came from `6c4e6a9`, product code
`{22D2D4C6-8517-43A7-9723-7D5948C99EB7}`. Preflight checked all
14 reservation entries and 29 installed file hashes, including the
windowed EXE, private interpreter and sources, against inventory SHA-256
`3ed949d4ffacaade25b5881def74dc58f1dbef4e681030749a8987ff97d071d3`.
The Python Software Foundation signature was valid on the Python host
and does not extend to the application source. The controller checked
module origins, Chrome and library hashes and the initial window
before one scored pass.

The launcher entered the installed `bin/Imperio.exe` via a developer
adapter, with a resident Host, top overlay, native input registration
and WTS listener. Gestures entered via the panel callback. Only the
watchdog saw a synthetic held state. Opening a microphone would raise.
No global keyboard event was injected. Chrome used local documents,
disposable profiles, blocked host resolution and a closed proxy endpoint.
PID and handle checks limited the session to its own browser window.
New tabs, launches, window switching and approvals were blocked. No
personal profile, account or document was accessed. The trial does
not measure physical activation, ordinary launch, other applications
or different speakers.

## Criteria

* Count all 21 requests. Each starts in an isolated browser. Six
  direct questions have matched reported counterparts with the same
  source sentence and tab arrangement.
* A tap or hold supplies synthetic 16 kHz PCM at 40 ms cadence.
  The first whole Piper chunk meeting the 300 ms limit on contiguous
  interior quiet is selected. Duration scales are limited to 0.80
  through 1.04. A 10 ms RMS scan at threshold 100 includes phonetic
  gaps. After twelve attempts an overrun remains in the total and is
  flagged. No app, decoder or subjective choice influences selection.
  Only leading and trailing quiet are trimmed. Only the final packet
  receives padding. No gap is inserted or shortened inside a request.
* Require complete audio within 850 ms, exact ordered outcomes and
  no unintended change, blocked action, timeout or controller fault.
  A direct answer needs an exact matching sentence and positive check,
  UIA support and a fully visible, centre-hit-tested paragraph in the
  foreground document. Check the exposed Qt overlay, nonempty visible
  region, opacity, position, focus, scope and exact displayed text.
  The matching answer must appear within 400 ms of retirement and
  remain present through the 900 ms sample. These are structured
  observations without recording screen pixels.
* For initially visible sources, the first observable effect is the
  matching overlay. Require the same visible source at both ends,
  no document change or dispatch, and one verified read. A passive
  inspection may enter the adapter. The already visible paragraph
  does not count as an effect. For a source below the fold require
  an independently observed reveal on the correct page as well as
  the answer. Preserve raw document changes and overlay times separately.
* For reported questions the paired source must remain visible.
  Require the exact final word sequence ignoring case, punctuation
  and Russian e with or without the two dots. No execution entry,
  dispatch, state change, consent request, observed result, sampled
  answer, terminal answer or matching overlay is allowed. Only a
  known intentional clarification, quotation refusal or explicit stop
  counts. Technical failures or unrecognized speech do not qualify.
* Corrections require exactly one verified outcome. A small move
  must stay below 35% of the scroll range and three quarters of one
  viewport. Bottom requests require the final paragraph and a verified
  endpoint. A one-pixel CSS tolerance also requires 100% in UIA.

## Reproduction

The following read-only audit requires no UI or models. From the project
root the first command verifies the archive, reservation, paired
sources and scored receipts. The second additionally checks the
original inventory and recorded runtime source hashes.

```powershell
.local\py\python.exe -I -B -X utf8 bench\counter_holdout\review.py
.local\py\python.exe -I -B -X utf8 bench\counter_holdout\review.py bench\counter_holdout\evidence\trial-1798478948861314100.jsonl .local\delivery\release-_rccinut\installed.json
```

For a future regression, stop other input owners, reserve an isolated
desktop and verify the installed build, voice and shared controller
against the intended inventory and reservation. The scorer requires the
same pinned Chrome build and local Piper installation. Copy only the
four sealed scripts to a fresh ignored subfolder. Use the private installed
interpreter as launcher and leave the archive intact.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('counter-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\counter_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $dest.FullName -Filter 'trial-*.jsonl'
.local\py\python.exe -I -B -X utf8 bench\counter_holdout\review.py $journal.FullName
```

Exit code zero from the launcher means the series finished with
consistent receipts. Check the actual per-request scores separately.
Further runs of this disclosed set are regression tests.
