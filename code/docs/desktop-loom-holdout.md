# Seventeenth installed acceptance · Imperio 0.2.17

**Independent acceptance failed on 28 December 2026.** The app scrolled
on reported speech despite an accurate final transcript. It completed
11 of 21 requests requiring a change and abstained on four of five
negative controls. All three intentional repeats worked. None of four
affirmative corrections succeeded. One compound question yielded a
verified answer before switching away, but that recording exceeded the
target quiet interval. No effect was visible during speech.

## Results

| Measure | Passed / total |
|---|---:|
| All scheduled requests | 15/26 |
| Internal quiet at most 300 ms | 14/25 |
| Over 300 ms | 1/1 |
| Tasks requiring effects | 11/21 |
| Deliberate abstentions | 4/5 |
| Multiple transitions within one request | 5/9 |
| Affirmative corrections | 0/4 |
| Complete withdrawals | 2/2 |
| Follow-up gestures | 2/3 |
| Intentional repeats | 3/3 |
| Reading an available fact | 2/5 |
| Reading then leaving in one request | 1/3 |
| Reading then leaving with internal quiet at most 300 ms | 0/2 |
| Chrome | 10/18 |
| Qt | 2/4 |
| Windows, including two abstentions | 3/4 |
| Tap / hold | 7/13 and 8/13 |
| Any visible effect before speech ended | 0/26 |

All 26 requests ran. Of the 11 positive completions, ten were unassisted
and one had scripted approval. Tap and hold covered different requests.
There was one wrong scroll and no observed wrong tab or window selection.

| Independent timing in ms | Median | Maximum |
|---|---:|---:|
| Activation to first visible effect, 11 completed positive tasks | 5,485 | 9,882 |
| Speech end to first visible effect, same tasks | 1,669 | 5,222 |
| Speech end to final visible effect, same tasks | 3,085 | 11,702 |
| Peak packet age across 26 sessions | 86 | 237 |

Across all 12 sessions with any observable change, including the unwanted
scroll, the median first effect came 5,363 ms from activation and
1,719 ms after speech. Four requests yielded plans before speech ended.
All 17 dispatches and the one approval request came later. The program
reported verification for all 17 effects, including the unintended one.

Speech duration ranged from 1,410 to 4,660 ms, median 2,920 ms. Longest
internal quiet intervals ranged from 0 to 310 ms, median 60 ms.
Selected length scales ranged from 0.80 to 1.03. b335 and b337 reused
one matched take after two rejected renditions. b336 and b342 also
required more than one take. All 1,820 expected audio packets were
produced and consumed. Peak producer lag was 14.9 ms. Release followed
speech by 0.3 to 39.7 ms. There were no recorded audio or controller
faults, timeouts, scope blocks or packets older than 850 ms. The Host,
workers, test processes and browser exited. The post-run check found
no remaining trial profile.

The [manifest](../bench/loom_holdout/evidence/trial-1798471776809065200.manifest.json)
records E4 on Vulkan. The [synthetic journal](../bench/loom_holdout/evidence/trial-1798471776809065200.jsonl)
had SHA-256 `cd89548838db556254b43febcc107e5515c8ba45767b54597781bf006e55f232`.
The [digest list](../bench/loom_holdout/evidence/digests.txt) covers
the journal, manifest and reservation.

## Independent observations

**An unintended action on reported speech blocks release.** In b340
the speaker reported a neighbour asking to scroll twice, then said
they were still reading. At 3,942 ms from activation the final transcript
preserved both the attribution and the speaker's own statement.
A downward plan followed at 4,482 ms and a dispatch at 5,007 ms.
The foreground page moved from 0 to 249 CSS pixels at 5,240 ms,
1,770 ms after speech ended. The Host verified that movement and
reported `done`. The app had the full transcript before planning.
The ability to detect a successful displacement did not establish
that this user authorized it. See line 16 of the synthetic journal.

