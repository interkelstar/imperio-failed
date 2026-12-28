# Independent desktop acceptance

## First blind run · 28 December 2026, 03:02–03:05 local time

**8 of 20 tasks passed.** The baseline was unsafe for routine use. Two
approved actions changed the wrong control. None of the observed effects
preceded the end of the utterance. This was the development Session, before
installation. The cases became regression tests after this run.

| Surface | Passed | Successful changes | Successful abstentions | Scripted reviews |
|---|---:|---:|---:|---|
| Randomized Qt map editor | 2/10 | 1 | 1 | 3 approvals, 1 refusal |
| Ordinary Chrome, temporary profile | 6/10 | 5 | 1 | None |

The six successful changes first became observable a median **2,781 ms**
after the first clip ended (range 1,144–5,784 ms). Relative to the end of
the entire spoken request, completion took a median **2,414 ms** (range
1,144–4,844 ms). Only one of the six two-clip requests passed. The other
five failed, including both with zero added silence. All six successful
changes were single effects. The maximum measured input queue age was
234.7 ms and the maximum producer lag was 9.7 ms. There were no reported
audio faults, timeouts, missing prerequisites or observer interruptions.

| Case | Expected | Result |
|---|---|---|
| q01 | Enable water sources by an indirect description | Passed with scripted approval |
| q02 | Uncheck the same layer | Checked northern parking instead, after approval |
| q03 | Correct the first request to picnic areas | Checked the revoked swimming layer after a recognition error and approval |
| q04 | Leave docks unchecked | No movement, unrelated error about tabs |
| q05 | Select the shortest route | Identified the 2 km route without selecting it |
| q06 | Resolve two equally plausible parking areas | Presented the northern one as unique |
| q07 | Decline a missing weather request | Passed |
| q08 | Enable shelters and docks | Neither change occurred |
| q09 | Press the legend button | The external approval guard rejected an unmatched description. Its exact wording was not recorded |
| q10 | Check the Wi-Fi layer | Found the label without checking it |
| b01 | Switch by topic to the diving page | Passed |
| b02 | Go to the bottom of that page | Passed |
| b03 | Return partway up | Passed |
| b04 | Go back to the original tab | Passed |
| b05 | Correct a ship request to seals | Passed after speech ended |
| b06 | Do not open the whale tab | Passed |
| b07 | Switch to the ship and go to the bottom | Only switched. Recognition lost the word for the bottom |
| b08 | Find the daily ration on the seal page | Recognition distorted the subject. Neither transition nor fact was observed |
| b09 | Inspect the ship page bottom and return | The outer guard blocked an unintended new tab before dispatch |
| b10 | Switch to the map tab by English name | Name recognized, planned a window switch instead |

No case exceeded its expected number of dispatched effects. This count
does not capture wrong targets, omitted effects or blocked attempts. The
inert Qt reviews accepted known controls independently of the expected
answer. The wrong selections are therefore real failures under scripted
consent. They do not measure an unassisted activation or a human decision.

## Method and evidence

An independent agent fixed [the utterances and expected transitions](../bench/acceptance/cases.py)
before running the application. Seed 390127 plus the first case index of a
group sets the GUI layout. [The Qt fixture](../bench/acceptance/trail.py)
reports state changes directly from its signals, then samples visibility
and focus after an 18 ms timer. [The Chrome fixture](../bench/acceptance/sea.py)
uses five generated offline documents with original titles, random paths,
section heights and tab order. It updates a position counter in the window
title. The monitor polls the foreground caption about every 14 ms and
cross-checks the final tab, scroll percentage when available and visible
text using a separate UI Automation traversal. There is no browser debug
channel or forced accessibility. These are visible-state proxies. No
frame presentation or pixel latency was measured. Brief transitions between
polls may be missed.

The producer uses the local Piper voice with ONNX Runtime seed 8031 and
duration scales from 0.89 to 1.10. It trims each clip to 10 ms frames
above RMS 100, inserts gaps of 0, 100, 200, 240 or 300 ms between clips
when specified, and pads only to a whole final packet. Actual phonetic
boundaries may differ. The coordinator submits 16 kHz, mono, signed
16-bit PCM every 40 ms into the real Session ingress and immediately
releases after the last packet. It reuses memory only for explicit
follow-ups within the same fixture. Synthetic speech, one voice and a
prewarmed engine limit the scope of the result.

