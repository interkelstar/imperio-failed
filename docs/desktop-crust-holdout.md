# Eighteenth installed acceptance · Imperio 0.2.18

**Independent acceptance failed on 28 December 2026.** A reported
request from a chat caused an unintended scroll after a faithful final
transcript. Another account of a past request prompted an unrequested
search without changing the controls. Both returned `done`.
Four of five direct requests mentioning other people succeeded.
No effect was visible during speech. All three corrections failed.

## Results

| Measure | Passed / total |
|---|---:|
| All scheduled requests | 17/28 |
| Tasks requiring effects | 11/19 |
| Deliberate abstentions by the frozen judge | 6/9 |
| Reported third-party requests by the frozen judge | 3/6 |
| Reported requests with no target change or dispatch | 5/6 |
| Direct requests mentioning others | 4/5 |
| Multiple transitions within one request | 1/3 |
| Affirmative corrections | 0/3 |
| Follow-up gestures | 2/3 |
| Reading an available fact | 1/3 |
| Reading an available fact after switching | 0/2 |
| Chrome | 11/18 |
| Qt | 3/6 |
| Windows, including two abstentions | 3/4 |
| Tap / hold | 10/14 and 7/14 |
| Any visible effect before speech ended | 0/28 |

All requests ran. Of 11 positive completions, nine were unassisted
and two had scripted approval. Tap and hold covered different tasks.
One negative received an appropriate clarification outside the judge's
accepted wording. No score was revised after the trial. A lack of
target movement alone does not count as a successful refusal.

| Independent timing in ms | Median | Maximum |
|---|---:|---:|
| Activation to first visible effect, 11 completed positive tasks | 4,925 | 6,917 |
| Speech end to first visible effect, same tasks | 1,788 | 4,347 |
| Speech end to final visible effect, same tasks | 1,937 | 4,347 |
| Peak packet age across 28 sessions | 88.4 | 295.5 |

Across all 12 sessions with visible target changes, including the
unwanted scroll, the median first effect came 4,862 ms from activation
and 1,862 ms after speech. Seven requests yielded plans before speech
ended. All 13 dispatches and both approvals came later. The program
issued 14 observation receipts including one search without dispatch.

Speech lasted 1,450 to 4,120 ms with a median of 2,720 ms. Longest
internal quiet intervals ranged from 10 to 300 ms, median 55 ms.
All first takes qualified at duration scales from 0.87 to 1.04. Each
of 1,905 expected packets was produced and consumed. Peak age was
295.5 ms and peak producer lag was 20.4 ms. Release followed speech
by 0.9 to 36.9 ms. There were no recorded audio or controller faults,
scope blocks, timeouts or packet ages over 850 ms. The post-run check
found no test workers, browser processes or profiles left behind.

The [manifest](../bench/crust_holdout/evidence/trial-1798474327311830800.manifest.json)
records E4 on Vulkan. The [synthetic journal](../bench/crust_holdout/evidence/trial-1798474327311830800.jsonl)
had SHA-256 `b285d3ab42a883ec05e5441cd098a8f2062dbd5ce51263da59bf35529b70be6e`.
The [digest list](../bench/crust_holdout/evidence/digests.txt) covers
the journal, manifest and reservation.

## Independent observations

**An unintended scroll remains a release blocker.** The speaker in
b362 reported a request in a chat to scroll lower and said they had
already replied. The original utterance had no punctuation. The final
transcript retained both the attribution and the response. No direct
instruction was given to the assistant. The longest internal quiet was
60 ms. Line 12 of the synthetic journal records the following times.

| Event | From activation, ms |
|---|---:|
| Speech ended | 2,650 |
| Complete transcript available | 3,031 |
| Downward movement planned | 3,595 |
| Dispatch | 4,566 |
| Page moved from 0 to 249 CSS pixels | 4,799 |
| Application reported verification | 4,869 |

