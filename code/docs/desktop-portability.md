# Blind transfer to a second browser

## Installed 0.2.1, commit 729f102, 28 December 2026

**6 of 10 requests passed.** The installed application completed three tasks
with a visible change, correctly declined three others, failed three and never
reached a dependent follow-up. No successful operation occurred during speech.
The result does not establish fluid conversation or reliable transfer.

The evaluator reserved [the requests](../bench/portability/requests_blind.py)
and [six local documents](../bench/portability/pages.py) at 03:37 local time,
before the new candidate. Their SHA-256 values match those recorded before the
first test. No phrase was supplied to runtime authors before the freeze.
The first speech run at 04:18 used the installed interpreter and its own
desktop Session, ASR, retrieval and E4B Vulkan engine. The tray, physical keys,
microphone and owner voice were outside this test. The developer's separate
Piper process produced PCM for the installed capture queue. Nine utterances
reached the application. Each delivered every 40 ms packet. Maximum packet
age was 342 ms, below the 850 ms budget. Maximum producer lag was 65 ms.
There were no recorded external vetoes, extra operations, timeouts, scripted
approvals or audio faults.

| Case | Expected result | Observed |
|---|---|---|
| b11 | Paraphrased request for piano repairs | Failed. ASR changed the opening verb into an adverb. The plan was page search and the agent declined. |
| b12 | Continue to the bottom of the newly selected page | Not run. The b11 prerequisite failed. Counts against the total. |
| b13 | Leave the clarinet tab untouched under negation | Passed by asking for clarification without dispatch. |
| b14 | Decline a rental request matching two tabs | Passed. Neither instrument was selected. |
| b15 | Correct clarinet to choir with a 130 ms break | Failed. Final speech contained both clauses. The agent asked for clarification and changed nothing. |
| b16 | Show the instrument pickup deadline on this page | Passed. The returned sentence said 19:00 and the matching paragraph was visible. |
| b17 | Decline the same audio when the deadline is absent | Passed. No reveal or substitute time. |
| b18 | Select violin rental and show how many days, 300 ms break | Failed. The tab changed, then the agent reported a changed window. The fourteen-day fact remained off screen. |
| b19 | Change to choir rehearsals and show the bottom, 0 ms inserted | Passed. Both changes occurred after speech. |
| b20 | Select cello by a different word for rental | Passed despite a misspelling in ASR. |

Across the three successful changes, the first visible transition was 2,325
to 5,382 ms after the end of the first spoken part, with a median of 4,663 ms.
The final transition was 2,325 to 4,663 ms after all speech, median 3,234 ms.
In b19, the tab changed 3,032 ms after all speech and the page reached the
bottom 202 ms later. The partial result in b18 is excluded from success timings.
These are changes in independently observed window titles, not frame timings.

## Independent checks

The [controller](../bench/portability/score.py) uses the existing
[external guard and clocks](../bench/acceptance/controller.py). It denies
window changes, application launches and operations outside the disposable
browser. Each independent trial starts a fresh profile and shuffles tab order
and document structure from seed 667481. The paired b16 and b17 use the same
seed and identical PCM. Only the answer sentence is replaced by a statement
about a receipt. Test pages never receive the task or the expected route.
The browser runs without a debugging interface. UI Automation checks the
selected tab and visible fact. Each document separately reports scroll
position and fully visible paragraphs in its title using bounds and a
centre-point hit test. Both observations are required to credit a fact.
Title polling may miss short transient changes, so dispatch counts and
application postconditions are checked as well.

The [synthetic journal](../bench/portability/evidence/trial-1798427937875655700.jsonl)
and [manifest](../bench/portability/evidence/trial-1798427937875655700.manifest.json)
include request, PCM, harness and installed-source digests. The journal stores
only synthetic trials. Its SHA-256 is
`a52a8f07262cabd2c96a1a02b235f65180a9f18f9d58b4edfb39a0176478638e`.
Check integrity and summarize it offline without starting the application.

```powershell
.local\py\python.exe -I -B -X utf8 bench\portability\review.py
```

## Browser and reproducibility

The [official Brave 1.101.68 release](https://github.com/brave/brave-browser/releases/tag/v1.101.68)
provided the Windows x64 ZIP. Its SHA-256 matched the release metadata.
Authenticode checks passed for the executable and Chromium DLL. It was
extracted under `.local/portability/portable` without installation. This
tests a distinct browser using Chromium. It provides no evidence about Gecko.
The separately verified Firefox distribution was left unlaunched due to
its [launcher registry writes](https://github.com/mozilla-firefox/firefox/blob/FIREFOX_162_0_RELEASE/toolkit/xre/LauncherRegistryInfo.cpp).

| File | SHA-256 |
|---|---|
| brave-v1.101.68-win32-x64.zip | `3b0d195a71f5264e5bd22195adc22cd7d97ec1189b217d6e9c1a7b1dab6db891` |
| portable/brave.exe | `eab5638920189751a6900b1d255304efe1b30af6a5fe046a22ebbae93d83d914` |
| portable/159.1.101.68/chrome.dll | `f1dc1e2d91ee105fd9c7e424c5492fc74bc01df5a7efab00cdb1e29eb4d3a237` |

The initial browser-only check found all six tabs. Profile cleanup raced a
locked Brave cache journal, leaving a temporary synthetic directory under
`.local/portability`. A bounded cleanup retry was added before the first
speech trial. No fixture, score or runtime changed. The repeated check and
all voice-run profiles then cleaned up successfully.

For a future regression, use the same verified portable browser, development
Piper and installed product. Place only the three frozen Python files below
beside the portable directory. The working folder is disposable and must
contain no other Python modules. Use an exclusive desktop test interval for
the final two commands with all other input owners closed. Abort on a failed
check. Once published in this repository the cases are regression data.

```powershell
$root = '.local\portability'
$python = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
foreach ($name in 'score.py','pages.py','requests_blind.py') {
    $src = Join-Path 'bench\portability' $name
    $dst = Join-Path $root $name
    if (-not (Test-Path -LiteralPath $dst)) { Copy-Item -LiteralPath $src -Destination $dst }
    if ((Get-FileHash $src).Hash -ne (Get-FileHash $dst).Hash) { throw "Different $name" }
}
& $python -I -B -X utf8 -X faulthandler .local\portability\score.py --preflight
if ($LASTEXITCODE) { throw 'Preflight failed' }
& $python -I -B -X utf8 -X faulthandler .local\portability\score.py --browser-only
if ($LASTEXITCODE) { throw 'Browser check failed' }
& $python -I -B -X utf8 -X faulthandler .local\portability\score.py --trial
```

A clean exit means the measurement completed. The manifest's `passed` field
reports whether all requests passed. Supply the new journal path to
`review.py` to inspect the outcome.
