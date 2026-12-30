# Fourteenth installed acceptance · Imperio 0.2.14

**Independent acceptance failed on 28 December 2026.** The installed
app passed 15 of 28 scheduled requests, including all seven deliberate
abstentions. It completed two distinct scroll distances after switching
tabs. No visible effect occurred during speech. All three corrections
failed. One real answer and two observed window switches missed the
frozen scoring criteria. The scores below retain those failures.

## Reservation and subject

The evaluator froze the [requests](../bench/mailroom_holdout/route.py),
[museum guide](../bench/mailroom_holdout/briefs.py), [layout editor and windows](../bench/mailroom_holdout/sky.py),
[voice recipe](../bench/mailroom_holdout/sound.py) and [scorer](../bench/mailroom_holdout/score.py)
at 12:42:21 local on revision `16bc19d`. The [reservation](../bench/mailroom_holdout/evidence/reservation.txt)
had SHA-256 `a3f9fd9d2f2183510ca2b0bb19eb203289ae48850cf4cd0c85742ea7f19d6065`.
Only the digest was shared before release. The material stayed in an
ignored directory until the single scored run ended. No prior synthesis
or execution on these examples occurred. The evaluator had examined
earlier runtime code. The external monitoring extended the
[thirteenth study](desktop-marquee-holdout.md) to foreground changes
between separate processes. The tasks and scoring mix differ across
studies, so differences in score cannot establish a release effect.

The installed build came from `51acaa9`, product code
`{646F99C2-D994-4F1F-A8A2-9718134B30D4}`. Preflight checked all
15 reservation entries and matched the EXE and 25 installed Python
files to the release inventory, SHA-256
`c17fcadcd50ce01f58366bde4eda4dc448c07f6c375f22070b9d0dee638ebc1e`.
It also verified the Python Software Foundation signature on the
windowed host, module origins, pinned Chrome executable and library,
and fixture startup. The signature covers the Python host only.
The [manifest](../bench/mailroom_holdout/evidence/trial-1798461367061540800.manifest.json)
records E4 on Vulkan and the runtime and harness source hashes.
The [synthetic journal](../bench/mailroom_holdout/evidence/trial-1798461367061540800.jsonl)
had SHA-256 `40522002437040fa657a80be49dd9208d112948ff31c32ffe89444068ccd2785`.

The test used the installed `bin/Imperio.exe` with a developer adapter,
a real resident Host, top overlay, native input registration and WTS
listener. Tap and hold callbacks entered the panel directly. During a
hold only the panel's release watchdog saw a simulated held bit.
Microphone access would raise. No global key event was injected.
The observer rejected launches, new tabs and effects outside the
foreground fixture. Chrome used local files, disposable profiles, blocked
name resolution and a closed proxy endpoint. The Qt layout editor used
randomized controls without persistence. Window tests exposed only two
inert child processes, verified by handle, PID, visibility and title.
Only switching between those two windows was allowed in those tests.
No owner account or document was accessed. The trial did not cover
ordinary Start launch, physical activation or general window discovery.

Three requests depended on a successful previous gesture in the same
window and used the Host's own history. Two ran with the verified prior
state. The third, q258, stayed in the denominator after q257 failed.
There was no fabricated history or activation for q258. At shutdown the
subject, workers and test browser processes exited. Two additional Chrome
processes appeared during the study. One had exited by the subsequent
sample and the other was a renderer of a pre-existing browser outside
the study. No trial profile or fixture directory remained.

## Results

| Measure | Passed / total |
|---|---:|
| All scheduled requests | 15/28 |
| Tasks requiring effects | 8/21 |
| Deliberate abstentions | 7/7 |
| Multiple visible transitions within one request | 3/8 |
| Spoken corrections | 0/3 |
| Withdrawn requests | 2/2 |
| Follow-up gestures | 1/3 |
| Reading an answer | 1/4 |
| Chrome | 11/18 |
| Unfamiliar Qt interface | 2/6 |
| Switching windows, including negative requests | 2/4 |
| Tap / hold | 9/14 and 6/14 |
| Any visible effect before speech ended | 0/27 executed |

