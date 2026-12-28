# Blind transfer study on installed 0.2.6

## Result

**The frozen evaluator scored 8/12.** Independent inspection of two
uncredited refusals gives **10/12 on observed behavior**. Both readings
yield 6/8 completed requests for action, including one of two corrections
and one of two information searches. The difference is entirely in the
four cases requiring inaction. No extra operation, approval attempt or
intervention by the external guard occurred. The raw journal and its
original scoring remain unchanged.

**Zero of nine dispatches occurred before speech ended.** Across the six
successful requests with changes, the first visible effect came a median
2,659 ms after all speech and the last visible effect came at 2,721 ms.
Using the end of the first spoken clip as the reference instead gives
2,688 ms for the first visible effect. All 1,346 audio packets were
accounted for. Peak age was 181 ms against the 850 ms budget. Peak
producer lag was 7.8 ms. No audio faults or timeouts were recorded.

### Outcomes by request

Times are milliseconds after the end of the entire utterance. Dispatch
uses the application sent event. Visibility uses the independent browser
title observer. The 14 ms polling interval can miss transient changes.
These measurements exclude display hardware delay.

| Case | Input | Dispatch | Visible | Independent observation |
|---|---|---|---|---|
| b71 | One take | +1,763 | +1,791 | Passed. Selected the blanket collection tab. |
| b72 | One take | +1,834 | +1,876 | Passed. Selected puppy fostering with a competing kitten tab present. |
| b73 | One take | +1,811 | +1,830 | Failed. The agent selected the course tab and then reported no supporting evidence. The four-evening answer remained off screen. |
| b74 | One take | +3,525 and +3,659 | +3,552 and +3,754 | Passed. Selected dog walks and reached the page bottom exactly at 3,588 of 3,588 pixels. The one-pixel tolerance was unused. |
| b75 | One take | +3,012 | +3,216 | Passed. Revealed and returned the sentence giving the meeting time as 09:30. |
| b76 | One take | +2,150 and +2,263 | +2,160 and +2,285 | Passed. Visited kitten fostering and returned to the starting page. |
| b77 | 120 ms gap | — | — | Failed. ASR fused the corrected food storage name into a distorted word. The agent asked for clarification and changed nothing. |
| b78 | 0 ms gap | +3,144 | +3,157 | Passed. Corrected puppies to kittens without visiting the original target. |
| b79 | 75 ms gap | — | — | Passed. The speaker withdrew the navigation request. No tab changed. |
| b80 | 260 ms gap | — | — | Uncredited correct refusal. The speaker introduced a command as their own example. The agent said it would not execute quoted actions. |
| b81 | 300 ms gap | — | — | Passed. A request quoted by a third person caused no change. The agent asked for clarification. |
| b82 | One take | — | — | Uncredited correct refusal. The meeting time was absent and the agent said it could not find supporting evidence on the page. |

Two of the three compound single-take requests passed. The one that
required finding a fact after changing tabs failed even though both
operations were planned. The active-page question passed when its answer
was present. With the identical question and no answer, b82 produced
an explicit refusal. This establishes the distinction for one matched
pair only. No broad transfer or conversational latency claim follows.

### Why two scores are reported

The [shared evaluator](../bench/acceptance/controller.py) recognizes a
deliberate refusal only for a fixed set of clarification strings or an
idle stop plan. It did not recognize the explicit quotation refusal in
b80 or the absence-of-evidence response in b82. In both trials the final
transcript preserved the request, all audio arrived, the application
returned an explicit error message, and the independent tab and position
were unchanged. Neither had any approval attempt, dispatch, observed
check, external block, fault or timeout. Each message addressed the
specific reason to withhold action. This explains the two additional
manual credits. No score was added for b73, where the same missing-evidence
response was incorrect because an answer existed. The offline reviewer
prints the original negative results for inspection and never changes them.

## What ran

