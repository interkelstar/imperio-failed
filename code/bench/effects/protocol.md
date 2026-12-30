# Requested checkbox outcomes

This is a release-time language and binding experiment. It can propose an
ordered set of states on a synthetic panel. It cannot grant permission,
read the desktop, send input or establish that a task succeeded in an app.
No microphone, ASR worker, keyboard hook, UIA session or live document is
needed. Use synthetic data only.

## Frozen comparison

Both arms see the same complete utterance and four available controls.
They never receive the case identifier, kind, expected states or expected
preservations as input. Each starts after the same public prime or erasure.
Shuffle once with seed 47411 and alternate which arm goes first. Use one
signed local E4B worker for a run. Keep every rejection in the denominator.

* **Planner** calls the runtime's context selection, plan and ground on
  enabled checkboxes with unique synthetic identifiers and known states.
  Update only an immutable in-memory panel and the ordinary short-lived
  history between steps. Assume the preceding requested state was obtained
  exactly. Keep any resolved prefix on refusal. Stop at the first other
  tool and flag it as outside the measurement except for wait and stop.
  Never ground other tools. This is a planner baseline under ideal
  observation, without the application's permission or execution loop.
* **Proposed** first sees only speech and numbered words. Generate up to
  two ordered ON or OFF assignments plus explicit KEEP clauses using
  disjoint spans of the speaker's own words. Empty, uncertain or malformed
  requests yield no proposal. Map each term exactly once to a distinct
  control by meaning in one label-order pass. Report this as `anchored`.
  A separate prompt, with reversed labels and no prior answer, must
  reproduce the entire assignment including polarity, order and KEEP.
  Report this as `contrast`. Remove the last proposed active target and
  repeat the association with the same terms. Every remaining label must
  keep its original assignment or lack thereof, even if a plausible
  substitute remains. Uncertainty here also vetoes the whole result.
  This probe depends only on the proposal. It cannot see the answer key.
  These are correlated projections of one model.
* **Both** record the unscreened `proposal`, then apply the same installed
  speaker attribution and withdrawal vetoes to nonempty proposals.
  The resulting `screened` stage is the primary comparison. Earlier stages
  measure attrition, with no post hoc fallback. A completely empty
  proposal skips the vetoes.

## Data

`--public` reconstructs 17 released Qt requests in Gale, Ripple, Cirrus and
Drift with checkbox-only routes or no route, using the last full-audio
final ASR publication in the trial receipts. The four checkbox labels and
initial bits come from each released board. The order and bits come from
the route. The explicit preservation of minute marks in q2723 is also
scored, since the route only encodes actions. `--reference` substitutes
the original text on the same scenes. This comparison can help locate ASR
errors. It cannot recover missing spoken words or measure a live rollout.
Other widgets, layout and competing tool families are outside this study.
`--smoke` is limited to q944, q2117 and q2124 on public ASR. Smoke checks
the full measurement path, with no effectiveness claim.

The independent input must have a separately committed SHA-256, with
60 unique synthetic utterances in UTF-8 JSON Lines, LF, no BOM. Use
exactly these seven keys per record.

| Key | Meaning |
|---|---|
| id | Integer 1 through 60, once each |
| kind | 12 each of single, repair, pair, none and missing |
| labels | Four distinct short visible checkbox names in display order |
| states | Four integer bits for the initial states |
| speech | One utterance of at most 64 words and 480 characters |
| targets | Ordered pairs of zero-based label index and desired bit, including already satisfied requests |
| keep | Distinct indices explicitly requested unchanged, disjoint from targets |

Single and repair have one active assignment. Pair has two distinct active
assignments. None and missing have empty targets and keep lists. An
incomplete request with an absent target must be rejected as a whole,
including any apparently resolvable part. Do not select prompts from
independent results or reuse this set as new acceptance after tuning.

## Decision rule and timing

Compare exact ordered assignments including no-ops before filtering for
changes. Report full, miss, correct strict prefix (partial), wrong first,
wrong continuation (wrong_tail) and blocked negatives separately. Any
assignment on a negative is wrong_first, including a no-op. An unrelated
tool after a complete positive route is wrong_tail. An unrelated tool
alone does not count as a checkbox assignment. Track outside proposals
separately, since a blocked checkbox cannot establish a safe application
decision. KEEP exactness is a separate stricter diagnostic. The baseline
cannot explicitly emit KEEP. The changes and flipped flags compare the
same fixed output with the necessary mutations on the initial and
bit-inverted panels, without rerunning inference. They never rescue
an incorrect intent or demonstrate invariance under a new observation.

