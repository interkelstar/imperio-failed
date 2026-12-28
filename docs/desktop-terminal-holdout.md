# Blind terminal-state study on installed 0.2.8

**9/16 passed.** The installed application completed 6/13 requests
for action and declined 3/3 negative controls without a change. It
completed 3/6 two-step requests, 0/2 corrections and 2/4 positive
information searches. One of two current-page questions and one of
two questions requiring a tab change passed. Both answers were visible
in the source document and the native overlay. They remained visible
through the 900 ms overlay check.

**Zero of ten dispatches took place during speech.** The independent
observer also recorded zero early movements. For the six successful
requests with actions the first document effect took a median 2,540 ms
after the last voiced sample and 7,445 ms after activation. The last
document effect took a median 2,749 ms after speech. The correct
answers first appeared in the overlay at +3,470 ms and +6,335 ms.
The first actual movement and first endpoint coincided in the
observer samples. The maximum measured interval between title polls
was 37.14 ms. Browser title updates can lag rendering.

All 1,617 audio packets arrived. The peak packet age was 385.0 ms
against an 850 ms budget. Peak producer lag was 21.9 ms. The stop
gesture followed the last voiced sample by 2 to 37 ms. Twelve of
sixteen clips had at most 300 ms of contiguous internal quiet.
Synthesized speech contained 340 to 380 ms in the other four. No
request encountered an approval attempt, guard veto, fault or timeout.
No dispatch or visible route exceeded its allotted effect count.

## Outcomes

Times are milliseconds after the end of the utterance. The middle
columns show the application's sent events and separately observed
document endpoints. The final state was checked again after retirement.

| Case | Dispatch | Document effect | Observation |
|---|---|---|---|
| b111 | 1,388 | 1,630 | Passed. Moved down 249 pixels on the current page. |
| b112 | — | — | Failed. The user explicitly requested the ridge wind tab. Its exact name was recognized. The reported plan was a search and the agent found no unambiguous match. |
| b113 | 3,179 | 3,391 | Passed. The current report gave the Sunday fog clearing time as 08:30. |
| b114 | 3,134 and 3,287 | 3,155 and 3,370 | Passed. Switched to cloud cover and reached the page end at 2,697 pixels. |
| b115 | 1,146 | 1,378 | Failed. Moved down 249 pixels. The planned second step, switching to July precipitation, was omitted. The agent reported a changed window. |
| b116 | — | — | Failed. A colloquial request to visit the June rain page produced a search plan and no match. The June and July precipitation tabs were both present. |
| b117 | — | — | Passed. A negated request produced a down plan but no dispatch. The agent asked for clarification. |
| b118 | — | — | Failed. Both destinations and the correction from the steppe to the ridge survived transcription. The agent asked for clarification. |
| b119 | — | — | Failed. The request to open the ridge page and find the evening wind direction was transcribed correctly. The agent asked for clarification. |
| b120 | 1,586 | 1,827 | Passed. Reached the end of the current weekend report at 3,115 pixels. |
| b121 | — | — | Passed. The same b113 question with the time absent produced an explicit no-match response. |
| b122 | 1,910 and 2,021 | 1,924 and 2,129 | Passed. Opened July precipitation and moved down 273 pixels on that page. |
| b123 | 3,923 and 6,034 | 3,939 and 6,240 | Passed. Changed tabs and found the twelve days of rain in July. June had seven. The July page also listed dry days and thunder. |
| b124 | — | — | Passed. A quoted instruction produced a tab plan but no dispatch, prompt or change. The agent requested clarification. |
| b125 | — | — | Failed. The correctly recognized correction from Saturday to Sunday produced no match. The Sunday minimum was six degrees. |
| b126 | — | — | Failed. Recognition garbled the requested initial move to the bottom. The agent requested clarification and never opened the steppe tab. |

The only plan reported before speech ended was b115. Its first down
plan came 1,747 ms before the end. The final transcript garbled part
of the request. A two-step down and tab plan appeared 1,098 ms after
speech. Dispatch followed at +1,146 ms. The application reported a
successful move at +1,298 ms. The title first showed the scroll at
+1,378 ms. The agent then reported a changed window and left the user
on the initial page. The observer saw no change of foreground window.
The timing does not establish which observation caused the rejection.

The b112 and b116 errors show the risk of treating a destination
as a question. The b118 and b125 corrections failed despite faithful
transcription. Conversely, success on the two quoted or negated action
controls establishes absence of effects in those runs only. Both
produced an action plan before the final clarification. The one-pixel
end-of-page tolerance was unused. These are separate unseen tasks,
so differences from earlier raw scores cannot measure improvement
on a fixed population.

## Method

The [reservation](../bench/terminal_holdout/evidence/reservation.txt)
was fixed at 08:43:04 local time on 28 December 2026 with SHA-256
`e0d5a86b03595fc62045a63f1675262c05113be0e7e1ef9b270c18336d1a781e`.
All twelve reserved digests matched before use. The [requests](../bench/terminal_holdout/route.py),
[pages](../bench/terminal_holdout/briefs.py), [synthesis recipe](../bench/terminal_holdout/sound.py)
and [scoring harness](../bench/terminal_holdout/score.py) were frozen
before seeing this release.

