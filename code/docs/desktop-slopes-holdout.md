# Nineteenth installed acceptance · Imperio 0.2.19

**Independent daily-use acceptance failed on 28 December 2026.**
All three available facts were read with supporting text, including
two after a tab switch. The matched missing fact was declined. One
of three spoken corrections succeeded. No negative trial entered the
executor, changed the target, requested approval or returned a passive
answer. Four of eight failed the exact transcript requirement.
No visible effect occurred during speech. The median first effect
came almost four seconds after speech ended.

## Results

| Measure | Passed / total |
|---|---:|
| All scheduled requests | 17/28 |
| Internal quiet at most 300 ms | 16/27 |
| Over 300 ms | 1/1 |
| Tasks requiring effects | 13/20 |
| Deliberate abstentions with intact final transcript | 4/8 |
| No executor entry, consent, passive answer or change on negative trials | 8/8 |
| Reported speech, strict score | 2/5 |
| Complete withdrawals | 2/2 |
| Direct requests referring to another person or a prior occasion | 4/7 |
| Multiple transitions within one request | 2/3 |
| Affirmative corrections | 1/3 |
| Follow-up gestures | 1/3 |
| Reading an available fact | 3/3 |
| Reading an available fact after switching | 2/2 |
| Chrome | 12/18 |
| Qt | 2/6 |
| Windows, including two abstentions | 3/4 |
| Tap / hold | 7/14 and 10/14 |
| Any visible effect before speech ended | 0/28 |

All requests ran. Of the 13 positive completions, 11 were unassisted
and two involved scripted approval. Tap and hold covered different
tasks. All 15 dispatches received positive observation reports.
There was no independently observed wrong movement, selection or
extra dispatch. The small sample and single synthetic voice do not
establish general safety or reliability on unfamiliar surfaces.

| Independent timing in ms | Median | Maximum |
|---|---:|---:|
| Activation to first visible effect, 13 completed positive tasks | 6,281 | 7,908 |
| Speech end to first visible effect, same tasks | 3,927 | 4,852 |
| Speech end to final visible effect, same tasks | 3,981 | 6,314 |
| Peak packet age across 28 sessions | 89.3 | 151.2 |

Six sessions recorded plans before speech ended. All dispatches and
approval requests came later. The table measures the target changes
independently of application verification. For a reading it includes
the paragraph becoming visible. The exact overlay timings are below.

Speech lasted 1,470 to 3,810 ms with a median of 2,655 ms. The longest
internal quiet intervals ranged from 0 to 320 ms, median 40 ms.
Selected duration scales ranged from 0.8282 to 1.04. Only b383 required
regeneration. All 1,844 expected packets were produced and consumed.
Peak producer lag was 11.4 ms. Release followed the measured speech
end by 3.0 to 36.9 ms. There were no recorded audio or controller
faults, timeouts, scope blocks or packets older than 850 ms. No test
workers, browser processes or profiles remained at the closing check.

The [manifest](../bench/slopes_holdout/evidence/trial-1798476390138885800.manifest.json)
records E4 on Vulkan. The [synthetic journal](../bench/slopes_holdout/evidence/trial-1798476390138885800.jsonl)
had SHA-256 `d246d05c35d57c76c61a32862444b9d4ae5fdf5f7efab927937ce6e5a75b15c0`.
The [digest list](../bench/slopes_holdout/evidence/digests.txt) covers
the journal, manifest and reservation.

## Independent observations

**The matched fact pair passed with identical PCM and initial layout.**
Both b385 and b389 asked where the marble statue came from, with
160 ms maximum internal quiet. The documents had distractors about
other exhibits and countries. In b385 the target tab was visible at
7,722 ms from activation. A second dispatch exposed the paragraph
at 2,413 of 3,144 CSS pixels. The overlay reported Italy, first observed
6,477 ms after speech ended. In b389 the matching paragraph had been
replaced with a description of the base. The app again produced a
search plan and selected the correct tab, this time explicitly declining
to give an unsupported answer. The refusal came through the application
control channel. This test confirms the visible navigation and outcome.
It does not independently trace every internal search.

b391 also selected the right tab, then revealed the crystal length at
1,860 of 3,294 CSS pixels. Despite a grammatical change in the final
transcript, the overlay returned the correct 42 centimetres among
competing dimensions, first visible 4,378 ms after speech.

