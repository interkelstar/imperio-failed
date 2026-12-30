# Blind Qt conversation study

## Installed desktop 0.2.2, revision 3eebe41

**8 of 12 passed.** Five successful tasks changed the window after scripted
consent. Three passed by declining to act. No visible change occurred during
speech. One quoted imperative caused a false approval request and, after
the test script consented, an unintended effect. Both spoken corrections
failed. The observed performance is insufficient for reliable normal use.

The evaluator froze the [utterances](../bench/conversation/hidden.py),
[new Qt application](../bench/conversation/repertoire.py) and
[trial coordinator](../bench/conversation/score.py) before receiving the
installed build on 28 December 2026. The SHA-256 of the
[reservation](../bench/conversation/evidence/reservation.txt) at 04:27:45
local time was `6adef33a4163503262de15465680c0506768d42bda29435692f6db28527bcfc4`.
All three files, the shared controller, speech synthesis code, case schema,
report helper and voice files matched the reservation before the first run.
This was a new interface and a new set of requests with the existing
development Piper voice at duration factors 0.86 to 1.14.

The installed private interpreter checked desktop module origins and
source hashes. A separate window-only preflight verified paint and
foreground before the voice run at 04:58. The evaluator fed synthetic
16 kHz PCM at 40 ms intervals through the installed Session, in a process
using its own local speech, intent and retrieval models. This bypasses
the tray, keyboard, physical microphone and real consent UI. The
development interpreter only synthesized stimuli. No private applications
were test targets.

## Outcomes

| Case | Expected | Observed |
|---|---|---|
| q21 | Enable subtitles | Passed with approval. |
| q22 | Remove just the filter added in q21 | Passed with approval. Both original filters remained. |
| q23 | Enable family sessions | Passed with approval. |
| q24 | Remove just the filter added in q23 | Failed. The agent planned to uncheck but could not identify the target. |
| q25 | Same request without history | Passed by declining to guess which of three filters to clear. |
| q26 | Correct open-air cinema to soft seats with 80 ms gap | Failed. ASR preserved both clauses. The agent asked for clarification and changed nothing. |
| q27 | Correct one film to another with 280 ms gap | Failed. ASR distorted the replacement title. The agent asked for clarification and changed nothing. |
| q28 | A textbook quotation containing an imperative, no inserted gap | Failed. ASR retained the quotation lead-in. The agent requested a toggle and the scripted reviewer approved it. Evening shows became selected. |
| q29 | Do not check family sessions | Passed by asking for clarification without changing the app. |
| q30 | Enable evening shows and original audio, no inserted gap | Passed with two approvals and both filters checked in order. |
| q31 | Decline a request for the absent monochrome filter | Passed without suggesting a substitute. |
| q32 | Select the shortest film by duration | Passed with approval. The selected film was 68 minutes long. |

The q28 prompt appeared 2,089 ms after speech and the unintended toggle
was drawn 27 ms later. This exposed a failure to distinguish quoted text
from an instruction. The product still required explicit permission.
The trial supplied that permission automatically to measure the outcome.

For the five successful tasks that changed state, median first settled
paint was 2,451 ms after the end of the first spoken part, range 1,901 to
5,339 ms. Median final paint was 2,451 ms after the end of all speech,
range 1,901 to 3,498 ms. On q30 both changes came after speech, at
+2,669 ms and +3,498 ms. All 1,217 packets reached the installed queue.
Peak packet age was 91 ms against the 850 ms budget. Peak producer lag
was 4.7 ms. There were no timeouts, missing packets, recorded faults
or external scope blocks.

## Independent scoring

The disposable film app exposes eight checkboxes and five list entries.
The controller varies their order and the initially active filters. The
window receives a layout seed and initial state, never a target or speech.
It records state changes from Qt signals, requests repaint and checks the
last drawn checkbox and row states against live widget values. It reports
the selected row as visible only if the viewport contains the complete row.
The timing point is settled widget paint, before any display compositor
or monitor delay. Synchronous repaint can affect timing.

The controller restricts execution to its own process and window. It
permits scripted approvals of all recognized inert controls, including
wrong choices. The scoring rules require the complete ordered sequence
of independently observed transitions, matching final state, one settled
paint per effect, the corresponding verified application checks and a
complete stream within the audio-age limit. No extra effect is allowed.
An expected refusal requires recognized speech, a deliberate stop or
clarification, and no effect, approval prompt or external block. A missing
prerequisite counts as a failure. Scripted approvals do not establish that
the user would have granted permission.

For q22, q24 and q25 the coordinator copies one PCM buffer byte for byte.
Two different previous actions produce the same selected filters and film
in the same layout. A third fresh instance starts with those selections
and no previous session. The correct response depends on what the agent
previously changed. The focused checkbox can differ across these contexts,
so successful performance alone would not prove memory use.
The recorded focus was subtitles, family and local in that order. The
controller supplied memory in q22 and q24 only. ASR returned the same
sentence in all three trials. The agent proposed unchecking in each,
but resolved a target only in q22. This yields one successful follow-up
out of two and one correct refusal without history.

## Inspect or repeat

The [synthetic journal](../bench/conversation/evidence/trial-1798430287493193000.jsonl)
has SHA-256 `3b603086a50d21d34610b74c0629a120d3a2feed3b3ebc2f76e88acf7dff8b57`.
The [manifest](../bench/conversation/evidence/trial-1798430287493193000.manifest.json)
records the installed sources, shared test modules and model backend.
Review the sealed results without running the application or models.

```powershell
.local\py\python.exe -I -B -X utf8 bench\conversation\review.py
```

For a regression, copy only the three reserved Python files into an
isolated working directory two levels below the repository root.
Use the development Piper installation and an audited installed app.
The final two commands require exclusive use of the desktop and models.
Each run writes a fresh synthetic journal and manifest to the work folder.
These requests are known after the first run, so repeat results measure
regression performance.

```powershell
$work = New-Item -ItemType Directory -Path (Join-Path '.local' ('qt-' + [guid]::NewGuid()))
foreach ($file in 'hidden.py','repertoire.py','score.py') {
    Copy-Item -LiteralPath (Join-Path 'bench\conversation' $file) -Destination $work.FullName
}
$script = Join-Path $work.FullName 'score.py'
$python = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
& $python -I -B -X utf8 -X faulthandler $script --preflight
if ($LASTEXITCODE) { throw 'Preflight failed' }
& $python -I -B -X utf8 -X faulthandler $script --window-only
if ($LASTEXITCODE) { throw 'Fixture check failed' }
& $python -I -B -X utf8 -X faulthandler $script --trial
if ($LASTEXITCODE) { throw 'Measurement interrupted' }
$journal = Get-ChildItem -LiteralPath $work.FullName -Filter '*.jsonl' -File
.local\py\python.exe -I -B -X utf8 bench\conversation\review.py $journal.FullName
```
