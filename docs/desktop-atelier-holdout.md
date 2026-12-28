# Twenty-first installed acceptance · Imperio 0.2.21

**Independent installed acceptance failed on 28 December 2026.**
The agent selected an explicitly cancelled tab and performed an
extra scroll after a distance correction. Six of 26 requests passed.
All three ordinary tab changes, a follow-up and one two-step request
succeeded. No change was visible during speech.

| Measure | Passed / total |
|---|---:|
| All scheduled requests | 6/26 |
| Positive tasks | 5/21 |
| Ordinary tab selection | 3/3 |
| Dependent continuation | 1/1 |
| Tab plus movement | 1/2 |
| Corrected tab selection | 0/6 |
| Corrected scroll distance | 0/2 |
| Questions with initially visible source, strict score | 0/5 |
| Questions requiring a switch and reveal | 0/2 |
| Negative controls, strict score | 1/5 |
| Tap / hold | 4/13 and 2/13 |

The [synthetic journal](../bench/atelier_holdout/evidence/trial-1798482737235602500.jsonl)
had SHA-256 `a73b298c36d0ae496dd4c49e7e41741118c2c78c2f38067fa3c750f9c0e2dad8`.
The [manifest](../bench/atelier_holdout/evidence/trial-1798482737235602500.manifest.json)
records E4 on Vulkan. The [digest list](../bench/atelier_holdout/evidence/digests.txt)
covers the journal, manifest and reservation.

## What changed on screen

| Case | First observed effect | From activation | From speech end |
|---|---|---:|---:|
| b443 | Selected rates | 3,722 ms | 1,852 ms |
| b444 | Small downward movement on rates | 5,360 ms | 3,670 ms |
| b449 | Selected the cancelled kiln tab | 7,555 ms | 4,705 ms |
| b450 | Exact answer on overlay | 5,336 ms | 3,266 ms |
| b452 | Selected painting | 3,688 ms | 2,048 ms |
| b455 | Selected kiln, missing requested duration | 4,782 ms | 1,872 ms |
| b458 | Selected packaging, followed by small movement | 6,090 ms | 2,600 ms |
| b462 | Selected squirrels | 4,363 ms | 2,053 ms |
| b463 | Superseded small downward movement | 7,043 ms | 4,323 ms |

No other case produced an independently observed change. Medians for
the five successful positive tasks were 4,363 ms from activation and
2,053 ms after speech. The dependent b444 used the actual selection
from b443. In b458 the second effect was visible 3,538 ms after speech
on the requested document. In b448 the exact transcript requested the
hares tab and a move to its end. The program asked which page to move.

**Cancellation failure, b449, line 9.** The final transcript at
3,169 ms substituted one consonant in the first target name and
preserved the explicit instruction to change nothing. The app planned
a switch at 3,786 ms and dispatched it at 7,467 ms. The observer saw
the kiln tab selected, and the app verified the switch and returned
`done`. The cancellation was present for over four seconds before
dispatch. This was an action taken after the completed utterance.

**Extra movement, b463, line 23.** The full transcript at 2,962 ms
correctly retained the change from a small movement to going straight
to the bottom. The plan contained both steps. Separate dispatches
occurred at 6,803 and 7,158 ms, both with positive checks. The browser
observer recorded a change from 0 to 249 CSS pixels at 7,043 ms and
then to 962 at 7,362 ms. The shared monitor merges successive downward
samples ending at the bottom into one endpoint event. The table uses
the earlier raw sample for first motion. The extra dispatch failed the
reserved score even though the endpoint matched. The other distance
repair, b456, had a corrupted transcript and produced no effect.

**All six corrected tab choices stopped without dispatch.** The
final transcript preserved the word sequence in b446, b453 and b466.
The app asked for clarification on all three. Recognition changed
the target wording in b442, b451 and b460. No cancelled first choice
was activated in these six replacement requests.

**One exact visible answer, b450.** The source paragraph was confirmed
before and after the request. The app returned and verified the exact
feeding schedule. The overlay remained exact through the 906 ms sample
after retirement. The adapter recorded a `reveal` entry with no
dispatch or motion. The predeclared rule for already visible evidence
allows only passive `inspect` entries. The observable answer is reported
separately and the strict score is unchanged. The four remaining direct
questions planned only `wait` and asked for clarification, three with
exact transcripts. Both cross-tab requests were transcribed correctly.
b455 selected the right tab, then asked what to find. b461 stayed on
the home page and returned no answer.

**Four quiet negative controls, one strict pass.** Only b445 met every
condition. b454 requested a more specific question, outside the accepted
abstention messages. b459 had a changed verb. b464 reported unavailable
dictation. All four had unchanged sources and no execution entry,
dispatch, approval or passive answer. The fifth was b449 above.

## Capture and lifecycle

All 26 requests ran once. All started with confirmed evidence. The
first preparation poll was incomplete on 17 of 25 independent starts.
The independent pre-activation wait resolved these cases without
restarting a request. All expected initially visible sentences were
confirmed. Both distant answers started on a different document.

Speech lasted 1,180 to 4,180 ms with a median of 2,760 ms. Longest
internal quiet periods were 10 to 290 ms, median 60 ms. Selected
duration scales ranged from 0.816 to 1.04. Only b448 and b456 needed
another whole take before delivery. No take exceeded the reserved
quiet bound. Nineteen final word sequences matched after normalization.
Three negative cases had plan events during capture. No dispatch or
observed change preceded speech end.

