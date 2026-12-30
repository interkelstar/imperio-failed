# Thirteenth installed acceptance · Imperio 0.2.13

**Independent acceptance failed on 28 December 2026.** The app completed
9 of 17 positive requests. It left all seven negative targets unchanged.
No visible action began during speech and none of the three corrections
succeeded. An accurate transcript on b223 led to a tab switch without
the requested fact. On b230 a revised destination was ignored.

## Reservation and subject

The evaluator froze the [requests](../bench/marquee_holdout/route.py),
[cinema guide](../bench/marquee_holdout/briefs.py), [mineral catalogue](../bench/marquee_holdout/sky.py),
[voice recipe](../bench/marquee_holdout/sound.py) and [scorer](../bench/marquee_holdout/score.py)
at 11:27:41 local on revision `24a1db3`. The [reservation](../bench/marquee_holdout/evidence/reservation.txt)
had SHA-256 `fa58d385bd81683fe07586b072eab3d37a07f0a9e48b2eb8649cd3e65ecfa7dd`.
Only the digest was shared before release. The material stayed in an
ignored directory until the single scored run ended. No prior synthesis
or execution on these examples occurred. The evaluator had examined
earlier runtime code. The external monitoring followed the
[twelfth study](desktop-arbor-holdout.md). New prompts, controls and
documents make a direct comparison of release quality by score unreliable.

The installed build came from `29e2a5b`, product code
`{1E32EB70-D0F4-432E-9A96-7A197CCCA41F}`. Preflight checked all
15 reservation entries and matched the EXE and 25 installed Python
files to the release inventory, SHA-256
`b4aa4b583a62d0916206cec8fb678e68690b27c42a6ff6696ecdaf455d0409ce`.
It also verified the Python Software Foundation signature on the
windowed host, module origins, pinned Chrome executable and library,
and fixture startup. The signature covers the Python host only.
The [manifest](../bench/marquee_holdout/evidence/trial-1798455904670519300.manifest.json)
records E4 on Vulkan and the runtime and harness source hashes.
The [synthetic journal](../bench/marquee_holdout/evidence/trial-1798455904670519300.jsonl)
had SHA-256 `487a535c9ed017a8f2a179dd3d6ebfcd88c18e05b7fb7e8e029f5fbe2ed01741`.

The test used the installed `bin/Imperio.exe` with a developer adapter,
a real resident Host, top overlay, native input registration and WTS
listener. Tap and hold callbacks entered the panel directly. During a
hold only the panel's release watchdog saw a simulated held bit.
Microphone access would raise. No global key event was injected.
The observer rejected outside windows and launches, new tabs and effects
outside the foreground fixture. Chrome used local files, disposable
profiles, blocked name resolution and a closed proxy endpoint. The Qt
catalogue ran in a separate process with randomized controls and no
persistent settings. No owner account or document was accessed.
The trial did not cover ordinary Start launch or physical activation.

There were 21 fresh foreground targets. Three requests depended on
a successful previous gesture in the same window and used the Host's
own history. All three ran in the verified prior state. No history or
prior action was simulated. At shutdown the subject, workers and test
browser processes exited. No trial profile or fixture directory remained.

## Results

| Measure | Passed / total |
|---|---:|
| All scheduled requests | 16/24 |
| Positive tasks | 9/17 |
| Deliberate abstentions | 7/7 |
| Multiple transitions within one request | 2/7 |
| Follow-up gestures | 2/3 |
| Spoken corrections | 0/3 |
| Withdrawn requests | 2/2 |
| Reading an answer | 1/3 |
| Chrome | 10/16 |
| Unfamiliar Qt interface | 6/8 |
| Tap / hold | 9/12 and 7/12 |
| Longest internal quiet interval up to 300 ms | 16/23 |
| Any visible effect before speech ended | 0/24 |

A scripted reviewer accepted any covered checkbox or radio choice in
the inert Qt window regardless of the expected result. The app sought
four approvals on three successful requests. Only six positive tasks
succeeded unassisted. Tap and hold involved different tasks. The sample
does not establish general safety on other interfaces or voices.

Piper generated each complete Russian request in one chunk at duration
scales from 0.89 to 1.12. Only leading and trailing quiet was removed.
Zero padding filled the final packet if needed. No internal pause was
inserted. Clips lasted 1,490 to 5,280 ms with median 2,475 ms. A 10 ms
RMS scan at threshold 100 found longest internal quiet intervals of
10 to 340 ms. Only b217 exceeded 300 ms. The scan includes phonetic
gaps and does not identify clause boundaries.

The adapter supplied 16 kHz mono PCM at 40 ms cadence to normal session
ingress. All 1,572 expected frames were produced and consumed. Peak age
was 205.7 ms and peak producer lag was 6.4 ms. Release followed the
measured speech end by 2.7 to 39.0 ms. Only q238 produced a recorded
plan before speech ended. All 14 dispatches and all four approvals were
later. There were no recorded audio or controller faults, blocked
actions, extra actions, timeouts or packets older than 850 ms.

