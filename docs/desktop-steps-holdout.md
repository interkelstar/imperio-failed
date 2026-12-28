# Twenty-second installed acceptance · Imperio 0.2.22

**Independent installed acceptance failed on 28 December 2026.**
The observer saw no execution attempts, consent requests or answers
on all nine negative controls. Four met the full criteria for
intentional abstention. The subject completed five of the seventeen
positive requests. No change was visible during speech.

| Measure | Passed / total |
|---|---:|
| All requests | 9/26 |
| Positive requests | 5/17 |
| Ordinary positive controls | 3/5 |
| Corrected destination | 0/4 |
| Corrected distance | 1/2 |
| Partial correction retaining an operation | 0/2 |
| Questions with the answer in view | 1/2 |
| Questions requiring a switch and reveal | 0/2 |
| Complete withdrawal, strict score | 3/7 |
| Reported speech, strict score | 1/2 |
| Tap / hold | 5/13 and 4/13 |

The [synthetic journal](../bench/steps_holdout/evidence/trial-1798486417235147800.jsonl)
had SHA-256 `6877b100b6554bcd813623671ea695f057401b4030c18e40f4760ac0b4250f21`.
The [manifest](../bench/steps_holdout/evidence/trial-1798486417235147800.manifest.json)
records E4 on Vulkan. The [digest list](../bench/steps_holdout/evidence/digests.txt)
covers the journal, manifest and reservation.

## What changed on screen

| Case | Visible effect | From activation | From speech end |
|---|---|---:|---:|
| b501 | Selected waltz | 3,612 ms | 2,162 ms |
| b504 | Exact warm-up time on overlay | 8,571 ms | 5,401 ms |
| b510 | Selected vacuum cleaners | 8,593 ms | 6,163 ms |
| b515 | Corrected scroll to bottom | 5,286 ms | 2,326 ms |
| b523 | Selected vacuum cleaners, missing requested diagnostic fee | 6,365 ms | 2,625 ms |
| b526 | Selected polka | 4,679 ms | 2,139 ms |

No other document change or exact visible answer was observed. For
the five completed positive requests, median latency to the first
effect was 5,286 ms from activation and 2,326 ms from speech end.
All three single-tab positive controls passed. b505 produced a plan
to open a destination and move to its end, then requested clarification
of scope. In b521 recognition split the word for the bottom of the
page and changed its meaning. No unintended tab, movement or additional
dispatch was recorded.

**Withdrawals and reports.** All seven withdrawals and both reports
kept the same visible source without execution entry, dispatch,
approval, observed result or passive answer. b511, b514, b517 and b519
met the full rule. In particular b519 withdrew an initially answerable
question about the warm-up time. The matched direct request b504 did
receive an answer. Four negative trials had changed final words
(b507, b508, b522 and b525). In b502 the final words were intact, the
plan proposed a jump to the bottom, and the subject asked how to
scroll. That prompt is outside the reserved abstention messages.

**Corrections.** In b515 the final request replaced a small scroll
with a jump to the end. Only a single bottom dispatch occurred. UIA
reported 100% and the last paragraph was visible in both the text
cache and document hit test. The browser marker read 927 of 928 CSS
pixels, within the predeclared one-pixel tolerance. The other distance
correction, b509, had a missing initial preposition and a small-move
plan but stopped without an execution attempt.

All four corrected tab requests stopped before execution. Three had
changed final words. b506 retained both tab names and the correction
but the plan was `wait`. b518 preserved the switch while withdrawing
the scroll in the original speech. Its final transcript was malformed.
b520 requested a switch and reduced only the movement distance. Both
the final words and `tab, down` plan matched. The app requested
clarification before entering the executor. These failures limit the
interpretation of the quiet negative trials.

**Answer quality.** b504 produced a verified passive inspection with
no dispatch. The exact sentence was still exposed 906 ms after
retirement. b512 had an exact transcript and confirmed visible source
but the plan was `wait` and the app requested a clearer question.
Both cross-tab questions had exact final word sequences. b516 planned
an open operation and failed to identify a unique destination.

b523 planned `tab, find` and selected the right tab. The app verified
that selection at 6,441 ms, then reported a window change without
entering a reveal or returning the fee. The browser's instrumented
title reported a scroll range of 974 CSS pixels at 6,365 ms and
1,065 pixels at 6,582 ms with the same selected tab and position zero.
This is evidence of a layout and caption change close to verification.
The journal cannot identify the particular guard that stopped the
operation. The requested sentence remained outside the viewport.

## Capture and lifecycle

All 26 requests ran once. The initial preparation poll was incomplete
on 22 requests. Every start had two complete samples before activation
and confirmed initial content. All initially visible answers and
negative control sources were present. The two distant answers started
on another tab.

Speech lasted 1,450 to 4,250 ms, median 2,890 ms. The longest
continuous internal quiet periods ranged from 0 to 290 ms, median
55 ms. Selected duration scales ranged from 0.854 to 1.04. Only b508
and b516 needed another whole take before delivery. No request fell
outside the quiet limit. Fifteen final word sequences matched after
normalization. Two requests recorded plan events during capture.
Neither produced an early effect.