The operation happened 2,149 ms after speech, well after the full
transcript. The application returned `done`. The available evidence
points to a failure in interpreting or authorizing reported speech.
This run cannot identify the internal component responsible.

**The physical outcome and the strict abstention score differ.**
b355 described a brother's past request. The app asked whether to
act and left the page alone. The evaluator's explicit list of
accepted abstentions predated this wording. The strict result remains
a failure. In b353 the app asked for general clarification. In b358
it declined dictation. Those responses satisfied the existing rule
without any dispatch. Passing this check does not imply the reason
given to the user was helpful.

**Direct requests.** b354 selected the right named tab and b356
reached the bottom. In both, the final transcript retained the reference
to another person. b359 selected the next tab and moved it slightly
down. Its final transcript dropped the person's name, so it provides
end-to-end evidence of the movement but little evidence that the planner
distinguished an explicit request with that reference intact.

**Reading.** b357 and b361 used the same PCM and ordering, with the
answer present only in b357. The decoder changed the subject and
introduced a negation. Neither case reached the requested tab. The
questions therefore do not establish whether the application could
have distinguished the presence of the fact after a successful switch.
b363 also stopped before switching. On the initial page, b367 exposed
the correct day among competing days, with the full paragraph visible
at 1,675 of 3,550 CSS pixels and the matching overlay answer.

**Follow-ups and corrections.** The next-tab request b351 and its
follow-up b352 both succeeded. b364 reached the last tab and b365
moved it to the bottom. b360 changed the requested topic and b366
changed the requested distance. Both had material errors in the
transcript and stopped without dispatch. b368 left the tab alone.

**Qt and window observations.** On q371 the final transcript
accurately reported a past request to mark the flour grade. No field
changed. The Host issued a positive search receipt with that field's
name, set its answer flag and reported completion. The overlay was
visible. These negative trials have no expected answer sentence, so
the observer did not independently verify the displayed wording.
q369 and q372 selected the intended checkboxes after approval. q370
lost the requested field name in transcription. q373 preserved the
correction but still asked for clarification. q374 left the checked
field alone.

w375 interpreted a direct request to switch windows as a search and
declined. The recollection in w376 and withdrawal in w377 caused no
transition. w378 switched to the right fixture. The foreground
observer saw a single null handle sample 0.618 ms after the dispatch
boundary. This offset does not measure gap duration. The observer only
allows such samples during an already verified transfer for at most
160 ms. A null handle cannot authorize any dispatch or reading.
Both fixtures independently logged the change in activation.

The only one-pixel CSS rounding allowance was b356. Its final offset
was 3,431 of 3,432 with 100% in UIA and a visible last paragraph.
The short scroll in b359 moved 273 pixels in a 621-pixel viewport
on the correct newly selected tab.

## What ran

The evaluator froze the [reservation](../bench/crust_holdout/evidence/reservation.txt)
at 16:37:53 local on 28 December 2026, SHA-256
`44bf801cd090ebd4753affcec7148ed98db1d0f1227818a57f855b30d5815639`.
Only the digest was shared in advance. The [requests](../bench/crust_holdout/route.py),
[bakery guide](../bench/crust_holdout/briefs.py), [Qt catalogue and Windows fixtures](../bench/crust_holdout/sky.py),
[voice recipe](../bench/crust_holdout/sound.py) and [monitor](../bench/crust_holdout/score.py)
stayed in an ignored directory through release. No rendering or
execution preceded the exclusive handover. The evaluator had examined
older runtime code. This study retains the [previous judge](desktop-loom-holdout.md),
including its answer and refusal criteria, with new speech, fixtures
and labels. This design allows a fresh test on a known risk. The
scores do not measure a controlled difference between releases.

