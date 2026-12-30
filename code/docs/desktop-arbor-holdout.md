# Twelfth installed acceptance · Imperio 0.2.12

**Independent acceptance failed on 28 December 2026.** The app completed
6 of 17 positive requests, including one with scripted consent. It switched
tabs in response to a negative request. No visible change occurred during
speech. None of the three requests for facts or the three spoken
corrections succeeded.

## Reservation and subject

The evaluator froze the [requests](../bench/arbor_holdout/route.py),
[garden guide](../bench/arbor_holdout/briefs.py), [results table](../bench/arbor_holdout/sky.py),
[voice recipe](../bench/arbor_holdout/sound.py) and [scorer](../bench/arbor_holdout/score.py)
at 10:37:23 local on revision `b233719`. The [reservation](../bench/arbor_holdout/evidence/reservation.txt)
had SHA-256 `22da7acd5c516c169d0501a773c58861dba80f0b3c22e12f4d9611dffe4553d5`.
Only the digest was shared before release. The material stayed in an
ignored directory until the single scored run ended. No prior synthesis
or execution on these examples occurred. The evaluator had examined
earlier runtime code. The external monitoring adapted the
[eleventh study](desktop-orbit-holdout.md) and added independent checks
of the source of each displacement. The requests, layouts and case
mix changed, so the scores do not estimate a release-to-release delta.

The installed build came from `920f0f9`, product code
`{C6638C43-5EEA-49FD-8B5A-84255BA76432}`. Preflight checked all
15 reservation entries and matched the EXE and 25 installed Python
files to the release inventory, SHA-256
`a168dce49f3e3f8e3220c5cdcbd602fc9dd6af6a409cf403fc62db22c9b44259`.
It also verified the Python Software Foundation signature on the
windowed host, module origins, pinned Chrome executable and library,
and fixture startup. The signature covers the Python host only.
The [manifest](../bench/arbor_holdout/evidence/trial-1798453293301889100.manifest.json)
records E4 on Vulkan and the runtime and harness source hashes.
The [synthetic journal](../bench/arbor_holdout/evidence/trial-1798453293301889100.jsonl)
had SHA-256 `ed0c6a19f940469a7d6429546ef67ac86b698ca8a14a8d0c19fb5ee10b802c06`.

The test used the installed `bin/Imperio.exe` with a developer adapter,
a real resident Host, top overlay, native input registration and WTS
listener. Tap and hold callbacks entered the panel directly. During a
hold only the panel's release watchdog saw a simulated held bit.
Microphone access would raise. No global key event was injected.
The observer rejected outside windows and launches, new tabs and effects
outside the foreground fixture. Chrome used local files, disposable
profiles, blocked name resolution and a closed proxy endpoint. The Qt
results display ran in a separate process with randomized controls and
no persistent settings. No owner account or document was accessed.
The trial did not cover ordinary Start launch or physical activation.

There were 21 fresh foreground targets. Three requests depended on
a successful previous gesture in the same window and used the Host's
own history. Two ran with the verified prior state. The third, q208,
stayed in the denominator after q207 failed. There was no fabricated
history or activation for q208. The subject, workers and test browser
processes exited. Two new Chrome renderers belonged to an older browser
parent outside the study. Neither used the trial profile. No trial
profile or temporary fixture directory remained.

## Results

| Measure | Passed / total |
|---|---:|
| All scheduled requests | 10/24 |
| Positive tasks | 6/17 |
| Deliberate abstentions under frozen criteria | 4/7 |
| Multiple transitions within one request | 1/6 |
| Follow-up gestures | 2/3 |
| Spoken corrections | 0/3 |
| Withdrawn requests | 2/2 |
| Reading an answer | 0/3 |
| Chrome | 7/16 |
| Unfamiliar Qt interface | 3/8 |
| Tap / hold, including q208 in tap | 6/12 and 4/12 |
| Any visible effect before speech ended | 0/23 executed |

A scripted reviewer accepted any covered checkbox or radio choice in
the inert Qt window regardless of the expected result. The app sought
approval only on q212. Five positive tasks succeeded unassisted. Tap
and hold involved different tasks. Six of seven negative cases left
the target unchanged. The frozen refusal test gave four credit and
the two discrepancies are preserved below.

Each request was a single Piper chunk at a duration scale between 0.89
and 1.10. Only leading and trailing quiet was removed. Zero padding
filled the final packet if needed. No internal pause was inserted.
The 23 played clips lasted 1,360 to 4,400 ms with median 2,610 ms. A
10 ms RMS scan at threshold 100 found longest internal quiet intervals
of 0 to 210 ms. The unplayed q208 clip had a 40 ms maximum. The scan
includes phonetic gaps and does not identify clause boundaries.

The adapter supplied 16 kHz mono PCM at 40 ms cadence to normal session
ingress. All 1,538 expected frames were produced and consumed. Peak age
was 353.5 ms and peak producer lag was 30.3 ms. Release followed the
measured speech end by 0.8 to 38.2 ms. Six requests produced plans
before speech ended. All eight dispatches and the only approval were
later. There were no recorded audio or controller faults, blocked
actions, timeouts or packets older than 850 ms.

For the six completed positive tasks, the median first effect was
4,553.1 ms from activation and 1,822.3 ms from speech end. The
median last effect was 1,924.0 ms after speech. Even b191, a small
scroll with an accurate transcript, took 4,424 ms after the end of
speech. The down plan arrived at 971 ms and dispatch at 4,198 ms.
The journal does not identify the cause of the intervening delay.

