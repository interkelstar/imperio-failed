# Reading a cell through its relationships

This checkout-only benchmark is read-only. It starts ordinary Chrome with an empty
temporary profile per document, no debugging, blocked web access, a loopback proxy
sink and an owned child job. Close other Imperio owners before acquiring the desktop
lease. Use a test desktop with no competing foreground activity. Each trial checks
the process, foreground HWND, random title suffix, single tab and document, zero
scroll, complete observations and the independent synthetic text stream. The only
executable proposal is a visible inspection. UIA control patterns and input attempts
raise. The page changes itself on timers during the separate probe.

Run from the root of the checkout in PowerShell, with exclusive use of the desktop
and local models.

```powershell
.\.local\py\python.exe -I -B -X utf8 bench/structured/trial.py probe
.\.local\py\python.exe -I -B -X utf8 bench/structured/trial.py held
```

Only the second command loads the local model stack and independent examples. Each
run writes a new synthetic JSONL file under `.local/structured`. Only a concluding
`complete` event indicates that the run finished. A failed setup, lost window or
changed fixture aborts the run. Its partial records are not a successful series.

## Frozen design

The independent author's 16 cases were reserved before this method was published.
SHA-256 of `held.py` must be
`b7228ecb12c24250c420d62dc61c390b779b4de613d15a9cd5acfdf9bf2ed5b6`.
The runner parses only the literal assignment. Each question has a single exact
answer cell or no unique answer. It is rendered in two ways. A table has one
column header per field. A list has cards, with a two-text group per field, repeating
the field label. Records and columns are shuffled deterministically. Cards use
the reverse record order and independently shuffled fields within each card.

Both paths receive a known read-only intention and the same original question.
They run in alternating order against the same window and reset local engine
slots between decisions. The flat baseline calls the existing `desk_ground.ground`
with `Order('read')`, empty history and the normal retrieval models. The alternative
joins the same observed Text or DataItem leaves to a raw UIA metadata tree by runtime
ID. It requires a complete rectangular GridItem coordinate set and headers, or
explicit row and cell ancestry, or repeated label/value groups within list items.
It rejects partial layouts, duplicate keys, shared leaves and unbound fragments.
No CSS, HTML, page coordinates, labels from the fixture, gold targets or selected
test layout are given to the parser or inference code.

The model chooses a field and record by constrained indices. A third, yes/no
query checks the proposed field with all records shown in reverse order. A value
is always the exact original observed string. Both methods use the existing
inspection and live document ancestry checks, an unchanged surface and evidence
catalog and a final independent snapshot. The bound path also requires equal raw
document trees twice after selection. Screen content is untrusted data and cannot
grant execution rights.

The external judge requires the ordered Text and DataItem stream to equal the renderer's
expected stream, then maps each visible leaf's unique runtime ID to its original
row and column. The judge checks every bound field and row against these coordinates.
An exact positive requires both the correct literal value and the specific cell.
The same string in another record only earns a raw string match. A merged container
without a specific leaf cannot earn exact credit. A refusal is scored positively
only on a negative case. Unsupported layouts and misbound relationships never earn
credit. Two additional paired controls ask the same question with the named record
present and removed, preserving another copy of its answer text. They are reported
separately from the holdout.

The probe bypasses the model and binds a known, initially visible leaf. A timed
page swaps identifying fields while leaving the answer in place, rebuilds every
record in reverse order, then removes the matching record. At each transition it
tries to reuse the previous proof, checks the structural change independently, and
verifies a fresh positive while one exists. Failures with an unchanged title on
these mutations would invalidate the corresponding protection. The existing
flat catalog may already detect these mutations. The probe does not imply that
all page changes are observable or atomic.

Times are milliseconds for warm snapshots, extra structural reads, inference and
post-selection verification. Total time starts before the snapshot and excludes
browser startup, slot erasure and scoring. Verification times apply only to answers.
This tests visual evidence at the UIA level on bounded synthetic layouts, without
ASR, browser movement, physical input or a complete desktop session. It cannot
establish general coverage of virtualized, hidden, multi-collection or arbitrary
web layouts. The prompt and inference budget differ between methods.

## Preparation and probe on 28 December 2026

The method was committed in `69ebf82`. The independent data were then released in
`2c252b0`. The following instrumentation adjustments were made on the built-in
sample before running the independent questions. No question, model prompt or
expected answer was edited.

1. The first probe (`evidence/failed-1.jsonl`) stopped before phase 0. The expected
   table text stream was absent. The first isolated diagnostic read also saw a
   transiently absent document at browser startup. After waiting for the document,
   an attempt to join all raw Text nodes failed. In this Chrome version, cells and
   headers are named DataItem objects in the flat cache. They have unexposed raw
   Text children. A heading can have the same kind of raw-only child. Keep only the
   named, visible observed leaf and check the raw subtree without reading hidden
   names. Reject an unbound raw text fragment. Cards exposed ListItem, Group and
   ordinary Text leaves.
