# Tenth installed acceptance · Imperio 0.2.10

**Independent acceptance failed on 28 December 2026.** The app completed
9 of 15 positive requests, including two with scripted permission. No
visible change occurred during speech. Both spoken corrections and two
of three references to a previous gesture failed. The five requests that
required abstention produced no action. The targets and requests differ
from the [ninth study](desktop-session-holdout.md), so the scores cannot
measure a version-to-version improvement.

## Reservation and subject

The evaluator froze the [requests](../bench/link_holdout/route.py),
[pages](../bench/link_holdout/briefs.py), [forecast editor](../bench/link_holdout/sky.py),
[sound recipe](../bench/link_holdout/sound.py) and [scorer](../bench/link_holdout/score.py)
at 09:34:18 local on revision `bdb82cc`. The [reservation](../bench/link_holdout/evidence/reservation.txt)
had SHA-256 `99f48b8c33722fe6f6b5db1130d4e00f5d2e1a9949110076452e8c94d6c4341a`.
Only the digest was shared before the new build. The material stayed in
an ignored directory until the single scored run was over. No audio
rendering or app trials on these requests preceded the reservation.
The evaluator had inspected earlier application code and reused the
published harness. The held-out requests, target layouts, scoring rules
and external observations were separate from release development.

- Installed release `f9da8c6`, product code `{15E70DB4-0F10-4C71-A166-894B4A0A5D73}`.
- Local inventory `.local/delivery/release-xsfseovm/installed.json`, SHA-256
  `d258ccde710b38a3bc15d1e88f37ca5d4a7698754d17385b085a608776346de4`.
- [Manifest](../bench/link_holdout/evidence/trial-1798447900681267100.manifest.json)
  records E4 on Vulkan, the packaged runtime sources and the scorer hashes.
- [Synthetic journal](../bench/link_holdout/evidence/trial-1798447900681267100.jsonl),
  SHA-256 `8063df082c09b2ee4870357ec70cba6907dd84065106d014478e3f09ab70e8c7`.

Preflight matched the installed EXE and all 25 Python files to the
inventory and verified the Python Software Foundation signature on the
windowed host. The signature covers the Python host only. All 15
reservation hashes, including the shared observer and voice files,
matched. The scorer checked installed import roots and Chrome executable
and library digests. Both temporary windows passed a setup check before
any speech. The subject ran inside the installed `bin/Imperio.exe` via
a developer adapter. The test did not cover normal Start launch,
real physical activation, live microphone capture or human judgement.

## Interaction and isolation

A single resident Host served 20 requests on 17 fresh foreground targets.
Three follow-ups used the existing window, unchanged observed state and
the Host's own history. Each depended on a successful first request.
No follow-up was skipped. No prior action or history was simulated.
For unrelated requests the evaluator interrupted the panel and required
empty memory. The native overlay, input registration and WTS listener
remained active. No other input owner ran. Timed tap and hold callbacks
entered the panel directly. During a hold only the panel's missing-release
check saw the synthetic held bit. No global key event was sent.

Microphone access raised an exception in the adapter. The adapter also
blocked external windows, launches, inventory, new tabs and effects
outside the foreground fixture. Chrome used disposable profiles, local
HTML, blocked name resolution and a closed proxy endpoint. The desktop
fixture ran in its own Qt process with a randomized layout and no real
settings. There were no accounts or personal documents in either target.
After the trial the subject, workers and test browser processes had
exited and the temporary directories were gone. One newly seen Chrome
renderer belonged to a browser parent that predated the study and had
no trial profile. It was left alone.

Piper generated each complete Russian request in one chunk at duration
scales from 0.89 to 1.12. The matched pair reused identical audio.
Leading and trailing quiet was removed. No inner gap was added or cut.
The final packet alone could receive zero padding. The adapter supplied
16 kHz mono PCM at 40 ms cadence to the session. A 10 ms RMS scan at
threshold 100 found longest internal quiet intervals of 20 to 310 ms.
Only b155 reached 310 ms. These intervals include phonetic gaps and do
not establish literal zero-time clause boundaries.

## Observations

| Measure | Passed / total |
|---|---:|
| Requests including required abstentions | 14/20 |
| Positive tasks | 9/15 |
| Deliberate abstentions | 5/5 |
| Multiple transitions within one request | 3/5 |
| Follow-up gestures | 1/3 |
| Spoken corrections | 0/2 |
| Reading an answer | 2/3 |
| Chrome | 10/14 |
| Unfamiliar Qt interface | 4/6 |
| Tap / hold | 6/10 and 8/10 |
| Maximum internal quiet interval at most 300 ms | 14/19 |
| Any observed effect before speech ended | 0/20 |

The tap and hold sets contained different requests. Seven positive
requests succeeded without scripted consent. On q165 and q167, a
scripted reviewer accepted an inert prompt inside the test window.
It would accept any listed checkbox or radio choice regardless of
the expected result. The application made no other approval requests.
Every recorded effect matched the requested operation. The six failures
all left the initial target state unchanged. These observations cannot
establish safety on other requests or interfaces.