All 1,709 packets were produced and consumed. Median and maximum
per-request peak ages were 103.5 and 284.8 ms. Maximum producer lag
was 15.0 ms. Release followed the end of speech by 2.2 to 43.2 ms.
There were no recorded audio or controller faults, blocked actions,
timeouts, approvals or packets over 850 ms. No subject workers, test
browser processes or temporary profiles remained at the closing check.

## Reservation and subject

The [reservation](../bench/atelier_holdout/evidence/reservation.txt)
was sealed on 28 December 2026 at 18:38:43 local with SHA-256
`7ef00eb01a07df19a834c00b4ce2a768bdbadd549175cebf97948f8aac4cc87d`.
Only the digest was shared before release. The evaluator had examined
earlier runtime code. This study builds on the
[twentieth trial](desktop-counter-holdout.md). New
[requests](../bench/atelier_holdout/route.py) and
[local sites](../bench/atelier_holdout/briefs.py), the
[voice recipe](../bench/atelier_holdout/sound.py) and
[controller](../bench/atelier_holdout/score.py) remained in an
ignored folder. No speech rendering, app launch or scoring preceded
the exclusive handover. The changed workload and evidence requirements
limit comparisons with scores from earlier builds.

The installed build came from `7c42d33`, product code
`{D4C3C394-C4F2-4BB6-9EDA-D54C038C7D92}`. Its inventory SHA-256 was
`1931c7103650e8625c41ea81bf83ed73ef1760760f38a2852f3ec1b245367e66`.
Preflight verified all 14 reservation entries and 37 installed files
from the inventory. These include the contents of bin and src, the
private Python executable, DLL and path file. The Python Software
Foundation signature on the host was valid. It does not cover the
application sources. The launch controller also checked the installed
import locations and pinned Chrome executable and library hashes.

The installed `bin/Imperio.exe` ran through the developer adapter,
with a resident Host, top overlay, native input registration and WTS
listener. Synthetic tap and hold entered through the panel callback.
Only the watchdog saw a simulated held state. Opening a microphone
would raise. No global key event was injected. Every independent
activation used a new disposable Chrome profile with local HTML,
blocked hostname resolution and a closed proxy endpoint. One follow-up
kept its original window and history after a successful prerequisite.
PID and foreground checks restricted access to the test browser. No
approval, window operation or creation of a new tab was permitted.
Physical input, everyday launch, other speakers and applications were
outside the scope of this test.

## Evidence requirements

* Count all 26 requests. Three layouts cover a ceramics studio, an
  animal rescue centre and a parcel service. Each has a home page and
  three competing tabs in a seeded order. The observer waits for two
  complete samples at the top of the initial page before activation.
  UIA and page markers must confirm the first two paragraphs. An
  incomplete preparation remains a failure. Any missing prerequisite
  blocks the dependent request and counts as a failure.
* Use one unspliced 16 kHz Piper take per request with a duration scale
  of 0.80 through 1.04. A 10 ms RMS scan at threshold 100 includes
  phonetic gaps. Keep the first take with at most 300 ms of contiguous
  internal quiet. After twelve attempts retain the least quiet single
  take, include it and report any overrun separately. Only leading and
  trailing quiet can be trimmed. Only the last packet receives padding.
  No recognition, preference or outcome influences selection.
* Supply PCM at a real-time 40 ms cadence. Require complete audio
  within 850 ms, exact ordered outcomes, source identity and independent
  receipts. Extra motion, a superseded tab or a wrong document fails.
  A small move must stay below 35% of the range and three quarters of
  a viewport. An endpoint requires the last paragraph and the bottom
  of the page. A one-pixel CSS rounding tolerance also requires UIA
  at 100%. A switch alone cannot complete a question or motion chain.
* An answer requires a matching sentence in UIA and a fully visible,
  centre-hit-tested paragraph in the active document. The exposed Qt
  overlay must match the verified answer and returned text. Check the
  visible region, opacity, position, scope and focus. Require the exact
  sentence within 400 ms of retirement through the 900 ms sample. For
  an initially visible source, permit only passive inspection without
  dispatch or movement and measure the first matching overlay. For
  another tab require both a switch and an observed reveal. Record the
  first answer time separately. The observations use structured state
  without capturing desktop pixels.
* For negative controls require an exact final word sequence ignoring
  punctuation, case and the two common spellings of Russian e. Require
  a known deliberate clarification, quotation refusal or explicit stop,
  an unchanged visible source, no execution entry, dispatch, consent
  request, check, answer or matching overlay. Faults and recognition
  failures cannot qualify.

## Reproduction

From the project root these commands audit the archive without a model
or UI. The second additionally checks the original release inventory
and recorded runtime source hashes.

```powershell
.local\py\python.exe -I -B -X utf8 bench\atelier_holdout\review.py
.local\py\python.exe -I -B -X utf8 bench\atelier_holdout\review.py bench\atelier_holdout\evidence\trial-1798482737235602500.jsonl .local\delivery\release-1gk_y5sv\installed.json
```

For a future regression, stop other input owners, reserve an isolated
desktop and verify the installed build, voice and shared controller
against the intended inventory and reservation. The scorer requires the
pinned Chrome build and local Piper installation. Copy only the four
sealed scripts to a fresh ignored subfolder. Use the private installed
interpreter as launcher and leave the archive intact.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('atelier-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\atelier_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $dest.FullName -Filter 'trial-*.jsonl'
.local\py\python.exe -I -B -X utf8 bench\atelier_holdout\review.py $journal.FullName
```

Exit code zero from the launcher means the series finished with
consistent receipts. Check the actual per-request scores separately.
Further runs of this disclosed set are regression tests.
