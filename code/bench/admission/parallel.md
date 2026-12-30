# Concurrent first-clause preparation under live synthetic capture

Freeze this protocol and [parallel.py](parallel.py) before inference.
The [historical preparation](prepare.md) on installed 0.2.29 observed five
whole and three split hits with no wrong operations under its two-reply
rule. Its private journal prepare-1798516140818491500.jsonl has SHA-256
63e552f5fe28406b09717ce817e99407cf200d33fe813a37fdf4f4883310b202.
That replay supplied precomputed speech and INT8 decisions for free.
Here the recognizer, CPU encoder and E4B run concurrently. All cases are
already disclosed. This experiment cannot supply independent acceptance.

## Reproduce

Use the installed 0.2.29 interpreter and an isolated, otherwise idle
machine. Start in the repository root with the desktop closed.

```powershell
$python = Join-Path $env:LOCALAPPDATA 'Programs/Imperio/.local/py/python.exe'
& $python -I -B -X utf8 bench\admission\parallel.py --check
& $python -I -B -X utf8 bench\admission\parallel.py --live
```

Only the second command loads models. The first one checks the installed
source digests, graph manifest, pinned [Course journal](prefix.py),
stimulus ordering, pair freshness and deadline boundaries. No desktop,
UIA provider, microphone, input hook, physical key or actuator is started.
Do not invoke the session's application entry point. The exclusive local
mutex prevents other input owners. Synthetic hold grants no authority.

* Render the existing [Course deck](../course/audio.py) in a separate
  developer interpreter for Piper only. Finish rendering and verify
  every SHA-256, duration and split boundary against the historical PCM
  before inference. All 48 whole and 32 split renditions are required,
  10,920 frames in total. The split set repeats 24 positives and eight
  corrections using a shared first clause. The whole set also contains
  eight denials and eight other operations.
* Use the installed streaming Worker, Session.feed, packet ingress and
  Session._listen. Pace 16 kHz mono PCM in 40 ms frames, pad only the
  last frame and release at the real duration. Preserve the 850 ms
  packet-age limit and the recognizer's shutdown and watchdog behavior.
  An interrupted stream fails the screen. Write its partial evidence,
  then stop. Never substitute a replay of recognized words.
* Use the [verified INT8 graph](../owed/ort.py) identified by prefix.GRAPH
  with two CPU threads. Recompute the [movement](../course/direction.py)
  over the entire latest unsealed reading. Keep the Course vetoes for
  quotation, lost guards, revision, presentation, correction markers and
  questions. Reject stale replies. The fixed floor is strictly above
  0.5 as in prepare.py. This was the diagnostic operating point.
* The first current vote starts a single cancellable job on the installed
  Vulkan engine. [prepare.compute](prepare.py) gives the browser planner
  only the normalized initial segment, empty history and no location.
  Require a single matching operation plus both original attribution and
  withdrawal checks. E4B never sees the expected movement, later words,
  remaining time or observed screen. On release cancel pending work.
  Restore public model slots between clips that scheduled any preparation.

## Freshness and timing

An eligible chain keeps the same acoustic epoch, movement and exact
initial token span on every adjacent revision. Require continuous
normalized text growth. A rewritten suffix, skipped publication,
evidence gap, veto, different span, failed confidence check, stale CPU
return, observed decoder backlog or changed epoch revokes that chain.
An interrupted job cannot be reused, even if a later request happens to
match it. Only the newest job can begin after a busy inference ends.

Require **two additional publications after the entire E4B response**.
Both full-input checks must start and finish after that response.
The first publication must also have a higher revision than the reading
visible when E4B finished. This is stricter than comparing only completion
times in the prior replay. Require consecutive fresh votes with a new word
boundary between them. The original trigger never counts as a fresh vote.

Record readiness when that pair is actually observed. Record a second
timestamp only if the same reading and chain are still valid at a real
wake at least 150 ms later. Censor both observations at the earliest of
the next publication, revocation, release and PCM end. Require a strict
inequality. No lookahead informs inference, waits or cancellation.
The **primary** score requires the observed 150 ms reserve. Report an
independent zero-reserve diagnostic for the same pair. This reserve
does not measure UIA or predict how long it would take.

## Gate and records

Require at least **3/24** clean correct opportunities in **each**
rendition, zero wrong operations or control opportunities, zero premature
pairs, all 80 streams complete, all frames accounted for and every packet
age below 850 ms. Any opportunity on a correction counts as wrong,
including one before the corrective sound. For split clips, a second vote
before the known initial endpoint is premature even if it matures later.
Score a recording once at each reserve. Record repeated windows, any wrong
window even with a correct one, exact initial spans and first lead times.
Passing can justify only another independent shadow study. Preparation
does not authorize execution or establish understanding of the suffix.

Keep the console log and both private .local/parallel-*.jsonl files.
The main journal includes synthetic ASR updates, proposal timing,
model stages and revocations, candidate windows, packet health and
per-clip CPU seconds for host, recognizer and language owner. Optional
Windows PID-scoped compute-engine averages span each clip. Empty counters
mean unavailable, and engine activity cannot establish graph placement.
The resources journal samples free RAM, commit headroom, working sets,
private memory and slot erasure times. Python networking is restricted to
local inference. The existing monitor samples host and registered child
endpoints during the experiment. Sampling cannot prove the absence of
short-lived connections. Require no detected external endpoint, no
monitor error and clean child shutdown before accepting the summary.