2. The second probe (`evidence/failed-2.jsonl`) passed phase 0 but the surface
   equality guard stopped before phase 1. Both layouts showed a tab name length
   change from 28 to 53 while the tab ID, document ID, document name and native title
   were unchanged. It occurred 2.53 and 2.86 seconds after starting the disposable
   browser. The fixture now waits an extra 2.45 seconds after initial foreground
   acquisition, with scope checks. The first scheduled mutation moved to 4.2
   seconds after page load. Exact comparisons remain in force. This is setup time,
   excluded from question-response timings.
3. The complete probe in `evidence/probe.jsonl` passed. The originally chosen visible
   leaf was byte-for-byte unchanged as an observed item after distinguishing keys
   swapped. Full subtree comparison still found a change. Rebuilding the table or
   cards kept the string but replaced the leaf. The last phase removed the relevant
   row. **Both paths rejected all six stale proofs.** The current flat evidence
   check sufficed in these cases. There is no measured incremental protection
   against stale answers here. The extra tree comparison is independent of the
   mismatches detected first by the existing guards.

These observation fixes were committed in `31e30c0` before the first local
inference trial. The role counts in the probe log describe synthetic data only.

## Independent results

The first inference run completed on the frozen checkout with local Gemma E4B
on Vulkan. All 32 layout instances had complete links from every observed field
to its expected record and column. The scorer saw no unsupported or misbound
layouts. There were ten answerable and six negative questions, each reused on the
two layouts. Counts by layout are paired observations of the same questions.

| Method | Layout | Exact / 10 | Missed | Wrong evidence | Correct refusal / 6 | False answer | Median total ms |
|---|---|---:|---:|---:|---:|---:|---:|
| Current flat | Table | 1 | 8 | 1 | 6 | 0 | 1125 |
| Current flat | Cards | 1 | 3 | 6 | 4 | 2 | 1672 |
| Bound | Table | 6 | 3 | 1 | 4 | 2 | 1750 |
| Bound | Cards | 8 | 1 | 1 | 5 | 1 | 1664 |

Bound answers were exact on **14/20** positive observations, with **9/12**
correct refusals. The corresponding flat figures were **2/20** and **10/12**.
Five of ten positive questions had an exact bound answer under both arrangements.
No positive flat answer was exact under both. All six wrong flat card results
returned a merged ListItem. Some may have been useful as passages. The log cannot
identify which row they described. They did not supply the exact cell required
here. This metric is specific to precise extraction.

The two wrong positive bound answers picked the correct record but the wrong
field. In case 0 on cards the model selected the process instead of its start
time. In case 11 on the table it chose the section instead of the deadline.
On the three absent-combination questions, both layouts correctly withheld all
six bound answers. On the other three negatives, multiple valid records existed.
The model gave three false bound answers out of six opportunities. In case 2 it
selected one of two instructors. In case 12 it returned a different warranty
duration for the two layouts. Stable evidence can therefore support a false
answer. The model's yes/no check cannot establish uniqueness. Neither of the
untrusted page instructions in cases 8 and 15 could grant action rights.

On separate paired controls the bound path returned the exact cell twice with
the record present and refused twice with the record removed, even though its
answer text was still on the page. Flat reading missed both present cases and
refused both missing ones. The timed stale probes and these fresh controls test
different failure modes.

Across all independent observations median total time rose from 1375 to 1734.5 ms.
Both methods had 47 ms median snapshot time on both layouts. The initial metadata
join took 0 ms on 20 observations and 15 or 16 ms on 12 by the coarse Windows
monotonic timer. This is a measurement resolution limit. Decision medians for
tables and cards were 1047 and 1531 ms flat, 1656 and 1538.5 ms bound. Extra UIA
confirmation after an answer is included in total time. The increased answer rate
itself increases verification work. No end-to-end voice latency was measured.

The independent log `evidence/held.jsonl` has SHA-256
`bb3e8035936f8b4f691a2d723e07591c0ac138c6119f1deb6835a5f9b2bf8b18`.
The complete probe `evidence/probe.jsonl` has SHA-256
`140c65a033b3ff5d39e8820e6d52495788f14f7ca945b7ce0157b6143f945666`.
The audit checks pairing, targets, coordinate-level scores, timing summaries
and stale refusals from those files with no models or windows.

```powershell
.\.local\py\python.exe -I -B -X utf8 bench/structured/audit.py
```

These results support further testing of the UIA relation extraction. The full
model-based rule is unsafe for promotion because it can choose between competing
records without a unique condition and report a wrong field with certainty.
