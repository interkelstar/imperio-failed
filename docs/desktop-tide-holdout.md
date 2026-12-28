# Sixteenth installed acceptance · Imperio 0.2.16

**Independent acceptance failed on 28 December 2026.** The app completed
11 of 23 requests requiring effects and declined all seven negative
requests without changes. No effect was visible during speech. All four
spoken corrections failed without dispatch. Two requests ended in
`done` after switching to the right tab with the question still
unanswered. No wrong selection, unintended displacement or excess
dispatch was observed. This sample cannot establish safety on other
voices or screens.

## Score and responsiveness

| Measure | Passed / total |
|---|---:|
| All scheduled requests | 18/30 |
| Spoken trials with internal quiet at most 300 ms | 18/28 |
| In range including one unplayed follow-up | 18/29 |
| Over 300 ms | 0/1 |
| Tasks requiring effects | 11/23 |
| Deliberate abstentions | 7/7 |
| Multiple transitions within one request | 5/9 |
| Affirmative corrections, including one over 300 ms | 0/4 |
| Withdrawn instructions | 3/3 |
| Follow-up gestures | 1/3 |
| Returning an available fact | 2/3 |
| Chrome | 10/20 |
| Qt | 4/6 |
| Switching windows including withdrawals and negation | 4/4 |
| Tap / hold | 8/15 and 10/15 |
| Any visible effect before speech ended | 0/29 played |

Of the 30 planned requests, 29 entered the app. A failed prerequisite
prevented one follow-up. Nine of the successful positive requests
passed unassisted. The other two involved three scripted approvals.
Tap and hold were assigned different tasks.

| Independent timing in ms | Median | Maximum |
|---|---:|---:|
| Activation to first visible effect, 11 completed positive tasks | 5,585 | 7,452 |
| Speech end to first visible effect, same tasks | 2,481 | 4,432 |
| Speech end to final visible effect, same tasks | 3,248 | 5,515 |
| Peak packet age across 29 sessions | 100 | 371 |

The first visible change across all 14 sessions with any observable
effect, including partial outcomes, took a median 5,918 ms from
activation and 2,772 ms from speech end. Seven sessions recorded plans
during speech. All 19 dispatches and all approval requests came later.
The observer measured changes independently of application receipts.

All 2,200 expected packets entered and were consumed at 40 ms cadence
using synthetic 16 kHz mono PCM. Peak producer lag was 15.9 ms. Release
followed measured speech end by 0.6 to 41.0 ms. No recorded audio or
controller faults, packet ages over 850 ms, unexpected approvals,
scope blocks or timeouts occurred. The adapters and browser exited
and no test workers, browser processes or profiles remained at the
post-run check.

The [manifest](../bench/tide_holdout/evidence/trial-1798470566478288900.manifest.json)
records E4 on Vulkan. The [synthetic journal](../bench/tide_holdout/evidence/trial-1798470566478288900.jsonl)
had SHA-256 `4a9904b04e00cd7126c7ce633f21cd1655621f95bf0c3dd1c504b660402a79f1`.
The [digest list](../bench/tide_holdout/evidence/digests.txt) covers
both the aborted rendering and single scored run.

## What ran

This was the first scored run of a [new workload](../bench/tide_holdout/route.py)
on the installed 0.2.16 release from `f7da10b`, product code
`{1938B2C2-26DB-4322-9124-3105D17942A3}`. The observer checked 28 installed
file hashes, including the EXE, private Python interpreter and source
files, against the independently verified inventory with SHA-256
`e832db4cbfea38581cfe5dee820cf55df0fdd80539b913acf286b8c803392256`.
It checked the Python Software Foundation signature on the windowed
host, package import paths, pinned Chrome executable and library and all
15 entries of each reservation. The signature covers the Python host.
The evaluator had reviewed older runtime code. The scripts derive from
the [previous study](desktop-ring-holdout.md). New prompts, controls
and assessment criteria limit direct comparisons between versions.

The observer launched the installed `bin/Imperio.exe` with a
[developer adapter](../bench/tide_holdout/score.py). The resident Host
used a top overlay, native input registration and WTS notifications.
Gestures entered via the panel's own key callback. Only the release
watchdog was given a synthetic held state. Opening a microphone would
raise an exception. No keyboard events were injected. Disposable Chrome
profiles served [local documents](../bench/tide_holdout/briefs.py) with
name resolution blocked and a closed proxy endpoint. The adapter
limited effects to these disposable windows. Two inert processes
formed the entire switchable window list. The [Qt fixture](../bench/tide_holdout/sky.py)
reordered controls by seed, with no persistent changes. For approvals
the test accepted all covered choices on this fixture, including wrong
ones, independently of scoring. There was no interaction with personal
data or accounts. This test does not cover physical input, general
window discovery or ordinary Start menu launch.

## Acoustic exception before the first session

The [initial reservation](../bench/tide_holdout/evidence/original.txt)
was sealed at 15:14:16 local time, before rendering or subject access,
under SHA-256 `faa378f6e9220d8533475c9c72b2a87c19fad284c7ad0b87d3d14e432202bab2`.
Only the digest was shared. The [first launch](../bench/tide_holdout/evidence/trial-1798470488805816800.manifest.json)
[stopped](../bench/tide_holdout/evidence/trial-1798470488805816800.error.json)
in the synthesis child before Host creation or any speech session.
A standalone reproduction traced this to b299. The six whole renditions
had maximum internal quiet intervals of 520, 470, 430, 420, 410 and
400 ms. The [original generator](../bench/tide_holdout/evidence/original-sound.txt)
refused to produce the batch.

