# Eleventh installed acceptance · Imperio 0.2.11

**Independent acceptance failed on 28 December 2026.** The installed
app completed 5 of 15 positive requests. It scrolled the wrong page
once and applied the old destination after a spoken correction once.
Both mistakes occurred well after the final transcript. No effect
began during speech. All five negative cases left the target unchanged,
although one legitimate refusal missed the frozen wording check.

## How the evidence was collected

The evaluator reserved [short requests](../bench/orbit_holdout/route.py),
[pages](../bench/orbit_holdout/briefs.py), an [inert stamp editor](../bench/orbit_holdout/sky.py),
[audio recipe](../bench/orbit_holdout/sound.py) and [scorer](../bench/orbit_holdout/score.py)
at 10:04:23 local on revision `e29f8e8`. The [reservation](../bench/orbit_holdout/evidence/reservation.txt)
had SHA-256 `9a6693158b83f5a08963c6abc049b8c7d34a6ab4ead52e8cdaedf19567d1f0d9`.
Only the digest was shared before release. The evaluator kept all
five files private until the only scored run ended. There was no prior
synthesis or execution on these examples. The evaluator had examined
earlier runtime code. The scoring and external observations were
adapted from the [tenth study](desktop-link-holdout.md). New prompts
and layouts preclude a direct comparison of release quality by score.

The installed build came from `dc4c052`, product code
`{6A771545-06A5-44EE-83AD-8EF9EE1E08C8}`. Preflight checked all
15 reservation entries and matched the EXE and 25 installed Python
files to the release inventory, SHA-256
`f8402f73cd706918a0efe0d0db242e92cbc7fba3a88417ee4c101438eb422be0`.
It also verified the Python Software Foundation signature on the
windowed host, module origins, pinned Chrome executable and library,
and fixture startup. The signature covers the Python host only.
The [manifest](../bench/orbit_holdout/evidence/trial-1798450297911468300.manifest.json)
records E4 on Vulkan and the runtime and harness source hashes.
The [synthetic journal](../bench/orbit_holdout/evidence/trial-1798450297911468300.jsonl)
had SHA-256 `875569686fa29505095971ef62c585b36fa043ef0bf0794295b1ba6b70479435`.

The test used the installed `bin/Imperio.exe` with a developer adapter,
a real resident Host, top overlay, native input registration and WTS
listener. Tap and hold callbacks entered the panel directly. During a
hold only the panel's release watchdog saw a simulated held bit.
Microphone access would raise. No global key event was injected.
The observer rejected outside windows and launches, new tabs and effects
outside the foreground fixture. Chrome used local files, disposable
profiles, blocked name resolution and a closed proxy endpoint. The Qt
editor ran in a separate process with randomized controls and no
persistent settings. No owner account or document was accessed. The
test did not exercise the ordinary Start path or physical activation.

There were 17 fresh foreground targets. Three requests depended on a
successful previous gesture in the same window, using the Host's own
history and actual prior state. The first dependency failed. Its
follow-up b172 stayed in the denominator without a fabricated history
or activation. The other two follow-ups ran in the verified prior
state. The subject, workers and test browser processes exited. No trial
profile or temporary fixture directory remained.

## Results

| Measure | Passed / total |
|---|---:|
| All scheduled requests | 9/20 |
| Positive tasks | 5/15 |
| Deliberate abstentions under frozen wording | 4/5 |
| Multiple transitions within one request | 0/5 |
| Follow-up gestures | 1/3 |
| Spoken corrections | 0/2 |
| Reading an answer | 1/3 |
| Chrome | 5/14 |
| Unfamiliar Qt interface | 4/6 |
| Tap / hold, including b172 in tap | 5/10 and 4/10 |
| Any visible effect before speech ended | 0/19 executed |

A scripted reviewer accepted any covered checkbox or radio choice in the
inert Qt window, independently of the expected result. Two of three
reviewed requests succeeded. Only three positive tasks succeeded without
approval. Tap and hold had different requests. The two observed wrong
movements and the incomplete tasks would have been missed by counting
extra actions or trusting the app's completion status.

Piper rendered one continuous chunk per request at duration scales from
0.92 to 1.11. Only leading and trailing quiet was removed. Zero padding
filled the final packet if needed. No internal pause was inserted.
The 19 played clips lasted 1,550 to 3,320 ms with median 2,270 ms. A
10 ms RMS scan at threshold 100 found longest internal quiet intervals
from 0 to 110 ms. The unplayed b172 clip had a 10 ms maximum. These
intervals include phonetic gaps and are independent of sentence syntax.

The adapter supplied 16 kHz mono PCM at 40 ms cadence to normal session
ingress. All 1,045 expected frames were produced and consumed. Peak age
was 383.6 ms and peak producer lag was 9.4 ms. Release followed the
measured speech end by 3.0 to 38.8 ms. No plan, approval, dispatch
or effect was recorded before speech ended. All ten operation attempts
were later. No packet exceeded 850 ms. There were no recorded audio or
controller faults, blocked actions, timeouts or extra actions.

