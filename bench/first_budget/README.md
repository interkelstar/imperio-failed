# First movement on all published Compass revisions

**Do not train or dispatch a new proposer on the 340 ms assumption.**
With the initial request present in both readings, even a perfect new
proposer leaves **0/24 whole and 1/24 split** opportunities for two
serial speech checks and 150 ms for UIA. The one hit is a scroll (split
19, publications 8 and 9). It has no measured source validation. No
positional tab survives. Any gain requires cheaper checks on actual
growing texts or different timing evidence. These are service budgets
on the old [Compass clocks](../compass/results.md), without actuation.

## What is counted

Run the [recount](ceiling.py) in native PowerShell from the repository root.
Both commands below are inert. They require the published synthetic
journal. They do not import the desktop or any model.

```powershell
& .local/py/python.exe -I -B -S -X utf8 bench/first_budget/ceiling.py
& .local/py/python.exe -I -B -S -X utf8 bench/first_budget/measure.py --check
```

The script pins the journal, released labels and prior comparison.
Journal `.local/parallel-1798517685299075200.jsonl` SHA-256
`077bf6565c71cfcf4a21b9a23f4f8adce02fea0036f81437ec66d8979f450a6d`.
All 80 streams were complete with 7,237 frames and packet age below
850 ms. Of 1,196 publications, 1,081 preceded release and waveform end
without a seal. Four had epoch −1. Of 1,077 observed by the previous
CPU worker, 836 were clean and timely, 240 were blocked and one late.
Retain the recorded validity and veto flags. Drop any dependence on
the old movement, confidence, jobs starting or a successful plan.

* **Any** enumerates every earlier and later pair within unbroken literal
  growth, with no missing, late or blocked observations, consecutive
  revisions and the same valid epoch throughout. The earlier reading
  has at least five characters. The later one adds whitespace as in
  Session.extension. For split audio the later publication must reach
  the marked first-part end. Whole speech has no acoustic annotation.
  These permissive windows include incomplete commands. They bound
  available time under these restrictions, without proving intent.
* **Second** additionally requires the entire annotated opening in
  the later transcript, using case-folded alphanumeric words. The
  earlier witness may still be a fragment. **Both** requires that same
  opening from the start of both publications, with both at or after
  the split boundary. This is a conservative proxy for sufficient
  evidence. ASR paraphrases and imperfect yet intelligible transcriptions
  can fail it. A match can still be followed by a correction.
* **Adjacent** restricts Any to consecutive publications where the
  normalized earlier words are followed by a space and more text.
  **Exact adjacent** applies that condition to Both. A new token can
  still be just a single letter. The annotations are used for retrospective
  scoring only. No proposed scheduler knows a word or deadline in advance.
* A reading ends at the earlier of the next publication, logged job
  revocation if present, release and unpadded audio end. A new acoustic
  onset was not timestamped separately on all readings. This can
  overstate the available time. No gaps are bridged across epoch changes.
  There is no charge for a planner, a second independent recognizer,
  grounding, cancellation, competing work, source checks or rendering.
  The earlier witness is free in the main sensitivity. The latest one
  must finish **strictly** more than 150 ms before its own deadline.
  The second sensitivity charges the same service on the earlier
  reading against its own expiry, with UI charged only on the latest.
  The model is assumed idle at every eligible publication.

## Timing sensitivity

Each cell gives unique positive episodes out of 24, positional tabs
out of their 12, and controls with time available. Whole has 24 controls,
split has eight. For the three rows requiring annotated text only the
eight repairs per rendition have marked openings among controls.
Control counts are exposure windows, not predictions. Different rows
cannot be added. Only positive second publications are counted in
the Revisions column, once each regardless of how many earlier witnesses fit.

| Clock | Witness rule | Revisions | Free + UI | 340 ms latest + UI | 340 ms each + UI |
|---|---|---:|---:|---:|---:|
| Whole | Any | 247 | 22 / 11 / 20 | 7 / 4 / 6 | 2 / 1 / 2 |
| Whole | Second | 95 | 18 / 10 / 4 | 5 / 4 / 2 | 2 / 1 / 0 |
| Whole | Both | 74 | 16 / 9 / 3 | 0 / 0 / 0 | 0 / 0 / 0 |
| Whole | Adjacent | 134 | 22 / 11 / 20 | 0 / 0 / 1 | 0 / 0 / 0 |
| Whole | Exact adjacent | 44 | 15 / 8 / 3 | 0 / 0 / 0 | 0 / 0 / 0 |
| Split | Any | 74 | 21 / 10 / 8 | 13 / 7 / 7 | 3 / 0 / 3 |
| Split | Second | 53 | 17 / 9 / 6 | 12 / 7 / 5 | 3 / 0 / 2 |
| Split | Both | 33 | 8 / 5 / 2 | 1 / 0 / 0 | 1 / 0 / 0 |
| Split | Adjacent | 38 | 16 / 9 / 6 | 4 / 3 / 2 | 1 / 0 / 0 |
| Split | Exact adjacent | 21 | 8 / 5 / 2 | 1 / 0 / 0 | 1 / 0 / 0 |

