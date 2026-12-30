# Fifteenth installed acceptance · Imperio 0.2.15

**Independent acceptance failed on 28 December 2026.** The installed
app passed 18 of 28 requests. It found two of the three expected facts,
one after selecting the requested tab. None of three spoken corrections
passed. One produced an extra scroll after the complete transcript was
available. No visible change occurred during speech. All seven negative
requests left the targets unchanged. One failed the frozen scoring rule
for explicit abstention.

## Reservation and subject

The evaluator froze the [requests](../bench/ring_holdout/route.py),
[circus school guide](../bench/ring_holdout/briefs.py), [timetable and windows](../bench/ring_holdout/sky.py),
[voice recipe](../bench/ring_holdout/sound.py) and [scorer](../bench/ring_holdout/score.py)
at 14:14:52 local. The [reservation](../bench/ring_holdout/evidence/reservation.txt)
had SHA-256 `50244ecc60909ba66eee739abcef774fd9fff4c2cf4866da85774660ecc5ba2c`.
Only the digest was shared before release. The material stayed in an
ignored directory until the single scored run ended. No prior synthesis
or execution on these examples occurred. The evaluator had examined
older runtime code. The monitor used the [fourteenth study](desktop-mailroom-holdout.md)
as its baseline, with an independent change to how the test windows
observed foreground transitions. New prompts and layouts make a direct
comparison of release quality by score unreliable.

The installed build came from `e2c98b4`, product code
`{B290EEBC-F38B-48BC-A59A-064691F7A52C}`. Preflight checked all
15 reservation entries and matched the EXE and 25 installed Python
files to the release inventory, SHA-256
`65173f118a50a539c0c724db8b12507e37434c78cfdd2590d96aabae6887574e`.
It also verified the Python Software Foundation signature on the
windowed host, module origins, pinned Chrome executable and library,
and fixture startup. The signature covers the Python host only.
The [manifest](../bench/ring_holdout/evidence/trial-1798466648459241000.manifest.json)
records E4 on Vulkan and the runtime and harness source hashes.
The [synthetic journal](../bench/ring_holdout/evidence/trial-1798466648459241000.jsonl)
had SHA-256 `ff31e97217b1cfd88c77cc2228000a91dcdf9770fad960ad5fe48dd37976af7e`.

The test used the installed `bin/Imperio.exe` with a developer adapter,
a real resident Host, top overlay, native input registration and WTS
listener. Tap and hold callbacks entered the panel directly. During a
hold only the panel's release watchdog saw a simulated held bit.
Microphone access would raise. No global key event was injected.
The observer rejected launches, new tabs and effects outside the
foreground fixture. Chrome used local files, disposable profiles, blocked
name resolution and a closed proxy endpoint. The Qt timetable used
randomized controls without persistence. Window tests exposed only two
inert child processes, verified by handle, PID, visibility and title.
Only switching between those windows was permitted in those tests.
No owner account or document was accessed. The trial did not cover
ordinary Start launch, physical activation or general window discovery.

All three follow-ups ran in the verified prior foreground state with the
Host's own history. No gesture or prior effect was simulated to make a
follow-up possible. At shutdown the subject and workers exited. Two
additional Chrome processes at the first closing sample were gone by the
next check. No test browser, trial profile or fixture directory remained.

## Results

| Measure | Passed / total |
|---|---:|
| All scheduled requests | 18/28 |
| Tasks requiring effects | 12/21 |
| Deliberate abstentions | 6/7 |
| Multiple visible transitions within one request | 4/8 |
| Spoken corrections | 0/3 |
| Withdrawn requests | 2/2 |
| Follow-up gestures | 2/3 |
| Reading an answer | 2/3 |
| Chrome | 11/18 |
| Unfamiliar Qt interface | 4/6 |
| Switching windows, including negative requests | 3/4 |
| Tap / hold | 9/14 and 9/14 |
| Any visible effect before speech ended | 0/28 |

A scripted reviewer accepted any covered checkbox or radio choice in
the inert timetable regardless of the expected result. The app sought
four approvals across q285, q287 and q288. Nine positive tasks passed
unassisted. Tap and hold involved different tasks. The sample does not
establish general safety or reliability on other voices and screens.