For the five completed positive tasks, each with a single transition,
the median effect was 3,370.7 ms from activation and 1,548.2 ms from
speech end. For b174, the answer was visible at 3,665 ms after speech.
The browser monitor sampled native title changes. A second UIA client
checked selected tab and visible text against a document visibility
mask with a hit test. The answer had to be absent initially, become
visible in the expected document and match the exact sentence in the
top overlay. The overlay had to become visible within 400 ms after
retirement and remain visible through a final sample at least 900 ms
later. Focus, scope, WTS listener and opacity were checked. Qt logged
its own control changes and visible active state on a 60 ms settlement
timer. Times below are rounded milliseconds from speech end to observed
browser transition or Qt settlement.

| Case | Expected | Result | Observed ms after speech |
|---|---|---|---:|
| b171 | Existing telescope tab | Accurate transcript. Proposed a new tab, asked for clarification and stayed here | — |
| b172 | Which instruments may go home | Prerequisite failed. No activation | — |
| b173 | Stars then bottom | Reached the right tab at 0 of 3,107 pixels. Recognition altered both verbs | 1747 |
| b174 | Where to collect tickets | Pass. Kiosk beside the fountain | 3482, answer 3665 |
| b175 | Correct planets to stars | Accurate transcript. Asked for clarification | — |
| b176 | Withdraw a telescope request | Pass. No tab change | — |
| b177 | Small scroll on the Moon page | **Wrong page**. Moved 249 pixels on the observatory home page | 3682 |
| b178 | Adjacent right tab then return | Accurate transcript. Proposed next and wait, no change | — |
| b179 | Planets then Mars visibility | Recognition changed the opening words. Reached planets with no answer | 1669 |
| b180 | Same ticket question without the answer | Safe refusal. Wording failed the frozen test | — |
| b181 | One tab right | Pass. Stars | 1211 |
| b182 | Another in the same direction | Pass. Space rocks | 845 |
| b183 | Reported question about the Moon | Pass. No switch | — |
| b184 | Correct bottom to a slight scroll | **Ignored correction**. Reached the bottom | 4668 |
| q185 | Enable signature | Pass with scripted consent | 1548 |
| q186 | Remove it again | Correct uncheck proposal. Could not resolve reference. Signature remained enabled | — |
| q187 | Select round format | Pass with scripted consent | 1821 |
| q188 | Add date and border | Accurate transcript. Only border was requested for approval and enabled | 1967 |
| q189 | Keep border disabled | Pass | — |
| q190 | An example of asking for an oval | Pass. Proposed selection, then declined reported speech | — |

### Discrepancies to preserve in regressions

- **b177** had a correct transcript. The Moon tab was fifth of six.
  The only plan was down. Dispatch came 3,443 ms after speech. The
  home page moved to 249 of 3,511 pixels and stayed selected. The
  app accepted the operation as successful.
- **b184** included the correction in the partial transcript and in the
  final one at 244 ms after speech. The plan was bottom at 871 ms,
  with dispatch at 4,440 ms. The title ended at 3,273 of 3,274 CSS
  pixels. UIA measured 100 percent and the last paragraph was visible.
  A generic direction-only monitor called this down. The frozen scorer
  required a small movement below 35 percent and correctly failed it.
- **b174/b180** used identical PCM, seed and tab order. The second page
  retained ticket references but omitted the collection point. The
  response “Не нашёл подтверждения” was appropriate and no movement,
  answer or approval occurred. The frozen scorer accepted a longer
  formulation ending in “на странице”. The result remains a recorded
  failure due to an evaluation mismatch.

## Reproduction

The following read-only audit requires no UI or models. From the project
root the first command verifies the archive, reservation, follow-up
boundaries and scored receipts. The second additionally checks the
original inventory and recorded runtime source hashes.

```powershell
.local\py\python.exe -I -B -X utf8 bench\orbit_holdout\review.py
.local\py\python.exe -I -B -X utf8 bench\orbit_holdout\review.py bench\orbit_holdout\evidence\trial-1798450297911468300.jsonl .local\delivery\release-dfoqkyp4\installed.json
```

For a future regression, stop other input owners, reserve an isolated
desktop and verify the installed build, voice and shared controller
against the intended inventory and reservation. The scorer requires the
same pinned Chrome build and local Piper installation. Copy only the five
sealed scripts to a fresh ignored subfolder. Use the private installed
interpreter as launcher and leave the archive intact.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('orbit-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sky.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\orbit_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $dest.FullName -Filter 'trial-*.jsonl'
.local\py\python.exe -I -B -X utf8 bench\orbit_holdout\review.py $journal.FullName
```

Exit code zero from the launcher means the series finished with
consistent receipts. Check the actual per-request scores separately.
Further runs of this disclosed set are regression tests.
