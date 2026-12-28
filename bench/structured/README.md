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
joins the same observed Text leaves to a second raw UIA metadata tree by runtime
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

The external judge requires the full ordered UIA Text stream to equal the renderer's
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