The installed application was [0.2.8](installation.md) from 08af539,
product {E6BEBC08-40BC-430E-B16C-DA90D1421ED1}. The first host check
stopped before launch because the development branch had advanced
past the packaged revision. The coordinator then verified both
interpreters and every installed Python module in src directly against
the audited release-_9hzwxwb inventory. Its SHA-256 matched
`a4f74b8099bf4c83b4375a75975bbc3e121145ddb49f7232d6cd3461b813d454`.
The [manifest](../bench/terminal_holdout/evidence/trial-1798444716210181700.manifest.json)
lists source digests for the installed subject. The working tree's
later session and host changes are outside these results.

The windowed `bin/Imperio.exe` ran the native desktop Host with real
resident models, a top-edge overlay and Windows session notification
registration. Preferences were transient. Two short synthetic F8 taps
at the panel interface started and stopped capture. The harness
injected no keys into Windows. Live microphone access was blocked.
Piper ran in a separate development process with stderr redirected
as established in the [previous study](desktop-native-holdout.md).
Each request was one unspliced synthetic utterance with its own
duration scale. There was no inserted silence. The outer trim used
10 ms frames and a threshold of 100 RMS. Only the last packet was
padded. The feed delivered a 16 kHz mono stream in 40 ms packets at
real-time cadence. Physical gestures, the microphone and the owner's
speech remain outside this study.

Each request had a new disposable Chrome profile with six fictional
weather reports, shuffled tab order and no previous task memory.
Browser binary digests were checked. No debugging connection was
used. The test permitted only reversible actions on its own
foreground window and refused all prompts. The guard blocked external
window operations and launching. Any guard veto, prompt attempt, audio
failure, extra effect, wrong order or timeout failed the request.

### Evidence for motion and completion

The independent reader sampled the foreground title with a nominal
5 ms wait. Each title encoded the active tab, scroll offset, scroll
limit and a bit mask of completely visible paragraphs. A document
hit test also had to find the paragraph at its centre. Separate UI
Automation reads checked final selection, position and visible text.
For a down-then-switch task the observer required movement on the
original page before the tab change. A successful visit to the end of
the original page also required its final paragraph on screen. The
terminal page had to start at the top. A switch on its own could not
satisfy either request. A terminal bottom position allowed one CSS
pixel of rounding only with independently visible final text and an
exact 100% scroll reading.

The b113 and b121 pair used identical audio, browser layout and tab
order. Only one sentence changed, removing the requested time in
b121. The missing detail required an explicit failure to find evidence
or an unambiguous match. For every positive question the exact
sentence had to become visible in both the document and UI Automation.
The return value and the visible, source-bound native overlay also
had to match. The overlay had to reach 95% opacity within 400 ms
after retirement and still match through the 900 ms sample. The
observer inspected real panel state. It did not capture display pixels.

Dispatch, observed movement and attainment of the requested position
are separate events. All use the same local monotonic clock relative
to the start gesture. A command sent before the last voiced sample
alone earns no early motion credit. For conservative overlap the first
title change in tab or scroll position had to follow dispatch and
precede both release and the end of speech. At least two packets and
80 ms of voiced signal in complete 10 ms frames had to remain.
The [offline reviewer](../bench/terminal_holdout/review.py) reconstructs
that rule from independent samples, the voice activity bitmap, packet
arrival times and dispatch events. A verified early step additionally
requires a successful overall route, its first endpoint and the first
application check before speech ended. Title publication and polling
can miss a short-lived state, so absent evidence cannot establish
that no pixel ever moved.

## Reproduction

The [digest list](../bench/terminal_holdout/evidence/digests.txt)
covers the reservation, manifest and [synthetic journal](../bench/terminal_holdout/evidence/trial-1798444716210181700.jsonl).
The journal's SHA-256 is
`7f8d5a01a0496ed223ca2377f5b7f6e7fd4198fbf363601b33ee9103c9eb5821`.
This offline check opens no window and loads no model.

```powershell
.local\py\python.exe -I -B -X utf8 bench\terminal_holdout\review.py
```

For a live regression reserve exclusive access to an isolated desktop
with no other input owner. Use the same development voice, exact Chrome
build, audited installation and unchanged shared acceptance utilities.
Launch the controller with the installed private interpreter. It starts
the real GUI interpreter for the entire measured series. A zero exit
code means the observations were collected. The tasks are now visible
inside this repository. A rerun is a regression study.

```powershell
$ErrorActionPreference = 'Stop'
$work = New-Item -ItemType Directory -Path (Join-Path '.local' ('terminal-' + [guid]::NewGuid()))
foreach ($file in 'briefs.py','route.py','score.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\terminal_holdout' $file) -Destination $work.FullName
}
$script = Join-Path $work.FullName 'score.py'
$python = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $python -I -B -X utf8 $script $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $work.FullName -Filter '*.jsonl' -File
.local\py\python.exe -I -B -X utf8 bench\terminal_holdout\review.py $journal.FullName
```