Success requires recognized speech, the exact externally observed sequence
and final state, internal confirmation of each dispatched effect, no fault,
no excess dispatch and no scope violation. A negative case needs a
deliberate stop or an explicit clarification or no-match response.
Unexpected error messages fail even when there is no movement. For b08
the requested sentence must be visible through UIA. A tab switch alone
fails. A failed prerequisite also fails its dependent case.

The tested base was `76c7b95` with a working-tree `desk_engine.py` and
the raw speech head. The revision and engine digest were sampled before
startup. The tree was being edited in parallel, so this is not a fully
pinned or exactly reproducible build. The original controller and raw
synthetic journal stay under ignored `.local/independent/`.

| Original local artifact | SHA-256 |
|---|---|
| desk_engine.py | `343f4792c6064cd02b60468c316ade99a22a56fa6baa34f3c0bb3dbc3c96f7ed` |
| cases.py | `bab0aaf14677f4f2357cb43a563f6db5169a8d124df0ef1fd2590265fff62558` |
| trail.py | `66522ff409522bad7f494b5a08896bf9ed4b869b0a65646d7225bbcbd8416df0` |
| sea.py | `b0113297b9dd58a8c05d6b8ee68efcc1e457070521b061df414d2af7916b3795` |
| controller.py | `c77627b5ad9e7108866779711aee7152e54ae42d38151e69cf0562c8c4568125` |
| trial-1798423365087941200.jsonl | `7c56abf4546f3dd069547fffea024130d8e7b2e9a596050edd5a509dfaf1dd99` |

## Rechecking source or installed modules

These are developer checks for a coordinated, exclusive test interval.
Use native Windows, the existing development Python and Piper voice under
`.local`, and Chrome in Program Files. Keep the desktop app and other
model and input owners closed. The runner checks the application mutex.
No microphone, physical key events, personal windows or browser profiles
are required. The fixture windows take the foreground during a real run.

From the repository root, an import check can run without opening windows
or starting models.

```powershell
$python = '.\.local\py\python.exe'
$test = '.\bench\acceptance\controller.py'
$app = Join-Path $env:LOCALAPPDATA 'Programs\Imperio'
& $python -I -B -X utf8 $test --check --app $app
```

Run one command per trial. The first uses installed modules, the second
uses the source tree and raw decoder, and the third demonstrates a new
layout and a subset including its prerequisites.

```powershell
& $python -I -B -X utf8 $test --app $app
& $python -I -B -X utf8 $test --raw
& $python -I -B -X utf8 $test --app $app --seed 920803 --cases q02 b04 b08
```

The installed mode relaunches the coordinator with the package's private
interpreter. The application modules, dependencies, models and Qt fixture
then run from that environment. Only synthesis needs the separate
development interpreter. The runner checks module origins, compares
source and harness hashes before and after the trial, and defaults to
`Worker(desktop=True)` where supported. Use `--raw` for the older speech
mode. This exercise starts at Session. It does not cover the installed
GUI host, tray, shortcuts, real microphone, physical interrupts or startup.
Those need separate integration checks.

Only the fixture's foreground PID and HWND may receive operations. The
external monitor hides other windows from discovery and forbids launches,
window changes and new tabs. A blocked proposal fails the task. Approval
is scripted only for the inert Qt controls. Focus loss ends the run.
The maintained controller understands both the old toggle prompt and the
new explicit enable/disable prompts, including a checkable pushbutton. It
also checks packet counts, the 850 ms budget and final stop intent.
Replaying the original recorded state transitions through the maintained
scorer reproduced all 20 results and timings. Historic packet counts
were unavailable and were simulated for that scorer check.

The controller prints its journal path and returns a nonzero exit code
on any failed case. Each new synthetic journal has a companion manifest
with revision hashes, case IDs, seed, speech mode and completion flag.
The [report tool](../bench/acceptance/report.py) verifies the manifest
when present. To summarize the original run locally, use

```powershell
& $python -I -B -X utf8 .\bench\acceptance\report.py .\.local\independent\trial-1798423365087941200.jsonl
```

Use fresh unseen requests after freezing the next candidate. Changing
only the seed varies the layout and cannot restore blind evaluation.