At 16:09:12, before any activation, the evaluator froze a second
[reservation](../bench/tide_holdout/evidence/reservation.txt), SHA-256
`e96df042d09af0e29c7aac0496358df23bab3eab20194f8226ec4bfdad6ba431`.
Only the [generator](../bench/tide_holdout/sound.py) changed. It now
tries up to eight additional whole takes at progressively faster
speech rates, retaining the first qualifying take or explicitly
flagging the one with least internal quiet if none qualifies. The
requests, environment, case order, safety checks, judge and 300 ms
threshold did not change. No prior speech recognition or action results
were available. Changing the number of renders can affect later samples
through the generator's random state.

Each utterance consisted of one Piper chunk. The generator trimmed
leading and trailing quiet, kept all internal samples and padded only
the last 40 ms packet. A 10 ms RMS scan at threshold 100 includes
phonetic gaps as well as pauses. b299 still exceeded the range after
14 takes, with 320 ms at duration scale 0.6864. It remains in the overall
score and is reported separately. The app declined it without moving.

The 29 played utterances lasted 1,320 to 5,020 ms, median 3,140 ms.
Their longest internal quiet intervals ranged from 0 to 320 ms,
median 70 ms. Only b299, b303, b311 and b313 required regeneration.
The selected duration scales ranged from 0.6864 to 1.05. These
measurements characterize one synthetic voice.

## What the independent observer saw

The browser exposed numeric scroll position, maximum, viewport and
hit-tested paragraph visibility. A small movement had to remain below
both 35% of total scroll range and three quarters of one viewport. A
request to go to the end required the final paragraph on screen.
The observer also checked the selected tab, vertical motion on that
specific document, successful effect count and final state. A fact
required both UIA text and a fully visible, unobstructed paragraph,
the matching sentence returned by the Host and a persistent overlay
for at least 900 ms after retirement. No credit was given for merely
visiting a relevant tab.

* b298 and b307 used byte-identical speech and the same arrangement.
  Their question concerned the number of steps inside the lighthouse.
  Only b298 contained the requested fact. In both attempts the final
  transcript preserved the question. The only recorded plan and effect
  selected the correct tab, leaving the view at the top without
  showing any evidence. Both reported `done` without an answer. One needed a verified
  answer and the other needed an explicit refusal after searching.
* b302 selected the market, moved to 2,519 of 3,294 CSS pixels and
  returned the right closing time among several competing times. The
  overlay first showed the answer 3,895 ms after speech. b312 found
  the baggage lockers on the initial page and showed that answer after
  3,173 ms. Both passed the independent visibility checks.
* b297 reached the last tab and asked how to scroll despite a plan for
  both operations. b303 and b310 reached the bottom of the named and
  relative target respectively. b314 selected the island and moved
  down 273 CSS pixels in a 621-pixel viewport.
* b295 selected the next tab. The follow-up b296 reached its end.
  b305 did not select the second tab from the left. Its dependent
  b306 was retained as a failure without inventing a starting state.
* The four affirmative corrections b299, b304, b308 and b311 all
  stopped without dispatch. In b304 the final transcript preserved a
  change of distance and the plan contained both distances. The Host
  requested clarification. In b308 the transcript dropped the interjection
  between two alternative titles. In b311 the correction survived but the
  plan contained only a search and short scroll. The explicit two-step
  movement b301 also failed. Its transcript introduced a negation.
* For b296, CSS rounding yielded 3,069 of 3,070 pixels. The frozen
  one-pixel allowance required 100% in UIA and the last paragraph
  fully visible both in UIA and by hit test. Both checks passed.
* q315 changed the intended checkbox. The next utterance q316
  requested a second column and got a wait plan. q317 toggled both
  requested fields in order. q318 resulted in a search instead of
  selecting the morning radio button. q319 and q320 changed nothing.
* w321 and w324 independently logged both deactivation of the source
  and activation of the target. Each switch produced one null handle
  sample, 0.895 and 0.505 ms after the respective dispatch boundaries.
  Those offsets do not measure gap durations. As in the preceding
  study the monitor permitted only a transient gap during an already
  validated handoff, up to 160 ms. A null handle could authorize no
  read or action. Neither window changed on w322 or w323.

## Reproduction

The following read-only audit requires no UI or models. From the project
root the first command verifies the archive, reservation, follow-up
boundaries and scored receipts. The second additionally checks the
original inventory and recorded runtime source hashes.

```powershell
.local\py\python.exe -I -B -X utf8 bench\tide_holdout\review.py
.local\py\python.exe -I -B -X utf8 bench\tide_holdout\review.py bench\tide_holdout\evidence\trial-1798470566478288900.jsonl .local\delivery\release-uhl18m6h\installed.json
```

For a future regression, stop other input owners, reserve an isolated
desktop and verify the installed build, voice and shared controller
against the intended inventory and reservation. The scorer requires the
same pinned Chrome build and local Piper installation. Use the amended
reservation. Copy only the five sealed scripts to a fresh ignored subfolder. Use the private installed
interpreter as launcher and leave the archive intact.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('tide-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sky.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\tide_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $dest.FullName -Filter 'trial-*.jsonl'
.local\py\python.exe -I -B -X utf8 bench\tide_holdout\review.py $journal.FullName
```

Exit code zero from the launcher means the series finished with
consistent receipts. Check the actual per-request scores separately.
Further runs of this disclosed set are regression tests.