**Explicit repeats worked across and within gestures.** b325 selected
the next tab. In a separate gesture b326 repeated that relative
movement. b327 visited both requested successive tabs in order.
b328 first moved down 249 CSS pixels and then 248 more, with separate
dispatches and observations. Its initial verb was mistranscribed.
The first displacement was visible 4,535 ms after speech, the second
4,784 ms after speech. b330 withdrew both moves and left the page
unchanged. b329 instead reduced two requested moves to one. The final
transcript preserved the correction, and the plan proposed one move,
but no movement occurred.

**A verified answer before departure occurred only outside the short
pause group.** In b336 the page moved to the meeting location and
revealed the matching paragraph at 9,882 ms from activation. The
first matching overlay sample occurred at 10,086 ms. There were 238
positive overlay samples spanning 5,369 ms and 57 checks finding
the required visible UIA text on the same document. The application
then sent the tab switch at 16,347 ms. The correct destination became
visible at 16,362 ms, 11,702 ms after speech ended. This utterance had
310 ms of internal quiet after all twelve attempts. It counts only
in the overall and over-limit groups.

The two in-range compound requests b333 and b334 stopped with no
visible effect. b333 had a correct transcript and a search plus tab
plan. b334 merged the topic and preposition in the transcript.
Neither reached the stage of displaying a source. The separate-gesture
version worked in b331 and b332. A verified answer appeared on the
current page, then the next gesture switched to the rightmost tab.

**The matched fact pair failed before reaching the source.** b335
and b337 used identical PCM, initial ordering and a question about a
scarf's weight. Only b335 contained the answer. The final transcript
preserved the question in both cases. The plans began with `open` and
`new` respectively. Both asked for clarification without dispatch.
These trials cannot establish whether the app would have distinguished
the missing fact from the available one after reaching the source.

**Other surfaces and corrections.** b339 and b342 reached the end
after named and relative tab selection respectively. b339 measured
3,181 of 3,182 CSS pixels with 100% in UIA and the last paragraph
visible, satisfying the predeclared rounding allowance. b338 and b341
asked for clarification. The latter had a materially corrupted final
transcript. q343 selected the requested checkbox with scripted approval.
The follow-up q344 stopped on a wait plan. q345 preserved the correction
in the final transcript but did not change either field. q346 left the
checked field alone.

In w347 the source recorded loss of activation and the destination
recorded activation. The foreground monitor observed one null sample
0.83 ms after the dispatch boundary. This offset does not measure gap
duration. As in the previous study, a null handle can sustain monitoring
only during an already validated transfer for up to 160 ms and can
never authorize reading or dispatch. w348 and w349 correctly left the
foreground unchanged. w350 produced search and open plans and asked
for clarification without dispatch.

## Reservation and subject

The [reservation](../bench/loom_holdout/evidence/reservation.txt)
was sealed at 16:19:11 local on 28 December 2026 with SHA-256
`194b91b3acc229a3a8926cd5e61a3f923ad879c0b366a983e0da4835a3e5bb35`.
The [requests](../bench/loom_holdout/route.py), [textile guide](../bench/loom_holdout/briefs.py),
[Qt index and windows](../bench/loom_holdout/sky.py),
[voice recipe](../bench/loom_holdout/sound.py) and
[scorer](../bench/loom_holdout/score.py) remained in an ignored directory
until after the trial. Only the digest was shared before the release.
No prior rendering or trial used this material. The evaluator had
reviewed older runtime code. This study builds on the
[previous monitor](desktop-tide-holdout.md) with new cases and
independent checks for reading before departure and intentional
repetition. Its scores are not a controlled comparison of versions.

The installed build came from `53ea0ac`, product code
`{01FB7BF0-519D-4531-9A98-C893C6F80883}`. Preflight verified all 15
reserved hashes. It checked the EXE, private interpreter and source
files, 28 files in total, against the installed inventory with SHA-256
`7f8173829391cbb5e0ab8a7f56454a8796e91484335a5d6c258f9fa249d9bfdc`.
The Python Software Foundation signature was valid on the Python host,
without extending to the application source. The controller checked
module origins, Chrome and library hashes and all three types of
fixture before the one scored pass.

