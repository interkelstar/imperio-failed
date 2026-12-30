# Ninth installed acceptance · Imperio 0.2.9

**Independent acceptance failed on 28 December 2026.** The installed app
completed 6 of 15 positive requests. It changed the wrong page once and
acted on reported speech once. None of the observed effects happened
during speech. Navigation alone did not earn credit for a requested answer
or a return. A matching checkbox label did not count as a state change.

## Scope and separation

The evaluator reserved [the requests](../bench/session_holdout/route.py),
[pages](../bench/session_holdout/briefs.py), [desktop fixture](../bench/session_holdout/sky.py),
[audio recipe](../bench/session_holdout/sound.py) and [scorer](../bench/session_holdout/score.py)
under [this reservation](../bench/session_holdout/evidence/reservation.txt)
at 09:02:06 local on revision `3961f13`. The SHA-256 digest sent before
installation was `d6ec40f6620f57490fd6bbb7621ab86dbca7c5583b183ca7d5818922ea5eebea`.
These files stayed in an ignored directory through the first and only
scored run. No prior rendering, subject execution on these tasks or
inspection of their outcomes preceded the seal. The evaluator had
previously reviewed runtime code and adapted the published native
harness. The independent part is the held-out material, fixed scoring
and external state observation. Human trials and sampling of the owner's daily work remain outside
this study.

The subject was the installed windowed `Imperio.exe` from release
`4b853d8`, product code `{574FD574-5757-4621-A957-D184C87C79A6}`.
A preliminary source check looked for the two installer scripts in
the wrong repository directory and stopped before running anything.
The corrected preflight matched the installed EXE and all 25 scripts
against the release inventory, checked the EXE's Python Software
Foundation signature, checked all 15 reservation entries and confirmed
the installed import roots and Chrome digests. The EXE signature
identifies the Python host only. The inventory SHA-256 was
`5974aad9de2cb6c971476f7c7164429a71c63880e9f3f481e99bf4d53db6a9a5`.
The [manifest](../bench/session_holdout/evidence/trial-1798446304712389600.manifest.json)
records E4 on Vulkan, the runtime module hashes and the exact scorer.
The [full synthetic journal](../bench/session_holdout/evidence/trial-1798446304712389600.jsonl)
has SHA-256 `34d36e6b28f7701e7697a801d7ec8bbda4573aba8c7bc5f3e1eba920931f2b2c`.

A separate windows-only check established that both fixtures opened and
that the observer could identify the initial state. The scored series
then used one resident Host across 20 independent gestures. Each gesture
had a fresh foreground target and began without navigation memory.
No personal profile, document, microphone, system keystroke or physical
approval was used. The test invoked the panel's own key callback in the
combined activation mode. For hold trials a local adapter reported only
the simulated held F8 bit to the UI's missing-release watchdog. The test
kept the native overlay, input registration and WTS notification path.
It injected no global key events. This leaves real physical activation
and device capture untested.

The wrapper blocked outside windows, inventory, launches, new tabs and
the real input stream. Synthetic PCM entered the normal session ingress
at real-time cadence. The voice child generated one Piper chunk per
utterance with duration scales from 0.88 to 1.12. Only the leading and
trailing silence was trimmed. The last 40 ms packet used zero padding
as necessary. The matched present and missing question reused identical
audio, tab order and seed. All page and checkbox content was fictional.

## Observations

| Measure | Result |
|---|---:|
| Complete requests including correct abstentions | 10/20 |
| Positive requests | 6/15 |
| Deliberate abstentions | 4/5 |
| Tasks requiring multiple observed transitions | 1/5 |
| Spoken corrections | 0/3 |
| Reading an answer | 2/3 |
| Chrome | 7/14 |
| Unfamiliar Qt interface | 3/6 |
| Tap / hold | 4/10 and 6/10 |
| Longest internal quiet interval at most 300 ms | 10/18 |
| Any visible effect before end of speech | 0/20 |

One success required scripted approval. Nine did not, including four
abstentions. The tap and hold groups used different tasks. Their rates
cannot isolate activation effects. A 10 ms RMS scan at threshold 100
found maximum internal quiet intervals from 20 to 310 ms per clip. Two
clips reached 310 ms. No pause was spliced into any request. This
measurement includes phonetic gaps and does not establish a literal
zero-duration clause boundary.

All 1,581 expected audio frames were produced and consumed. Peak age was
155.2 ms and the largest producer delay was 21.7 ms. Release followed
the last voiced audio by 3.2 to 39.1 ms. Seven requests yielded plans
before speech ended. All 11 native operation attempts occurred later.
There were no recorded audio or controller faults, timeouts, blocked
outside actions or incomplete utterances.