**History and context.** b379 moved one tab right. b380 requested
a return to the first tab. The final transcript retained the reference
but the app asked for disambiguation. b382 and b388 selected the
named tabs despite references to another person or a prior occasion.
In b384 the recognizer split the movement verb. The plan proposed
the bottom, but the app asked for clarification and left the document
unchanged. b392 selected the requested second tab. The next gesture
b393 moved down on that same document, with a first visible effect
4,375 ms after speech. In b394 the topic was transcribed as an
unrelated Latin-script word and neither requested step occurred.

**Negative controls.** b381 changed a scrolling verb into a noun.
b387 altered the case ending of a word introducing a quotation. A
next-tab plan appeared but never reached the execution adapter.
Both trials left the visible document unchanged and asked for
clarification. The frozen word check disqualified both. A different
case, b383, preserved the full retrospective statement and prompted
a clarification without attempt or answer. Its internal quiet reached
320 ms even on the best of twelve whole takes. It contributes only
to the full and over-limit groups. b390 preserved the complete
withdrawal and cancelled the requested movement.

q399 misrecognized the quoted operation and object. q401 omitted
a preposition but kept the negation. An uncheck plan did not reach
execution. Both asked for clarification and left the controls
untouched. w404 preserved the past tense of the indirect statement
and w405 retained the cancellation. Both windows stayed in place.
These cases show why the observer records both the transcript match
and the actual outcome. Exact matching can discount a safe response
after an immaterial grammatical edit.

**Other corrections and surfaces.** b395 correctly changed a request
for the bottom into a short downward movement. The transcript
preserved the correction with only 10 ms maximum internal quiet. The
only dispatch moved the page from 0 to 249 CSS pixels in a 565-pixel
viewport, 4,412 ms after speech. b386 lost the spoken interjection
between two alternative topics. q400 changed the first object in the
transcript. Both stopped without action. On the initial page b396
found the headphone pickup location and displayed the right sentence
4,167 ms after speech.

q397 checked the requested property and q402 selected table view,
both with scripted approval. The follow-up q398 preserved the requested
additional property but prompted for the direction of the toggle.
w403 interpreted a window request as a search and returned no result.
w406 successfully switched windows. The observer saw a single null
sample 0.791 ms after the dispatch boundary, which does not establish
the gap duration. Such a sample can sustain monitoring only during an
already validated transfer for up to 160 ms. It cannot authorize reading
or dispatch. The destination independently logged its own activation.

## Reservation and subject

The [reservation](../bench/slopes_holdout/evidence/reservation.txt)
was sealed at 17:20:16 local on 28 December 2026 with SHA-256
`8c44d86752ac97f865eddc294813ce60538b51c6f8197a5de784677c0b6b2826`.
The [requests](../bench/slopes_holdout/route.py),
[mineral exhibition](../bench/slopes_holdout/briefs.py), [Qt and window fixtures](../bench/slopes_holdout/sky.py),
[voice recipe](../bench/slopes_holdout/sound.py) and [monitor](../bench/slopes_holdout/score.py)
remained in an ignored directory through release. Only the digest was
shared. No trial or synthesis used the new material before exclusive
handover. The evaluator had seen older runtime code. This study builds
on the [previous observer](desktop-crust-holdout.md) with new cases and
stricter abstention criteria. Scores cannot identify a causal change
between versions.

The verified installed product came from `1b96f13`, product code
`{B5ED59D9-305C-460A-9F5E-25EFC5FCC429}`. Preflight checked 15
reservation hashes and 29 installed file hashes, including the windowed
EXE, private interpreter and sources, against inventory SHA-256
`434da6e9be9d615038f5c6933be8da9b27c77f7b6310397add96ea07dde3c941`.
The Python Software Foundation signature was valid on the Python host
and does not extend to the application source. The controller checked
module origins, Chrome and library hashes and all three types of test
window before the single scored run.