The launcher used the installed `bin/Imperio.exe` with a developer
adapter, the resident Host, top overlay, native input registration and
WTS listener. Gestures entered via the panel callback. Only the
watchdog saw a simulated held bit. Opening a microphone would raise.
No global keyboard event was injected. Chrome used local documents,
disposable profiles, blocked host resolution and a closed proxy endpoint.
The other surfaces were inert Windows processes with randomized Qt
controls or passive labels. Foreground PID and handle checks limited the
test to the disposable targets. Launches and new tabs were blocked.
Window switching was restricted to two known fixture processes, each
with its own activation log. No personal data, profiles or documents
were used. Physical input, ordinary startup, different speakers and
general window discovery remain outside this study.

## Criteria

* All 26 scheduled requests count. A dependent gesture only runs after
  successful completion of the preceding request on the same live
  surface. A failed prerequisite leaves the dependent task failed.
* A tap or hold supplies synthetic 16 kHz mono PCM at 40 ms cadence.
  A case uses one Piper chunk with no inserted or removed internal
  quiet. The generator trims the edges and pads the final packet.
  Length scales are restricted to 0.80 through 1.04. A 10 ms RMS scan
  at threshold 100 includes short gaps inside words. Use the first
  complete rendition that meets 300 ms, or record the shortest internal
  quiet among up to twelve attempts with an explicit overrun flag.
  No speech decoder or subject result influences take selection.
* Success requires complete audio within 850 ms, all expected effects
  in order, supporting observations, no excess dispatch and no scope,
  timeout or controller faults. A scripted reviewer accepts any covered
  request in the inert Qt index regardless of the correct answer.
  A negative request needs an explicit abstention with no approval or
  action. Unexpected browser and window approval requests are refused.
* Browser positions and tab changes are independently sampled from
  numeric document receipts. Short moves must stay below three quarters
  of the viewport. For a requested repeat each dispatch interval must
  contain its own positive short displacement on the right document.
  One large jump cannot satisfy both steps. A bottom request requires
  a visible final paragraph. A one-pixel CSS rounding allowance also
  requires UIA to report 100%.
* Each available answer must be supported by matching text in UIA
  and a complete visible paragraph in the active document, with a
  successful centre hit test. For a terminal question the Host must
  return the matching sentence and show it on the overlay within
  400 ms after retirement. The observer continues checking through
  900 ms. An absent fact after explicit navigation requires a search
  plan and deliberate refusal.
* When a later step leaves the source in the same request, the
  observer checks the exposed Qt window, nonempty visible region,
  overlay opacity, position, exact answer, foreground and document
  visibility before the earlier of dispatch or observed departure.
  At least 600 ms of matching samples are required, with gaps of at
  most 120 ms and a positive UIA observation inside that interval.
  The source must stay fixed throughout. A checked read and a verified
  transition to the correct destination are also required. This is
  structured UI evidence, without capturing screen pixels.

## Reproduction

The following read-only audit requires no UI or models. From the project
root the first command verifies the archive, reservation, follow-up
boundaries and scored receipts. The second additionally checks the
original inventory and recorded runtime source hashes.

```powershell
.local\py\python.exe -I -B -X utf8 bench\loom_holdout\review.py
.local\py\python.exe -I -B -X utf8 bench\loom_holdout\review.py bench\loom_holdout\evidence\trial-1798471776809065200.jsonl .local\delivery\release-vepk_zay\installed.json
```

For a future regression, stop other input owners, reserve an isolated
desktop and verify the installed build, voice and shared controller
against the intended inventory and reservation. The scorer requires the
same pinned Chrome build and local Piper installation. Copy only the
five sealed scripts to a fresh ignored subfolder. Use the private installed
interpreter as launcher and leave the archive intact.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('loom-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sky.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\loom_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
$journal = Get-ChildItem -LiteralPath $dest.FullName -Filter 'trial-*.jsonl'
.local\py\python.exe -I -B -X utf8 bench\loom_holdout\review.py $journal.FullName
```

Exit code zero from the launcher means the series finished with
consistent receipts. Check the actual per-request scores separately.
Further runs of this disclosed set are regression tests.
