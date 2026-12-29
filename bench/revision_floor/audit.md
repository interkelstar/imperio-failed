# Revision-level timing audit

This is a supplementary analysis of the [frozen protocol](protocol.md).
Some disagreements were already visible in standard output when the
per-pair identity sensitivity was added. The original rejection rule stays
in force across all 120 pairs. The audit is offline and reads only the
specified profile and summary, frozen code and public synthetic clocks.

```powershell
& .\.local\py\python.exe -I -B -S -X utf8 bench\revision_floor\audit.py revision-floor-taa116an
```

Check the printed SHA-256 values against the report. Require a completed
full run, the expected server and source pins, original case order or
declared reverse, all measured and prefill streams and valid memory and
endpoint monitoring. Recompute signatures, cache eligibility and every
field of the published summary before any additional counts. Exit 2 on
any drift or partial hit even if the affected utterance had no opportunity.

## What can fit

An episode counts at most once in each column. Several columns can hold
for one episode at different revisions. Each conjunction must hold within
a single revision or, for witnesses, within one eligible ordered pair.
Do not intersect independently aggregated episode counts.

* Cirrus starts at publication. Compass uses only the nine recorded
  second-vote windows, starting after both votes. A check must finish
  strictly before the next deadline, with 150 ms left for the UI.
* `timely` includes all complete serial responses. `no_proposal` covers
  empty, Wait or Stop plans. `vetoed` covers a timely candidate blocked by
  either speaker or withdrawal. Neither counts as a requested operation.
* `matching` requires the expected first tool, neither Wait nor Stop
  anywhere and no veto. `on_time` adds the deadline and `stable` requires
  all three request and answer digests unchanged with full reuse on that
  reading. `exact` requires exact opening words on a Cirrus pair. The best
  margin uses only matching readings. Missing margins mean no match.
* `exposed` indicates a timely different tool passing both vetoes, or any
  such tool on a control. `any_exposure` removes the time restriction.
  Silence due to slow computation is no proof of safe behavior.
* `callback` charges only the first tool callback. `no_tail` removes just
  the rest of plan generation. Both still filter on the eventual answer
  and votes in hindsight. Neither permits executing a partial tool.
  `free_ui` waives UI cost. `paid_setup` charges all measured setup.

## Earlier Cirrus witness

Start with matching timely second readings and use the exact ordered pairs
from the admission report. `unpriced` and `priced` report turns with an
absent or available earlier measurement. Do not copy a neighboring cost.
Charge the first reading against its own next revision, with no UI reserve.
`prior_first` and `prior_plan` require a tab proposal by that callback or
full plan. `both_full` charges the entire serial service on each reading and
requires both votes on both. `exact_both` additionally checks the exact
opening words. `stable_both` and `stable_exact` require no drift or partial
hit on either reading in the corresponding pair.

This is a timing projection on fixed recordings with perfect foreknowledge
and no competing work. Earlier complete vetoes are a sensitivity, not a
requirement for the actual prior witness. A tab tool alone proves neither
the requested target nor the absence of a later correction. No live scope,
source, UIA, second transcription, dispatch or visible effect was checked.

## Result on revision-floor-taa116an

29 December 2026. Signed Vulkan, full forward schedule with alternating arms
from `753c676`. The two SHA-256 values are pinned in [audit.py](audit.py).
All 120 pairs completed, all cache checks passed. Sampled minimum available
memory was 4,464 MiB and minimum commit headroom was 2,313 MiB.

| Median over 120 readings, ms | First tool | Full plan | Speaker | Withdrawal | Serial | Separate setup |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary | 229.183 | 395.585 | 174.197 | 173.933 | 741.294 | 0.001 |
| Exact prefill | 93.720 | 245.852 | 74.070 | 71.274 | 390.702 | 659.121 |

Median paired service saving was 344.443 ms, excluding prefill. **Reject**
under the frozen identity rule. Only slot 2 changed, vetoing b2109-11,
b2115-21 and b2115-22 after prefill and lifting its veto on b2115-23.
All four plans were Wait with a withdrawal veto in both arms. No overt
action changed. Dispatch 16 retained Wait, no speaker veto and a withdrawal
veto. Split 21 readings 12 through 16 all proposed previous with withdrawal
vetoed, including the single recorded second-vote opportunity on 13.

| Exact prefill, episodes | Available | Matching type ignoring time | Any full result in time | Matching full result in time | Match with free UI | Match without plan tail | Callback only |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cirrus | 7/11 | 3 | 2 | 0 | 1 | 0 | 2 |
| Compass whole positive | 3/24 | 3 | 0 | 0 | 0 | 0 | 0 |
| Compass split positive | 2/24 | 2 | 0 | 0 | 0 | 0 | 1 |

Ordinary had no full result within the 150 ms reserve on any episode.
No Compass control was timely in either arm. Only one of 32 controls
had a recorded window. This provides very little negative coverage.

The two timely Cirrus proposals passed both vetoes but did not select
the requested tool. b2109-21 proposed find with 249.561 ms to spare and
b2114-24 proposed open with 251.663 ms to spare, even with exact opening
words in the latter. Neither is a named-tab preview. Neither establishes
that a wrong action would have executed. No qualifying second reading
remained for the paired-witness check.

The closest matching reading, b2120-26, spent 382.419 ms of 414.870 ms,
leaving 32.451 ms before expiry. Even subtracting the entire plan tail
retrospectively missed the 150 ms reserve by 2.298 ms. That small margin
is sensitive to timing noise. The closest split callback candidate,
split-33-11, missed by 75.687 ms even without its plan tail. Counting
callbacks alone would hide both missing checks and late results. The
recordings do not support investing in exact speculative prefill alone.