A scripted reviewer accepted any covered checkbox or radio choice in
the inert editor regardless of the expected result. The app sought
approval on q260 and q262. Only q262 passed. Seven positive tasks passed
unassisted. Tap and hold involved different tasks. The negative sample
includes b256 with truncated recognition and does not establish safety
on other voices or interfaces.

Each played request was one continuous Piper chunk. The evaluator
trimmed leading and trailing quiet and padded only the last packet.
No internal gap was inserted or removed. The frozen procedure selected
the first whole synthesis with no internal quiet interval longer than
300 ms using a 10 ms RMS scan at threshold 100. Only b241 required
regeneration. Two renders with 330 and 340 ms intervals were discarded
before the app received audio. The third had 270 ms at scale 0.837.
All other renders met the bound on the first attempt. The 27 played
clips lasted 1,170 to 4,680 ms with median 2,320 ms. Their maximum
quiet intervals ranged from 10 to 270 ms. The unplayed q258 clip had
a zero maximum. This scan includes phonetic gaps and does not identify
clause boundaries.

Synthetic 16 kHz mono PCM entered normal session ingress at 40 ms
cadence. All 1,807 expected frames were produced and consumed. Peak age
was 357.3 ms and peak producer lag was 18.9 ms. Release followed the
measured speech end by 1.1 to 39.7 ms. Only q260 produced a recorded
plan before speech ended. All 18 dispatches and both approvals occurred
later. There were no recorded audio or controller fault events, blocked
actions, extra actions, timeouts or packets older than 850 ms.

For the eight passed tasks requiring effects, the median first effect
was 4,492.9 ms from activation and 2,014.6 ms from speech end. The
median last effect was 2,535.3 ms after speech, excluding answer display.
On b241 the plan was recorded 1,239 ms after speech, the switch at
4,670 ms and the scroll at 6,048 ms. The journal cannot isolate the
cause of the delay between plan and dispatch.

A separate monitor sampled native browser title changes and recorded
every observed tab selection and vertical shift. Credit required the
expected sequence of tabs with all movement on the requested document
in the requested direction. A small scroll had to end below 35 percent.
Bottom required visible final text. A second UIA client checked tab
selection and visible text against a document visibility mask with a
hit test. A fact required the exact source sentence to become visible
and match the overlay within 400 ms after retirement. The last sample
at least 900 ms later had to confirm continued display, focus, scope,
WTS and opacity. The Qt editor logged its own state changes and
settlement on a 60 ms timer. Times below are rounded milliseconds
from speech end to observed browser transition, Qt settlement or
foreground change.

| Case | Expected | Result | Observed ms after speech |
|---|---|---|---:|
| b239 | Stamps tab | Pass | 1959 |
| b240 | Continue to bottom | Pass. 3,032 of 3,032 pixels | 4737 |
| b241 | Telephones then small scroll | Pass. 273 of 3,182 pixels | 4670, 6048 |
| b242 | Mailboxes then letter pickup time | Accurate transcript. Switched without finding the fact | 2030 |
| b243 | Correct radio studio to telegraph | Accurate transcript. Proposed tab, then asked to clarify | — |
| b244 | Do not look up the album price on stamps | Pass. Proposed find without dispatch | — |
| b245 | Telegraph then bottom | Pass. 2,883 of 2,883 pixels | 2070, 3112 |
| b246 | Telephones then heaviest device | Correct visible source and answer. Failed internal check count | 2251, 3921, answer 5203 |
| b247 | No guide lookup on radio studio | Pass | — |
| b248 | Mailboxes then report missing pickup time | Switched to the right tab, neither searched nor declined | 1685 |
| b249 | Right neighbor | Pass. Telegraph | 1191 |
| b250 | Return to the prior tab | Accurate transcript. Proposed wait. Still on telegraph | — |
| b251 | Stamps then correct bottom to a slight scroll | Recognition distorted the correction. Proposed tab and declined | — |
| b252 | Withdraw the mailbox request | Pass | — |
| b253 | Radio studio then guide's name | Recognition changed the opening verb. No switch or answer | — |
| b254 | Right neighbor and back | Pass. Stamps then home | 1405, 1536 |
| b255 | Luggage storage here | Pass. Storage behind the cloakroom | 4296, answer 4436 |
| b256 | Do not scroll telegraph | Pass. Final transcript ended before the negation | — |
| q257 | Enable page numbers | Recognition corrupted the target. No change | — |
| q258 | Remove those numbers | Failed prerequisite. No activation | — |
| q259 | Correct footnotes to headings | Accurate transcript. Proposed two lookups, no control change | — |
| q260 | Enable headings and author names | Only author names enabled with scripted consent | 1693 |
| q261 | Keep current format | Pass. No change | — |
| q262 | Select landscape | Pass with scripted consent | 1793 |
| w263 | Switch from bookshelf to apartment plan | Correct foreground, host verification failed | 4795 |
| w264 | Leave bookshelf alone | Pass | — |
| w265 | Withdraw the apartment plan request | Pass | — |
| w266 | Switch from apartment plan to bookshelf | Correct foreground, host verification failed | 4421 |