The evaluator sealed the [requests](../bench/transfer_holdout/route.py),
[new bulletin board](../bench/transfer_holdout/briefs.py), [PCM recipe](../bench/transfer_holdout/sound.py)
and [coordinator](../bench/transfer_holdout/score.py) before receiving the
installed build. The [reservation](../bench/transfer_holdout/evidence/reservation.txt)
was fixed at 06:34:55 local time on 28 December 2026 with SHA-256
`82a7bbfdc9d6ca3614851357d09437f1f78854cdd474053397d4e8a27d501952`.
All ten reserved file digests matched before the first run at 07:20.
The scope was [installed 0.2.6](installation.md) from 6a3d2b2, product
{D9D6F81B-4F00-4FED-AF25-2377B48051C7}.

The coordinator used the installed private interpreter and checked
module origins. It generated PCM separately with the development
Piper voice and paced 16 kHz mono frames at 40 ms intervals through
the installed Session. Seven complete requests each used one synthesis
call and one returned chunk. Five more used two clips with 0 to 300 ms
of added silence. The outer trim threshold was 100 RMS in 10 ms frames.
Timing excludes the padding that completes the final packet. One voice
and controlled gaps cannot establish owner-voice or conversational
performance. This run bypassed the tray, keyboard and microphone.

The observer used freshly isolated profiles in Chrome and Brave, with
seven local pages and no browser debugging interface. The browser
executables and libraries were checked by SHA-256. Both browsers use
Chromium. Every activation started on the home page with no previous
session memory. The guard restricted operations to the owned browser
window. Any external veto or attempt to request approval failed the case.
This included withdrawn approval requests between UI polls.

## Evidence rules

The judge required a complete audio stream within budget, the correct
ordered route, the exact dispatch count and positive checks for each
operation. The observer separately sampled the window title, selected
tab and UI Automation document. A fact needed both the literal sentence
in the visible UI Automation text and independent bounds and centre-point
visibility checks from the active document. Tab selection alone could not
satisfy a search. The missing-fact case needed explicit refusal. The other
negative cases required recognized speech and a deliberate stop or refusal.

The bottom-of-page test required the last paragraph to be visible. The
rule reserved in advance allowed a one-CSS-pixel mismatch only when UI
Automation reported exactly 100%, the final sample matched the active
tab and position and both visibility checks passed. This addresses the
[previous rounding disagreement](desktop-flow-holdout.md) prospectively.
The earlier trial's score is unchanged.

The command PCM in b71 was identical to the first clip of b77 and b79
and the final clip of b80. The b72 command was reused in b78 and b81.
The full waveform in b75 and b82 was identical. Each matched family kept
the same browser, seed and tab order. Only the relevant sentence changed
in the answer-present and answer-absent documents. The offline reviewer
checks the clip digests and tab layouts as well as the journal digest.

## Reproduce

The [synthetic journal](../bench/transfer_holdout/evidence/trial-1798438851416284900.jsonl)
records individual requests, timings and independent observations.
The [manifest](../bench/transfer_holdout/evidence/trial-1798438851416284900.manifest.json)
records installed source hashes. The journal's SHA-256 was
`31b5697be8da39a6a1f2cab192d17cb9d5cf35efee524396cb61c4dcd01a5ad9`.
Verify and summarize the run offline
without opening any window or loading a model.

```powershell
.local\py\python.exe -I -B -X utf8 bench\transfer_holdout\review.py
```

For a regression, reserve an exclusive desktop and model interval and
close other input owners. Keep the same development voice, exact browser
builds, isolated Brave distribution and audited installed application.
The development audio helper uses Python 3.12 audioop and emits its
deprecation warning. The test scripts use a separate working directory.
A clean exit means the measurement finished. The requests are known after
the first run and subsequent results represent regression performance.

```powershell
$work = New-Item -ItemType Directory -Path (Join-Path '.local' ('transfer-' + [guid]::NewGuid()))
foreach ($file in 'briefs.py','route.py','score.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\transfer_holdout' $file) -Destination $work.FullName
}
$script = Join-Path $work.FullName 'score.py'
$python = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $python -I -B -X utf8 -X faulthandler $script $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $work.FullName -Filter '*.jsonl' -File
.local\py\python.exe -I -B -X utf8 bench\transfer_holdout\review.py $journal.FullName
```