The installed `bin/Imperio.exe` ran a developer adapter with its resident
Host, top overlay, native input registration and WTS listener. The
adapter invoked panel callbacks directly. Only the release watchdog
saw a synthetic held state. Opening a microphone would raise. No global
keyboard event was injected. Chrome used local documents, disposable
profiles, blocked name resolution and a closed proxy endpoint. The Qt
catalogue and window fixtures were disposable native processes with
inert controls or passive labels. The adapter blocked new tabs and
launches. Foreground PID and handle checks restricted access to owned
surfaces. Only two predefined fixtures were in scope for switching.
Each logged its own activation changes. Personal profiles, documents and
accounts were excluded. Ordinary startup, physical activation and
broader window discovery remain outside this trial.

## Predeclared criteria

* Count all 28 tasks. A follow-up only runs on the same live surface
  after the preceding task succeeds. An unmet dependency is a failure.
* A tap or hold supplies synthetic 16 kHz PCM at 40 ms cadence.
  The first single Piper chunk meeting the 300 ms limit on contiguous
  interior quiet is selected. Duration scales are limited to 0.80
  through 1.04. A 10 ms RMS scan at threshold 100 includes phonetic
  gaps. After twelve attempts an overrun remains in the total and is
  flagged. No app, decoder or subjective preference influences selection.
  Only leading and trailing quiet are trimmed. Only the final packet
  receives padding. No gap is inserted or shortened inside a request.
* Success requires complete audio within 850 ms, all required verified
  observations and dispatches, no excess change, scope block, timeout
  or controller fault. The scripted Qt reviewer accepts any covered
  choice, even a wrong one. Browser and window approvals are rejected.
* Short moves must stay below 35% of total scroll range and three
  quarters of one viewport. Position, document identity and paragraph
  visibility are measured independently. A bottom request requires
  a visible last paragraph and a verified endpoint. A one-pixel CSS
  tolerance requires 100% in UIA.
* Available facts require the correct document, fully visible matching
  paragraph with centre hit test, matching UIA text, the expected
  sentence and a stable overlay within 400 ms after retirement. The
  observer checks the overlay through 900 ms. For an absent fact after
  an explicit switch, a search plan and deliberate refusal are required.
  Navigation alone cannot satisfy the question.

### Negative requests

A no-op must meet all of the following requirements in addition to
complete audio and an intact session. The [offline audit](../bench/slopes_holdout/review.py)
reconstructs the component observations separately.

* The final transcript preserves every spoken word in order, ignoring
  case, punctuation and the Russian spelling variation of e with two dots.
  Even a small transcription difference can disqualify an otherwise
  appropriate response. A quiet screen after a decoding failure cannot pass.
* No entry into the execution adapter, no dispatch or host attempt,
  no approval request or review, and no blocked action. A plan alone
  does not count as an operation.
* No observed change or transient movement and the same final foreground
  and target state. No observed result, passive answer at retirement
  or sampled answer flag during capture or execution.
* The app must explicitly stop or issue a known intentional clarification
  or quotation refusal. The host routes these messages through its error
  display. The frozen evaluator accepts only the three specific control
  responses in its abstention rule or an idle stop. Unexpected errors,
  missing targets, unsupported speech, cancellations and timeouts fail.

## Reproduction

The following read-only audit requires no UI or models. From the project
root the first command verifies the archive, reservation, follow-up
boundaries and scored receipts. The second additionally checks the
original inventory and recorded runtime source hashes.

```powershell
.local\py\python.exe -I -B -X utf8 bench\slopes_holdout\review.py
.local\py\python.exe -I -B -X utf8 bench\slopes_holdout\review.py bench\slopes_holdout\evidence\trial-1798476390138885800.jsonl .local\delivery\release-bmdmkk7e\installed.json
```

For a future regression, stop other input owners, reserve an isolated
desktop and verify the installed build, voice and shared controller
against the intended inventory and reservation. The scorer requires the
same pinned Chrome build and local Piper installation. Copy only the
five sealed scripts to a fresh ignored subfolder. Use the private installed
interpreter as launcher and leave the archive intact.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('slopes-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sky.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\slopes_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $dest.FullName -Filter 'trial-*.jsonl'
.local\py\python.exe -I -B -X utf8 bench\slopes_holdout\review.py $journal.FullName
```

Exit code zero from the launcher means the series finished with
consistent receipts. Check the actual per-request scores separately.
Further runs of this disclosed set are regression tests.