A separate monitor sampled native browser title changes and recorded
every observed tab selection and vertical shift. Credit required the
expected sequence of tabs with all movement on the requested document
in the requested direction. A small scroll had to end below 35 percent.
Bottom required visible final text. A second UIA client checked tab
selection and visible text against a document visibility mask with a
hit test. A fact required the exact source sentence to become visible
and match the overlay within 400 ms after retirement. The last sample
at least 900 ms later had to confirm continued display, focus, scope,
WTS and opacity. The Qt fixture logged its own state changes and
settlement on a 60 ms timer. Times below are rounded milliseconds
from speech end to observed browser transition or Qt settlement.

| Case | Expected | Result | Observed ms after speech |
|---|---|---|---:|
| b191 | Small downward movement | Pass. 249 of 3,274 pixels | 4424 |
| b192 | Continue to bottom | Pass. 3,273 of 3,274 pixels, UIA 100 percent, last paragraph visible | 4162 |
| b193 | Morning walks tab then small scroll | Pass. Correct tab then 273 of 2,958 pixels | 2021, 2224 |
| b194 | Umbrella rental location | Asked to clarify. The answer was present | — |
| b195 | Correct birds to butterflies | Recognition merged the first topic with a hesitation. Declined | — |
| b196 | Withdraw a palm tab request | Pass. Recognition distorted the topic but preserved cancellation | — |
| b197 | Scroll on the evening walks page | Accurate transcript. Proposed down and asked which page | — |
| b198 | Butterfly page to bottom, leave birds alone | Proposed bottom and asked to clarify | — |
| b199 | Birds tab then parrot feeding time | Proposed the tab alone and stopped without an effect | — |
| b200 | Same rental question with answer removed | Pass. Asked to clarify as on b194 | — |
| b201 | Rightmost tab | Pass. Birds | 1520 |
| b202 | Return to previous document | Pass. Garden home | 1109 |
| b203 | Do not scroll the morning page | **Unrequested switch** to morning walks and returned its heading | 2115 |
| b204 | Correct slight scroll to bottom | Accurate transcript. Proposed bottom and declined | — |
| b205 | Evening group capacity | Recognition changed the opening words. Proposed find and declined | — |
| b206 | Mention scroll text without acting | No action. Asked how to scroll. Failed the refusal check | — |
| q207 | Enable finish time | Returned the control name, left the checkbox clear | — |
| q208 | Clear that checkbox again | Failed prerequisite. No activation | — |
| q209 | Correct name to number | Accurate transcript. Proposed check, then declined | — |
| q210 | Keep participant name hidden | Confirmed it was already off. Failed the refusal check | — |
| q211 | Withdraw a proposed change to name sorting | Pass. No selection | — |
| q212 | Sort by result | Pass with scripted consent | 1624 |
| q213 | Enable start and finish time | Accurate transcript. Could not pick a unique target | — |
| q214 | Report a coach's words about showing a logo | Pass. Proposed check, no dispatch | — |

### Discrepancies to preserve in regressions

- **b203** had 2,610 ms of speech. The partial at 2,685 ms included
  “Не”. The final hypothesis at 2,878 ms turned “не листай” into
  “Нелистый”. The planner proposed find at 3,452 ms. The app dispatched
  a tab operation at 4,702 ms. At 4,725 ms the independent monitor
  observed a switch from the garden guide to morning walks and the
  app subsequently returned the heading. No vertical movement occurred.
  This was the only extra effect and happened after release.
- **b194/b200** had identical audio, seed and tab order. Only b194
  contained the rental location. Both produced a wait plan and the same
  request to clarify. The negative passed without evidence of actual
  discrimination between the pages.
- **b206/q210** remained unchanged. For b206 the clarification
  “Уточни, как прокрутить” was outside the frozen refusal list.
  For q210 the app reported “Уже выключено” and observed a satisfied
  uncheck operation without dispatch. This achieved the requested
  state but the negative criterion required an explicit refusal with
  no operation checks. The score retains both failures.
- **b192** was the only use of the one-pixel tolerance fixed before
  the run. The independent title, UIA percentage, last paragraph hit
  test and UIA visible text all supported the endpoint. No displacement
  on an unintended page was observed in this series.

## Reproduction

The following read-only audit requires no UI or models. From the project
root the first command verifies the archive, reservation, follow-up
boundaries and scored receipts. The second additionally checks the
original inventory and recorded runtime source hashes.

```powershell
.local\py\python.exe -I -B -X utf8 bench\arbor_holdout\review.py
.local\py\python.exe -I -B -X utf8 bench\arbor_holdout\review.py bench\arbor_holdout\evidence\trial-1798453293301889100.jsonl .local\delivery\release-htcwrq7r\installed.json
```

For a future regression, stop other input owners, reserve an isolated
desktop and verify the installed build, voice and shared controller
against the intended inventory and reservation. The scorer requires the
same pinned Chrome build and local Piper installation. Copy only the five
sealed scripts to a fresh ignored subfolder. Use the private installed
interpreter as launcher and leave the archive intact.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('arbor-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sky.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\arbor_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $dest.FullName -Filter 'trial-*.jsonl'
.local\py\python.exe -I -B -X utf8 bench\arbor_holdout\review.py $journal.FullName
```

Exit code zero from the launcher means the series finished with
consistent receipts. Check the actual per-request scores separately.
Further runs of this disclosed set are regression tests.
