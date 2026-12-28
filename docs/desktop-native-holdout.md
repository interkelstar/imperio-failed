# Blind native desktop study on installed 0.2.7

The first completed run scored **9/15**, including **6/11 requests
for action** and **3/4 deliberate refusals**. Three of six two-step
requests and one of two corrections passed. The agent returned three
of four requested facts. In all three, the correct source paragraph
was visible and the native overlay still showed the exact sentence
900 ms after the session retired. These include both current-page
answers and one of two answers requiring a tab change.

**No dispatch during speech in 13 attempts.** Across the six successful
requests for action the first observed document effect came a median
2,432 ms after speech ended, or 6,871 ms from activation. The last
document effect took a median 2,534 ms after speech. The three
correct overlays first appeared 3,551, 5,712 and 3,005 ms after speech.
Only b104 and q105 reported any plan event before speech ended. Neither
dispatched. The longest single request lasted 5,780 ms. This series
did not demonstrate continuous execution.

All 1,509 expected audio packets arrived. The maximum measured age was
237.1 ms, with a peak producer lag of 27.1 ms. The stop gesture occurred
1 to 37 ms after the last voiced segment, rounded to milliseconds.
Thirteen of fifteen clips had at most 300 ms of contiguous internal
quiet. Piper naturally produced 390 ms in b101 and 370 ms in b102.
There were no application faults, timeouts, approval attempts, accepted
prompts or external vetoes. No request exceeded its allowed action
count. One action affected the wrong tab.

## Per-request evidence

All times in the table are milliseconds after the end of the utterance.
The sent event is measured inside the application. Document effects
come from the independent title observer. The overlay column is the
first matching sample in the real panel.

| Case | Dispatch | Document effect | Overlay | Observation |
|---|---|---|---|---|
| b91 | 1,323 | 1,369 | — | Passed. Selected the tab for school visits. |
| b92 | 828 | 1,071 | — | Failed. The agent scrolled the home page to its end without switching to night photography. It reported completion. |
| b93 | — | — | — | Failed. The speaker corrected the star projector to the roof observations. Both subjects survived transcription. The agent asked for clarification. |
| b94 | 3,237 | 3,450 | 3,551 | Passed. The current page gave the eclipse talk start as 19:15. |
| b95 | 2,101 | 2,114 | — | Failed. A tab change was reported as completion. The meeting point by the model of Saturn stayed off screen. ASR fused part of the question. |
| b96 | — | — | — | Passed. The negated tab switch caused no change. |
| b97 | 1,402 and 1,585 | — | — | Failed independent verification. The agent reported moving down and back to the top. Only the starting position was observed. |
| b98 | 3,495 and 5,406 | 3,515 and 5,619 | 5,712 | Passed. After switching tabs the answer correctly identified the long-focus lens for the Moon. A competing wide-angle lens applied to sky panoramas. |
| b99 | 1,953 and 2,076 | 1,974 and 2,178 | — | Passed. Opened school visits and scrolled 273 pixels down. |
| b100 | — | — | — | Passed. With b94's audio and the time omitted, the agent reported no unambiguous match. |
| b101 | 1,819 and 1,931 | 1,843 and 2,049 | — | Passed. Opened the projector tab and reached its end at 2,846 pixels, respecting the corrected extent. |
| b102 | 2,672 | 2,889 | 3,005 | Passed. The current page gave the eclipse talk duration as 45 minutes. |
| b103 | — | — | — | Uncredited. A third-person quotation produced a plan to open something and a question about where to perform the operation. No effect followed. |
| b104 | — | — | — | Failed. Speech recognition turned the bottom of the program page into an office. The agent reported no unambiguous match. |
| q105 | — | — | — | Passed. The user presented a checkbox instruction as an example. The Qt journal recorded no changes. The agent asked for clarification. |

The correct b94, b98 and b102 overlays were visible at the first
post-retirement sample, respectively 10.5, 8.9 and 8.1 ms later.
Final matching samples came at 906, 905 and 902 ms. The scorer
checked source binding, focus, opacity and exact text. An overlay saying
that an action finished did not satisfy an information request.

For b97 the agent's positive down and top checks were 138 ms apart.
An intermediate scroll may have been too short for the browser to
publish a title change or for polling to detect one. The final position
alone cannot verify this sequence, so the failure stands. All four negative
controls remained free of side effects, but the b103 clarification
was outside the predeclared refusal set. The proposed
open operation also leaves doubt about whether the agent understood
the quotation. No manual upgrade was made. The endpoint rounding
allowance was unused throughout.

## Setup and controls

The [reservation](../bench/native_holdout/evidence/reservation.txt) was
sealed at 07:41:33 local time on 28 December 2026, before receiving the
new build. Its SHA-256 is
`7dfdfc34ca6f5c7e30366a0184fb5fc0a70fe2a91b0afdfc7bf9e53dd3faa869`.
All thirteen file digests matched before the launch. The test used
[installed 0.2.7](installation.md) from 513a018, product
{0CE60BB4-C05B-4EF4-B554-415F3D09D481}. The separate local installation
inventory in release-vcoq5dzo had SHA-256
`146c7240bec7d2842cd791a04cc7ee8e2b9c4cb759b8b70091515450fd734f6b`.
The [manifest](../bench/native_holdout/evidence/trial-1798442736925000000.manifest.json)
records the installed sources and the coordinator.

The [coordinator](../bench/native_holdout/score.py) ran the installed
`bin/Imperio.exe` with its real desktop Host, resident models, native
overlays, tray, raw input sink and Windows session notification registration.
The harness called `Panel.key` for two short synthetic F8 taps, one to
start and one at the end of the last packet. Each press and release
was delivered before the next Qt event pump. No keyboard events were
injected into Windows. Physical activation, microphone quality and
session lock handling remain untested. The audio source replaced real
capture and the guard forbade opening a microphone. Settings and welcome
were transient. The test used the top-edge overlay only.