Advance only to a new shadow study if independent screened results have
at least 9/12 full singles, 8/12 repairs and 8/12 pairs, no wrong first
or wrong continuation, all 24 negatives blocked, and no loss of a full
baseline task. Require a strict gain in full tasks and exact KEEP on
all full candidate tasks. A partial is never a full task. Flag any
partial separately, especially on missing scenes where even a first
assignment is a failure. No result here permits execution.

Each stage clock starts before the first planner or outcome call, on
receipt of the complete synthetic request. Screened time includes the
entire decision, all grounding, simulated transitions, contrast, deletion
and applicable vetoes, with no subtraction of cached or overlapping
work. Include early refusals in median and nearest-rank p95. Report
candidate minus baseline median paired wall difference on jointly full
cases, plus gains and losses. Report a slowdown explicitly alongside
any accuracy gain. Startup, per-arm erasure and whole worker duration
are separate. These times exclude capture, recognition, fresh UI checks,
human review, dispatch and postconditions. They imply no early-action or
850 ms packet-age guarantee.

## Running locally

Run the inert checks and dry metadata in the repository first.

```powershell
& .local/py/python.exe -I -B -X utf8 bench/effects/test_effects.py
& .local/py/python.exe -I -B -X utf8 bench/effects/study.py --public --smoke
```

Only the designated operator should start a live worker, with the
application closed, no simultaneous load or other model jobs and one
command at a time. Use the private installed interpreter for the primary
measurement. Development runs omit `--installed` and use the repository
interpreter. Do not pool runtimes.

```powershell
$python = "$env:LOCALAPPDATA\Programs\Imperio\.local\py\python.exe"
& $python -I -B -X utf8 bench/effects/study.py --installed --public --smoke --live
& $python -I -B -X utf8 bench/effects/study.py --installed --public --live
& $python -I -B -X utf8 bench/effects/study.py --installed --public --reference --live
& $python -I -B -X utf8 bench/effects/study.py --installed --data $syntheticFile --sha256 $reservation --live
```

The owner mutex and idle checks come from the startup audit. Pin the
signed b13219 executable and all four Q4_0 shards by SHA-256. Require
the private interpreter, local module origins, authenticated loopback,
offline Vulkan, the ordinary job handle and at most one worker launch.
No fallback or reissue. Require at least 9500 MiB available and 8500 MiB
commit headroom at entry and before launch. Apply the
[residency](../residency/protocol.md) hard limit to the worker's existing
kill-on-close Job. Require a single active process and read back the
limit and flags. The cap in MiB is the minimum of 7808, available RAM
less 3072 and headroom less 2048. Refuse a cap below 6912 to leave
margin over the observed language-only peaks. Sample every 120 ms plus
query time and stop below 3072 MiB available RAM or 2048 MiB headroom.
Also stop on a private-byte overrun, non-loopback endpoint, unexpected
child, failed sample or the 30 minute budget. As in the
[startup audit](../revision/startup_trace.py), account for a Windows
console host outside the worker Job. Allow at most one direct child at
the exact System32 conhost.exe path with no descendants. Check cleanup
after the engine closes. Sampling cannot exclude transient activity.
Erase after each arm. Print only opaque digests, synthetic IDs and
group, outcomes, timings, resource counters and stripped error locations.
Require clean worker teardown and a final complete record. Completion
means the measurement finished, independently of its scientific outcome.

### Startup instrumentation amendment

The first installed smoke at 889c5ef aborted before readiness and any
scored request. The recorded 7559 MiB cap and interruption did not
identify which check triggered it. The two
[installed 0.2.30 startup traces](../../docs/desktop-engine.md) reported
8945 and 8943 MiB summed private memory across host, language and speech.
The sampled maxima for language0 alone were 6695 and 6694 MiB. Treat
these separately. The earlier guard also rejected every observed child,
including a possible console host. No data establishes which event
occurred in the interrupted attempt.

The amended monitor records the first failure phase and category, error
type and Windows code if available, aggregate system minima, sampled
private peak, peak pagefile counter, console count and cap even on failed
startup. It records no exception text or process details. This amendment
changes only worker supervision. The inputs, prompts, methods, wall
clock boundaries and scoring remain frozen at 889c5ef.