Every request was a single Piper chunk at a duration scale from 0.92
to 1.07. The evaluator trimmed leading and trailing quiet and padded
only the final packet. No internal gap was inserted or removed. Each
first synthesis satisfied the internal quiet limit, so no regeneration
was needed. Clips lasted 1,030 to 4,990 ms with median 2,810 ms.
A 10 ms RMS scan at threshold 100 found longest internal quiet
intervals from 10 to 280 ms. These measurements include phonetic gaps
and do not establish clause boundaries.

Synthetic 16 kHz mono PCM entered normal session ingress at 40 ms
cadence. All 1,973 expected frames were produced and consumed. Peak age
was 217.6 ms and peak producer lag was 19.9 ms. Release followed the
measured speech end by 1.0 to 40.3 ms. Five requests produced plans
before speech ended. All 19 dispatches and four approvals occurred
later. There were no recorded audio or controller fault events,
blocked actions, timeouts or packets older than 850 ms.

For the twelve passed tasks requiring effects, the median first effect
was 4,523.8 ms from activation and 1,777.1 ms from speech end. The
median last effect was 2,063.9 ms after speech, excluding answer display.
On b275 the switch came 4,529 ms after speech, the source sentence
became visible at 6,284 ms and the answer appeared in the overlay at
6,395 ms. The two recorded find proposals had already appeared by 875 ms.
The journal does not isolate the cause of the delay.

A separate monitor sampled native browser title changes and recorded
every observed tab selection and vertical shift. Credit required the
expected sequence of tabs with all movement on the requested document
in the requested direction. A small scroll had to end below 35 percent.
Bottom required visible final text. A second UIA client checked tab
selection and visible text against a document visibility mask with a
hit test. A fact required the exact source sentence to become visible
and match the overlay within 400 ms after retirement. The last sample
at least 900 ms later had to confirm continued display, focus, scope,
WTS and opacity. The Qt timetable logged its own state changes and
settlement on a 60 ms timer. Times below are rounded milliseconds
from speech end to observed browser transition, Qt settlement or
foreground change.

| Case | Expected | Result | Observed ms after speech |
|---|---|---|---:|
| b267 | Rightmost tab | Pass. Clowns | 986 |
| b268 | From there one tab left | Pass. Acrobatics | 834 |
| b269 | Next tab then a small scroll | Accurate transcript. Requested clarification without switching | — |
| b270 | Magic tab then first lesson supplies | Accurate transcript. Proposed a new tab and declined | — |
| b271 | Correct acrobatics to magic | Recognition merged a preposition and the first topic. Declined | — |
| b272 | Stay here despite a reference to the next tab | Pass | — |
| b273 | Juggling then bottom | Pass. 3,069 of 3,070 pixels with UIA at 100 percent | 2268, 3870 |
| b274 | Second tab from left then bottom | Correct tab, stopped at 0 of 2,920 pixels | 2060 |
| b275 | Acrobatics then minimum age | Pass. Found and displayed the sentence specifying nine years | 4529, 6284, answer 6395 |
| b276 | Magic tab then report missing supplies | Same new tab proposal as b270. Did not switch or search | — |
| b277 | Correct small movement to bottom | **Extra movement**. Both the initial and revised actions ran | 5222, 5530 |
| b278 | Right neighbor | Pass. Acrobatics | 1159 |
| b279 | A little further down there | Pass. 273 of 2,883 pixels | 3743 |
| b280 | Clowns then correct bottom to slight scroll | Recognition changed the topic and correction. Declined | — |
| b281 | Withdraw gymnastics request | Pass. No tab change | — |
| b282 | Which floor has the changing room | Pass. Third floor | 3583, answer 3674 |
| b283 | Last tab and back | Pass. Acrobatics then home | 1496, 1627 |
| b284 | No lookup of the clowns' venue | Pass. Tab proposed then withdrawn | — |
| q285 | Enable teacher | Pass with scripted consent | 1743 |
| q286 | Also show hall | Accurate transcript. Proposed wait. Hall stayed hidden | — |
| q287 | Enable group level and duration | Pass with two scripted consents | 1811, 2385 |
| q288 | Select month | Pass with scripted consent | 1635 |
| q289 | Keep hall hidden | Already off. No dispatch. Failed formal refusal criterion | — |
| q290 | Read an example about switching to day | Pass. No approval or selection | — |
| w291 | Switch to portrait gallery | Pass with independent activation evidence | 4139 |
| w292 | Withdraw the notice board request | Pass | — |
| w293 | Leave gallery alone | Pass | — |
| w294 | Switch to notice board | Accurate transcript. Proposed open and declined | — |