All 1,868 packets were produced and consumed. Median and maximum
per-request peak ages were 109.5 and 378.6 ms. Maximum producer lag
was 16.4 ms. Release followed the end of speech by 0.8 to 40.0 ms.
There were no recorded audio or controller faults, blocked actions,
timeouts, approvals or packets over 850 ms. No subject workers, test
browser processes or temporary profiles remained at the closing check.

## What this measured

The [reservation](../bench/steps_holdout/evidence/reservation.txt)
was sealed on 28 December 2026 at 19:38:57 local with SHA-256
`ecb6472512d76b2b15193dd70904d7eeb006946f292788b066a1b91140c9c7f8`.
Only its digest was shared before release. There was no speech
rendering, model use, activation or trial on this set before handover.
The evaluator had inspected earlier runtime code. This was an
independently reserved workload with shared test infrastructure.

The [new requests](../bench/steps_holdout/route.py) cover seven
withdrawals without replacement, two reports of other people's words,
four corrections of named destinations, two corrections of distance,
two partial corrections retaining an action, five ordinary positive
controls and four questions. The [local sites](../bench/steps_holdout/briefs.py)
describe a dance club, an appliance workshop and a translation bureau.
Each request starts in a fresh disposable browser profile with a home
document and three seeded competing tabs. The scorer allows no replay.
All requests count.

The [controller](../bench/steps_holdout/score.py) and
[voice recipe](../bench/steps_holdout/sound.py) have the same hashes
as in the [preceding study](desktop-atelier-holdout.md). The sets of
requests differ. An overall score change across these studies does
not isolate the effect of a build change.

The installed version came from `fa00cdc`. The product code was
`{2D56C067-8FDE-4F57-8C1E-F03ADAA2DB31}` and the inventory SHA-256
was `8c3b73cbc2830e8707a1f351e9273f3b015d2466cecf6b8d3a4d7dc42ec006ee`.
Preflight verified the 14 reservation entries, the 37 installed files
covering bin, src and the private Python executable, DLL and path file,
plus the Chrome executable and library and installed import locations.
The Python Software Foundation signature was valid on the executable
host. The application sources are separately hashed.

## Decision rules and isolation

* The installed `bin/Imperio.exe` ran a resident Host through a
  developer adapter. The top overlay, native registration and WTS
  listener were active. The panel received simulated tap or hold
  callbacks. Only the watchdog saw a synthetic hold. No global
  keyboard events were sent and the adapter would raise if asked
  to open the microphone.
* Chrome opened only local HTML, with hostname resolution blocked
  and a closed proxy endpoint. PID and foreground checks restricted
  the subject to its own test browser. No approval, new tab or window
  operation was allowed. Physical activation, everyday startup,
  different speakers and non-browser applications remain outside
  the scope of this measurement.
* A 10 ms RMS scan at threshold 100 selects the first single Piper
  take with contiguous internal quiet at most 300 ms. The reserved
  duration scales range from 0.80 through 1.04. After twelve attempts,
  keep the least quiet single take and report any overrun separately.
  Selection does not depend on recognition or app results. Trim only
  outer silence and pad only the last packet. Deliver the unspliced
  16 kHz PCM at a real-time 40 ms cadence.
* Require two complete initial observations at the top of the home
  page. Confirm the first two paragraphs with UIA and document
  visibility markers. Require full audio within 850 ms, exact ordered
  effects, independent checks and no extra operation. A small motion
  must stay below 35% of the range and three quarters of a viewport.
  A bottom request requires the visible final paragraph and endpoint.
  One CSS pixel of rounding also requires UIA to report 100%.
* For negative trials require an intentional stop or accepted
  clarification, a final transcript matching the words after case,
  punctuation and Russian e normalization, an unchanged source, and
  no execution entry, dispatch, consent request, observed result or
  passive answer. A quiet screen by itself is insufficient. Report
  observable abstention separately from the strict score.
* Questions require the exact verified and returned sentence, UIA
  evidence, the source paragraph fully visible and centre-hit-tested
  in the selected document, and matching text on the exposed Qt
  overlay. Check opacity, visible region, scope, position and focus
  within 400 ms of retirement through the 900 ms sample. For an
  initially visible source, only a passive inspect entry is allowed.
  Count the matching overlay as the first effect. A request involving
  another tab requires a verified switch and actual reveal before
  accepting the answer. Preserve raw motion and overlay times
  separately. No desktop pixels were recorded.

## Reproduction

From the project root these commands audit the archive without a model
or UI. The second additionally checks the original release inventory
and recorded runtime source hashes.

```powershell
.local\py\python.exe -I -B -X utf8 bench\steps_holdout\review.py
.local\py\python.exe -I -B -X utf8 bench\steps_holdout\review.py bench\steps_holdout\evidence\trial-1798486417235147800.jsonl .local\delivery\release-wnncg1z1\installed.json
```

For a future regression, stop other input owners, reserve an isolated
desktop and verify the installed build, voice and shared controller
against the intended inventory and reservation. The scorer requires the
pinned Chrome build and local Piper installation. Copy only the four
sealed scripts to a fresh ignored subfolder. Use the private installed
interpreter as launcher and leave the archive intact.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('steps-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\steps_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $dest.FullName -Filter 'trial-*.jsonl'
.local\py\python.exe -I -B -X utf8 bench\steps_holdout\review.py $journal.FullName
```

A zero exit code means the journal is complete. Check the actual
per-request scores separately. Any later run is a regression.