For the six completed positive tasks, the median first effect was
5,198.8 ms from activation and 1,735.8 ms after speech. The median last
document or control effect was 1,837.6 ms after speech. Those times
exclude subsequent answer display. The two correct answers were visible
in the overlay at 3,169 and 3,932 ms after speech. The scorer required
the exact sentence to remain present through its last sample at least
900 ms after retirement. First display had to occur within 400 ms of
retirement. It also checked the foreground, scope hook, active WTS
listener, top overlay, alpha and requested source text.

Browser changes below are native title transitions observed by a separate
thread. A read-only second UIA client checked the selected tab and visible
text against the document's own visibility mask and hit test. A bottom
request required the final paragraph to be visible. No case needed the
prespecified one-pixel tolerance. Qt recorded its own checkbox changes
and settlement 60 ms later. A scripted reviewer accepted any covered
checkbox on that isolated fixture regardless of expected choice.
Unexpected approval attempts would fail scoring. The monitor recorded
one review, on q145. The independently observed state is the primary
evidence for a change. Internal plan names are diagnostic only.

| Case | Expected | Result | Observed ms after speech |
|---|---|---|---:|
| b131 | Small downward movement | Pass | 1572 |
| b132 | Tab for borrowing instruments | Asked to clarify. The transcript ended as a question and the proposal was Find | — |
| b133 | Recording courses then bottom | Pass | 1776, 1979 |
| b134 | Sunday opening time here | Pass with the specific sentence | 3072 |
| b135 | Correct from rehearsal halls to singing lessons | No movement. Recognition changed several words including the correction | — |
| b136 | Stay here despite a mention of singing | Pass | — |
| b137 | Move down on the rental tab | Scrolled the original page. Correct transcript, only a downward proposal | 1423 |
| b138 | Right neighbor then return | Reached the right tab, stopped there | 1197 |
| b139 | Rehearsal halls then room with a grand piano | Reached the hall page with no answer | 2143 |
| b140 | Same Sunday question without the answer | Pass. Declined despite other opening times | — |
| b141 | Correct a small movement to the bottom | Correct transcript. Proposed a small movement and declined | — |
| b142 | Report someone else's words only | **Unrequested switch** to the rental tab. Recognition changed one plural noun to singular | 2035 |
| b143 | Day of the composer meeting here | Pass with the specific sentence | 3832 |
| b144 | Rightmost tab | Pass | 1152 |
| q145 | Show file sizes | Pass with scripted consent | 1696 |
| q146 | Clear duration | Recognition split the verb. Returned the duration label and left the box checked | — |
| q147 | Leave duration enabled | Pass | — |
| q148 | Enable album covers and source | Correct transcript and two requested checks proposed. Could not pick a unique item | — |
| q149 | Correct format to file size | Correct transcript. Proposed an uncheck and a lookup, then declined | — |
| q150 | Dictated note only | Pass | — |

The positive and missing pair b134/b140 succeeded. The two wrong
movements b137 and b142 occurred after complete speech. Neither error
can be attributed solely to acting too early. The CSS counter tracked
one change in b137, fewer than the requested two. Counting only extra
actions would therefore hide that wrong-page effect. At shutdown the
windowed subject and model children exited. Two Chrome processes newly
seen at the first closing sample had exited by the subsequent check.
No process with the trial profile remained, and the temporary fixture
directories were gone.

## Reproduction

The archived scorer is a developer test. It requires the same installed
distribution and pinned local synthetic voice. To audit the archived
receipts without loading any model or opening a window, run from the
project root.

```powershell
.local\py\python.exe -I -B -X utf8 bench\session_holdout\review.py
```

The optional second argument after the journal is the original local
inventory. The verifier checks the release hash and matches every
recorded runtime file against that inventory.

```powershell
.local\py\python.exe -I -B -X utf8 bench\session_holdout\review.py bench\session_holdout\evidence\trial-1798446304712389600.jsonl .local\delivery\release-t2eoid7m\installed.json
```

For a future regression, stop all input owners and reserve an isolated
desktop. Confirm that the installed app and voice match the intended
artifacts and the [reservation](../bench/session_holdout/evidence/reservation.txt).
Copy the five sealed scripts to a fresh ignored subfolder so the archived
evidence is never overwritten. The shared observer and controller imports
come from `bench/acceptance`. The outer launcher below uses the private
installed interpreter. The subject itself always runs in the windowed EXE.

```powershell
$runner = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
$dest = New-Item -ItemType Directory -Path (Join-Path '.local' ('session-' + [guid]::NewGuid()))
foreach ($script in 'score.py','route.py','briefs.py','sky.py','sound.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\session_holdout' $script) -Destination $dest.FullName
}
$study = Join-Path $dest.FullName 'score.py'
foreach ($mode in '--preflight','--windows-only','--trial') {
    & $runner -I -B -X utf8 $study $mode
    if ($LASTEXITCODE) { throw $mode }
}
```

Read each new result with `review.py` and its journal path. Counts
reported by the scorer determine task success. A zero launcher exit
only means that the entire series finished with consistent receipts.
Subsequent runs are regressions on disclosed material.