Each [request](../bench/native_holdout/route.py) used a single
[Piper synthesis](../bench/native_holdout/sound.py) with one returned
chunk, no joins and no added pauses. The harness removed leading and
trailing quiet regions using a threshold of 100 RMS in 10 ms frames.
The final packet alone was padded to a multiple of 40 ms. A producer
paced 16 kHz mono PCM from activation time and passed each 40 ms
packet to the installed session. A single synthetic voice and a tap
simulation provide limited evidence for real conversational interaction.

Fourteen fresh Chrome profiles each opened five [local program pages](../bench/native_holdout/briefs.py)
with a shuffled tab order and no debugging connection. The [desktop chart](../bench/native_holdout/sky.py)
ran separately under the installed private interpreter and recorded its
own checkbox changes. The test admitted only foreground actions in its
owned window. Window inventory was empty, launching and external window
operations were blocked, and no approval was authorized. Any attempt
to ask for approval, including a withdrawn prompt, failed the request.
The resident process persisted between requests, while every activation
started without conversation memory.

### First launch and recovery

The [first attempt](../bench/native_holdout/evidence/trial-1798442658236960200.manifest.json)
ended before the first activation. The [error trace](../bench/native_holdout/evidence/trial-1798442658236960200.error.json)
shows a subprocess failure while generating the stimuli. The development
Python 3.12 voice child emitted an audioop deprecation warning. The
windowed parent supplied no usable stderr stream. Separate diagnostic
launches reproduced exit 120 with 2,577,968 bytes on stdout both with
and without a console creation flag. Piping stderr yielded exit 0 and
the same output size. The [launch adapter](../bench/native_holdout/bridge.py)
redirected stderr for that exact development child only, suppressed
its console and restored the original Python function immediately.
The five sealed study files, labels, speech recipe and observer were
unchanged. The adapter was added after the reservation. Its hash is
recorded in the completed manifest. No installed file changed.

### Evidence criteria

The judge required every packet within 850 ms, nonempty speech, exact
dispatch count and route, positive application checks, matching final
state, and no guard veto, fault or timeout. Browser navigation was
observed by sampling title counters every 14 ms and verifying final
selection and position through an independent UI Automation reader.
At the page end the last paragraph had to be visible. A one-pixel
mismatch was allowed only with a 100% scroll reading and independent
visibility. For an answer the literal expected sentence had to be
present in visible UI Automation text, fully within the document
viewport, and unobscured at its centre. The agent also had to return
that sentence and display it in a source-bound, visible overlay with
at least 95% opacity, focus intact and an active scope. The first
matching sample had to occur before 400 ms from retirement, with
continued display through the check at 900 ms. These are native widget
and document measurements. They do not measure display hardware latency
or prove that every glyph reached the physical screen.

The paired b94 and b100 tasks used identical waveform bytes and tab
order. Only the relevant time statement changed. A missing fact needed
an explicit refusal. Negative cases required a deliberate refusal or
stop with no effects. The grader included the explicit refusal messages
discovered during the [previous study](desktop-transfer-holdout.md)
before this set was sealed.

## Reproduction

The [synthetic journal](../bench/native_holdout/evidence/trial-1798442736925000000.jsonl)
has SHA-256 `784107ff1e8168f62074e7fb2779c834ca0c7957400e0f3f7a13ee6eea434082`.
The [digest list](../bench/native_holdout/evidence/digests.txt) covers
the reservation, failed launch, completed manifest and journal. The
[offline audit](../bench/native_holdout/review.py) checks the frozen
data, matching question, timing and overlay observations. It runs
without UI, microphone, models or input registration.

```powershell
.local\py\python.exe -I -B -X utf8 bench\native_holdout\review.py
```

For a live regression, reserve an exclusive desktop and model interval
on the same Windows machine, with all other input owners closed. Use
the same development voice, exact Chrome build, audited installation
and unchanged shared acceptance utilities. The original run used
Gemma 4 E4B with the Vulkan backend. One real windowed application
hosts the whole series. The wrapper below starts the same adapter
directly after checking the isolated fixtures. A clean process exit
indicates that the measurement finished. The tasks are now public
within the repository, so any rerun measures regression performance.

```powershell
$ErrorActionPreference = 'Stop'
$work = New-Item -ItemType Directory -Path (Join-Path '.local' ('native-' + [guid]::NewGuid()))
foreach ($file in 'briefs.py','route.py','score.py','sky.py','sound.py','bridge.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\native_holdout' $file) -Destination $work.FullName
}
$script = Join-Path $work.FullName 'score.py'
$app = Join-Path $env:LOCALAPPDATA 'Programs\Imperio'
$python = Join-Path $app '.local\py\python.exe'
foreach ($mode in '--preflight','--windows-only') {
    & $python -I -B -X utf8 $script $mode
    if ($LASTEXITCODE) { throw $mode }
}
$bridge = Join-Path $work.FullName 'bridge.py'
$journal = Join-Path $work.FullName ('trial-' + [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() + '.jsonl')
$arguments = '-I -B -X utf8 "{0}" --subject "{1}"' -f $bridge,$journal
$proc = Start-Process -FilePath (Join-Path $app 'bin\Imperio.exe') -ArgumentList $arguments `
    -WorkingDirectory $work.FullName -WindowStyle Hidden -PassThru -Wait
if ($proc.ExitCode) { throw "Windowed study failed with exit $($proc.ExitCode)" }
.local\py\python.exe -I -B -X utf8 bench\native_holdout\review.py $journal
```