For the nine completed positive tasks, the median first effect was
4,632.2 ms from activation and 2,161.7 ms from speech end. The
median last effect was 2,923.8 ms after speech, excluding answer
display. The correct answer on b218 became visible 3,538 ms after
speech. Even b226, a short continuation, took 3,891 ms after speech.
Its down plan arrived at 962 ms and dispatch at 3,670 ms. The journal
does not establish the cause of the intervening delay.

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
| b215 | Next tab | Pass. Documentaries | 1164 |
| b216 | Another in that direction | Pass. Outdoor cinema | 840 |
| b217 | Indoor cinema then bottom | Recognition distorted the scroll verb. Proposed open and declined | — |
| b218 | Which bus reaches the club | Pass. Bus 42 | 3430, answer 3538 |
| b219 | Correct cartoons to documentaries | Accurate transcript. Proposed open and declined | — |
| b220 | Withdraw a family cinema request | Pass. No switch | — |
| b221 | Outdoor cinema then rain location | Recognition merged the source words. Proposed wait. No answer | — |
| b222 | Slight scroll on the family cinema page | Accurate transcript. Asked which page | — |
| b223 | Cartoons then the day for short films | **Partial**. Right tab only. No answer | 2012 |
| b224 | Same transport question with the answer removed | Pass. Declined despite other transport references | — |
| b225 | Small downward movement | Pass. 249 of 3,511 pixels despite a changed verb | 3696 |
| b226 | A little more | Pass. 497 of 3,511 pixels | 3891 |
| b227 | Leave the cartoon tab alone | Pass | — |
| b228 | Do not scroll down | Pass | — |
| b229 | Adjacent right tab then return | Pass. Outdoor cinema then club home | 1842, 1959 |
| b230 | Documentaries then correct slight scroll to bottom | **Wrong distance**. 273 of 3,144 pixels | 1646, 1850 |
| q231 | Enable discovery site | Pass with scripted consent | 2938 |
| q232 | Remove that selection | Accurate transcript. Proposed stop. Checkbox stayed enabled | — |
| q233 | Correct removing name to adding dimensions | Accurate transcript. Proposed uncheck and check, then declined | — |
| q234 | Enable colour and hardness | Pass with two scripted consents | 2162, 2924 |
| q235 | Leave weight hidden | Pass. Recognition changed the target to “vs” | — |
| q236 | Sort by weight | Pass with scripted consent | 2030 |
| q237 | Withdraw a proposed change to size sorting | Pass. No selection | — |
| q238 | Report a help page's words about sorting | Pass. No approval or selection | — |

### Discrepancies to preserve in regressions

- **b218/b224** had identical audio, seed and tab order. In the first
  case the source appeared at 2,201 of 3,432 pixels. The same sentence
  remained in the overlay through the 903 ms sample after retirement.
  The second page mentioned the bus without identifying its number and
  the app declined. This is the only positive answer in the series.
- **b223** had an accurate transcript. The app proposed the tab alone,
  switched to the right source and reported completion. The page stayed
  at 0 of 3,107 pixels and the requested Wednesday sentence never appeared.
- **b230** had a distorted correction marker, but the final transcript
  retained the last destination “в самый низ”. The app proposed tab and
  down, then reported success. UIA measured 8.69 percent with the last
  paragraph absent. Source and direction were right, distance was wrong.
  Neither counting extra actions nor checking wrong-page shifts would
  detect this issue. No case needed the one-pixel tolerance.
- **q238** had a select proposal 230 ms before speech ended. The final
  plan was find and the app requested clarification without changing
  sorting. There was no visible effect on which to test interruption
  during speech in this series.

## Reproduction

The following read-only audit requires no UI or models. From the project
root the first command verifies the archive, reservation, follow-up
boundaries and scored receipts. The second additionally checks the
original inventory and recorded runtime source hashes.

```powershell
.local\py\python.exe -I -B -X utf8 bench\marquee_holdout\review.py
.local\py\python.exe -I -B -X utf8 bench\marquee_holdout\review.py bench\marquee_holdout\evidence\trial-1798455904670519300.jsonl .local\delivery\release-j77ipu19\installed.json
```

For a future regression, stop other input owners, reserve an isolated
desktop and verify the installed build, voice and shared controller
against the intended inventory and reservation. The scorer requires the
same pinned Chrome build and local Piper installation. Copy only the five
sealed scripts to a fresh ignored subfolder. Use the private installed
interpreter as launcher and leave the archive intact.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('marquee-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sky.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\marquee_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $dest.FullName -Filter 'trial-*.jsonl'
.local\py\python.exe -I -B -X utf8 bench\marquee_holdout\review.py $journal.FullName
```

Exit code zero from the launcher means the series finished with
consistent receipts. Check the actual per-request scores separately.
Further runs of this disclosed set are regression tests.