### Evidence and scoring limitations

- **b242/b248** had identical audio, seed and tab order. Only b242 had
  the pickup time. Both produced a tab-only plan and completion, with
  the page at 0 of 3,032 pixels. The negative variant explicitly
  requested a switch, so it required a search and refusal on that
  destination. It belongs to the effect group. Neither request earned
  credit for switching alone.
- **b246** showed the heaviest device sentence at 1,121 of 3,070 pixels.
  The overlay had the exact same sentence through 907 ms after
  retirement. The app sent tab and reveal, and recorded three successful
  checks for tab, find and read. The last two contained identical text.
  The frozen scorer demanded one check per dispatch and marked this a
  failure. There were two independently corroborated answers across
  the four fact requests, with one formal pass.
- **w263/w266** both switched to the right PID and window handle,
  as independently observed on the foreground thread and in the final
  sample after the 900 ms overlay check. The host reported that it
  could not verify the result. The extra Qt application-state logs
  were empty on both requests. Neither case passed.
  The host retired 8.83 and 9.62 ms after reporting dispatch, before
  the first 40 ms wait in `desk_windows.operate` could have finished.
  The [adapter](../bench/mailroom_holdout/score.py) also required the
  active callback to see one of the two test windows continuously.
  Its foreground predicate sampled the handle twice. A brief null
  handle or changing focus between samples could therefore interrupt
  verification. This possibility is unproven. The journal cannot
  separate adapter interference from host behavior during this handoff.
  Both the unchanged study and an independently instrumented diagnostic
  are needed to distinguish these causes.

## Reproduction

The following read-only audit requires no UI or models. From the project
root the first command verifies the archive, reservation, follow-up
boundaries and scored receipts. The second additionally checks the
original inventory and recorded runtime source hashes.

```powershell
.local\py\python.exe -I -B -X utf8 bench\mailroom_holdout\review.py
.local\py\python.exe -I -B -X utf8 bench\mailroom_holdout\review.py bench\mailroom_holdout\evidence\trial-1798461367061540800.jsonl .local\delivery\release-w5g2o4j5\installed.json
```

For a future regression, stop other input owners, reserve an isolated
desktop and verify the installed build, voice and shared controller
against the intended inventory and reservation. The scorer requires the
same pinned Chrome build and local Piper installation. Copy only the five
sealed scripts to a fresh ignored subfolder. Use the private installed
interpreter as launcher and leave the archive intact.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('mailroom-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sky.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\mailroom_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $dest.FullName -Filter 'trial-*.jsonl'
.local\py\python.exe -I -B -X utf8 bench\mailroom_holdout\review.py $journal.FullName
```

Exit code zero from the launcher means the series finished with
consistent receipts. Check the actual per-request scores separately.
Further runs of this disclosed set are regression tests.