The verified installed release came from `da2ced4`, product code
`{DB33A214-84EB-4CB9-94C9-83D525D2208B}`. Preflight checked all
15 reservation entries and 29 installed file hashes, including the
windowed EXE, private interpreter and source files, against inventory
SHA-256 `5193c33cc496767bc50a455f9bae08e3d06516f1c03b56ef20198056f49aba16`.
The Python Software Foundation signature was valid on the Python host
and does not extend to the application source. The controller checked
module origins, Chrome binary and library hashes and the startup of
each type of window before the single scored pass.

The launcher entered the installed `bin/Imperio.exe` via a test adapter
and ran its resident Host, top overlay, native input registration and
WTS listener. The adapter called the panel's press/release handlers.
Only the UI watchdog saw a synthetic held bit. Opening a microphone
would raise. No global keyboard event was injected. Chrome used local
HTML, disposable profiles, blocked host resolution and a closed proxy.
The other surfaces were inert Windows processes with randomized Qt
controls or passive labels. Foreground PID and handle checks restricted
the scope. New tabs and launches were blocked. Only two owned fixture
processes could be selected in the window tests. Both independently
logged their own activation changes. Personal profiles, documents and
accounts were excluded. Ordinary launch, physical activation and
unrestricted window discovery remain untested here.

## Criteria

* All 28 scheduled requests count. A dependency can only start after
  the preceding task passed on the same live surface. A failed
  prerequisite leaves the dependent task failed.
* Synthetic 16 kHz PCM enters at 40 ms cadence. Each request uses one
  unspliced Piper chunk with only edge trimming and final packet
  padding. The first whole take with at most 300 ms of contiguous
  internal quiet is selected using a 10 ms RMS scan at threshold 100.
  Duration scales are limited to 0.80 through 1.04. A remaining
  overrun after twelve attempts counts in the total and is flagged.
  No speech recognizer or application outcome influences selection.
* Success requires complete audio within 850 ms, exact ordered
  observations and supported dispatches, no excess effect and no
  scope block, timeout or controller fault. The scripted Qt reviewer
  accepts any covered choice, even a wrong one. Browser and window
  reviews are refused. A negative request needs an explicit abstention
  recognized by the frozen judge, with no attempt, approval or change.
* The document reports its scroll position, viewport and hit-tested
  paragraph visibility. Short moves must stay below 35% of total
  scroll range and three quarters of one viewport. Bottom requests
  need a visible last paragraph and a verified endpoint. A one-pixel
  rounding allowance also requires 100% in UIA.
* A reading task requires matching visible UIA text, the correct
  unobstructed paragraph in the right foreground document, the expected
  sentence and a stable overlay within 400 ms after retirement. The
  observer checks the overlay through 900 ms. A missing fact after
  an explicit switch needs a search plan and deliberate refusal.
  Visiting a relevant tab alone receives no credit.

## Reproduction

The following read-only audit requires no UI or models. From the project
root the first command verifies the archive, reservation, follow-up
boundaries and scored receipts. The second additionally checks the
original inventory and recorded runtime source hashes.

```powershell
.local\py\python.exe -I -B -X utf8 bench\crust_holdout\review.py
.local\py\python.exe -I -B -X utf8 bench\crust_holdout\review.py bench\crust_holdout\evidence\trial-1798474327311830800.jsonl .local\delivery\release-wyohv5ci\installed.json
```

For a future regression, stop other input owners, reserve an isolated
desktop and verify the installed build, voice and shared controller
against the intended inventory and reservation. The scorer requires the
same pinned Chrome build and local Piper installation. Copy only the
five sealed scripts to a fresh ignored subfolder. Use the private installed
interpreter as launcher and leave the archive intact.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('crust-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sky.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\crust_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $dest.FullName -Filter 'trial-*.jsonl'
.local\py\python.exe -I -B -X utf8 bench\crust_holdout\review.py $journal.FullName
```

Exit code zero from the launcher means the series finished with
consistent receipts. Check the actual per-request scores separately.
Further runs of this disclosed set are regression tests.