The best latest-reading budgets for the third distinct positional tab
are 163.432 ms whole and 165.586 ms split under Both. With immediate
adjacency they fall to **16.625 ms whole and 101.901 ms split**.
These rounded values are breakpoints for a constant service time, not
latency targets measured in the app. At 150 ms of service plus the UI
reserve Both would fit 9/24 whole and 5/24 split, including four and
three tabs. Exact adjacent would fit two and three requests, including
zero and two tabs. The [serial comparison](../revision_floor/audit.md)
required 340.074 ms at the median for the two ordinary checks together.
Prepaying all exact prompts changed vetoes and required setup.

## Why the old pairs look different

Reapplying the [previous calculation](../interleave/README.md) to
the same journal reproduces its results. It required two observed
INT8 votes, agreement on operation and span, an unbroken job, a
strict confidence floor of 0.5 and a new word boundary. It charged
actual CPU latency and, for recorded readiness, any further delay.
The earlier projection also imposed a **17 ms minimum** on a new
decision even at zero verifier cost. Every row below charges UI.
Risk includes wrong or premature decisions as defined in that study.

| Historical pairs | CPU only, correct / risk | With 17 ms floor | With 340 ms and no forecast |
|---|---:|---:|---:|
| Whole | 9 / 3 | 6 / 3 | 0 / 0 |
| Split | 6 / 1 | 5 / 0 | 1 / 0 |

Thus a slower path can remove an adverse opportunity by expiration.
The original [concurrent preparation](../compass/results.md) further
required a matching E4B prefix job before the two new votes and an
observed timer wake. It obtained 0 and 2 correct with one false split
proposal, under different charges. No result here establishes safety.

## Optional measurement after installing 0.2.31

The six pinned module files in `.local/delivery/release-w9yz8iiz/app`
matched Git revision `d4e3dcd1a7ec3aa44ed49147e1165ef0a8573ad5`
after normalizing CRLF. Only desk_intent and desk_actions changed
from 685d5d4. The source definitions of `attribution_conflict`,
`withdrawal_conflict`, `ATTRIBUTION`, `WITHDRAWAL` and `PRIME` were
identical. The new list operation is outside this measurement.
This pins the staged build without testing the installed application.

Only a substantially cheaper repeated-input service could change the
conclusion for nonadjacent witnesses. [measure.py](measure.py) isolates
this uncertainty. The commands below start a real model. Run alone
with the desktop host and other compute jobs closed. Use fresh logs.

```powershell
$py = Join-Path $env:LOCALAPPDATA 'Programs/Imperio/.local/py/python.exe'
$tag = [guid]::NewGuid().ToString('N')
& $py -I -B -X utf8 bench/first_budget/measure.py --live --smoke > ".local/guard-smoke-$tag.jsonl"
if ($LASTEXITCODE) {throw 'Guard smoke failed'}
& $py -I -B -X utf8 bench/first_budget/measure.py --live > ".local/guard-full-$tag.jsonl"
if ($LASTEXITCODE) {throw 'Guard run incomplete'}
```

* Use the pinned [worker supervisor](../effects/runtime.py) and installed
  interpreter and source at d4e3dcd. It checks engine and shard hashes,
  exclusive ownership, Vulkan launch, private Job limits, memory reserves,
  sampled child endpoints, deadline and exit. Stop on any failure. No GUI,
  live audio, speech worker, input hooks, probabilities or model changes.
  A smoke only exercises the first two recordings (32 readings).
* Full workload SHA-256
  `7ea3797990c7ebbe8bef47e651cd50dfd09fbf7aed92392ac43b81398ad6a222`.
  Submit all 836 raw clean timely texts in the original order, including
  fragments and controls. Preserve ordinary cache behavior inside a clip.
  Restore public contexts at each clip end. Run attribution then withdrawal
  serially on every text, even after a veto. Use exact runtime prompts,
  biased binary grammars and physical slots 2 and 5. No tool, expected
  answer, clock, title or prior verdict is supplied. Log only public keys,
  times, token counts, Boolean outcomes, hashes and supervision metrics.
* Use only a complete run with successful cleanup. Project each measured
  service time back onto **its own** reading. Report timing alone and
  time with both vetoes clear. Any control left open is a warning, even
  though a proposer was absent. One recording can qualify at multiple
  times. The worker actually finishes every call without deadlines,
  potentially benefiting later cache hits. This remains an optimistic
  diagnostic. No speech pacing, competing load or live cancellation was
  measured. Do not change runtime policy or grant authority from a result.