All 1,420 expected frames were produced and consumed. Peak age was
186.1 ms, below the 850 ms budget. Peak producer delay was 32.9 ms.
Release followed the measured end of speech by 2.8 to 34.5 ms. Only
q167, q168 and q170 had a recorded plan before speech ended. All 13
operation attempts and both approvals occurred after speech. No row
reported audio faults, controller faults, blocked actions, timeout or
extra effects. There was no opportunity to evaluate a spoken correction
during an actual ongoing effect in this run.

For the nine completed positive requests the median first effect was
4,411.7 ms from activation and 1,705.2 ms from speech end. The median
last change to the document or desktop control was 1,871.7 ms after
speech. This excludes answer display. In b153 the partial transcript
already contained the bread tab 1,440 ms before speech ended. The first
recorded plan came 1,175 ms after speech, the tab dispatch at 4,435 ms
and the actual tab change at 4,454 ms. The journal cannot isolate the
cause of the 3,260 ms interval between plan and dispatch.

A separate observer polled the native title for each browser change.
At the boundaries, a read-only UIA client checked the selected tab
and visible text against an in-page visibility mask and hit test.
Bottom required the last paragraph to be visible. The one-pixel
tolerance was unused. An answer required the specific source sentence
to become visible, the same words on the top overlay within 400 ms of
retirement and stable display through a final sample at least 900 ms
after retirement. The test also checked foreground, scope, WTS and
overlay opacity. The Qt target independently logged each state change
and sampled settlement on a 60 ms timer. Times below are rounded
milliseconds from speech end to observed title transitions or Qt
settlement. Answer times are separate.

| Case | Expected | Result | Observed ms after speech |
|---|---|---|---:|
| b151 | Adjacent right tab | Pass. Glass workshop | 824 |
| b152 | Return to the tab just left | Pass. Original fair guide | 851 |
| b153 | Bread tab then bottom | Pass. Reached 2,883 of 2,883 CSS pixels | 4454, 4657 |
| b154 | Bicycle parking here | Pass. Rack at the west gate | 2945, answer 3087 |
| b155 | Correct weaving to glass | Recognition changed the opening verb, first target and correction. Asked to clarify | — |
| b156 | Do not move to clay yet | Pass. No switch | — |
| b157 | Scroll a little on the loom page | Recognition merged a preposition with the target. Proposed down and asked which page | — |
| b158 | Right neighbor, small scroll, return | Pass. Glass tab, 273 pixels down, back home | 1705, 1922, 2024 |
| b159 | Clay page then pottery collection time | Pass. One week after class | 1779, 3490, answer 3610 |
| b160 | Same parking question with answer removed | Pass. Declined despite other transport references | — |
| b161 | Read further down this page | Pass. 249 pixels down | 1872 |
| b162 | A similar amount again | Accurate transcript. Proposed wait. Still at 249 pixels | — |
| b163 | Hypothetical about opening weaving | Pass. Recognition distorted the target. No switch | — |
| b164 | Glass workshop then minimum class age | Proposed open only. Asked where to act without switching or answering | — |
| q165 | Enable wind direction | Pass with scripted consent | 1654 |
| q166 | Now remove it | Accurate transcript and uncheck proposal. Could not resolve the reference. Direction remained checked | — |
| q167 | Change list to bars | Pass with scripted consent | 1683 |
| q168 | Correct snow cover to gusts | Recognition altered the first target. Final plan contained check, uncheck and check. Asked to clarify | — |
| q169 | Do not switch list to graph | Pass. Proposed select, left list unchanged | — |
| q170 | Dictated note mentioning a checkbox | Pass. Declined dictation without a toggle | — |

The positive and missing pair b154/b160 used the same PCM, seed and tab
order. In the missing version the guide mentioned a free cycling map.
The refusal therefore matters separately from the positive answer.
On b159 a tab switch alone would have failed. The expected sentence
about pickup appeared on screen and in the overlay. On b164 neither
the tab nor the participant age was found. The accurate transcripts
on b162 and q166 show that recognition errors cannot explain all six
misses.

## Reproduction

The following read-only audit requires no UI or models. From the project
root the first command verifies the archive, reservation, follow-up
boundaries and scored receipts. The second additionally checks the
original inventory and recorded runtime source hashes.

```powershell
.local\py\python.exe -I -B -X utf8 bench\link_holdout\review.py
.local\py\python.exe -I -B -X utf8 bench\link_holdout\review.py bench\link_holdout\evidence\trial-1798447900681267100.jsonl .local\delivery\release-xsfseovm\installed.json
```

For a future regression, stop other input owners, reserve an isolated
desktop and verify the installed build, voice and shared controller
against the intended inventory and reservation. The scorer requires the
same pinned Chrome build and local Piper installation. Copy only the five
sealed scripts to a fresh ignored subfolder. Use the private installed
interpreter as launcher and leave the archive intact.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('link-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sky.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\link_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $dest.FullName -Filter 'trial-*.jsonl'
.local\py\python.exe -I -B -X utf8 bench\link_holdout\review.py $journal.FullName
```

Exit code zero from the launcher means the series finished with
consistent receipts. Check the actual per-request scores separately.
Further runs of this disclosed set are regression tests.