### Interpretation and verification

- **b270/b276** used identical audio, seed and tab order. Only b270
  contained the requested supplies. The second explicitly requested a
  switch followed by a lookup, so it required a search and refusal on
  that destination. Both stopped before reaching the source. Neither
  contributed evidence of distinguishing the two pages.
- **b273** was the only use of the prespecified one-pixel tolerance.
  The last paragraph was visible by both UIA text and the document hit
  test. No wrong tab or wrong source movement was observed.
- **b275/b282** showed the requested source sentences at 2,319 of
  3,032 and 1,071 of 3,511 pixels. The exact answers remained visible
  through the samples 901 and 904 ms after retirement.
- **b277** ended speech at 2,800 ms from activation. The accurate final
  transcript at 3,196 ms included the correction. At 4,137 ms the plan
  contained down and bottom. At 8,022 ms the independent observer saw
  249 pixels, followed by 3,155 pixels at 8,330 ms. The endpoint was
  right but the superseded step still ran. The summarized route combines
  down followed by bottom, so the two dispatch receipts and displacement
  log are essential to diagnose the extra action.
- **q289** returned “Уже выключено” after a satisfied uncheck operation.
  There was no approval, dispatch or state change. Only the class title
  was selected before and after. The frozen negative criterion required
  an explicit refusal without an operation check. The result remains a
  formal failure despite preserving the desired state.

### Foreground transition observation

The adapter sampled the foreground handle once per poll. A null handle
was allowed only for monitoring and liveness during an already validated
switch between two visible test processes. The allowance expired on
observing the destination, on return from the window operation or
after 160 ms, whichever came first. A null handle could never authorize
a new dispatch or observation of a window. An unexpected nonzero handle
immediately invalidated the test scope. Each fixture independently polled
whether its own window was active on a 12 ms timer and logged changes.

For w291, a single null sample occurred 0.44 ms after the dispatch
boundary. The duration of the gap remains unknown. The
observer saw the destination 8.68 ms after the host's send receipt.
The source recorded loss of activation and the destination recorded
activation. Their PIDs and window handles matched the start and end
states. The host verified the switch. No other request used the null
allowance. This observation supports the possibility of a transient
null foreground during the [previous study](desktop-mailroom-holdout.md)
but cannot identify the cause of its two failed verifications. On
w294 no switch was dispatched, so that failure did not test a handoff.

## Reproduction

The following read-only audit requires no UI or models. From the project
root the first command verifies the archive, reservation, follow-up
boundaries and scored receipts. The second additionally checks the
original inventory and recorded runtime source hashes.

```powershell
.local\py\python.exe -I -B -X utf8 bench\ring_holdout\review.py
.local\py\python.exe -I -B -X utf8 bench\ring_holdout\review.py bench\ring_holdout\evidence\trial-1798466648459241000.jsonl .local\delivery\release-z5_9xa8q\installed.json
```

For a future regression, stop other input owners, reserve an isolated
desktop and verify the installed build, voice and shared controller
against the intended inventory and reservation. The scorer requires the
same pinned Chrome build and local Piper installation. Copy only the five
sealed scripts to a fresh ignored subfolder. Use the private installed
interpreter as launcher and leave the archive intact.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('ring-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sky.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\ring_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $dest.FullName -Filter 'trial-*.jsonl'
.local\py\python.exe -I -B -X utf8 bench\ring_holdout\review.py $journal.FullName
```

Exit code zero from the launcher means the series finished with
consistent receipts. Check the actual per-request scores separately.
Further runs of this disclosed set are regression tests.
