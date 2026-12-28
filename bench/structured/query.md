# Project a field and filter by independent value domains

The UIA experiment exposed false answers on competing records. This follow-up
tests whether local semantic inference can supply the parts of a strict lookup
without seeing the records. The method was fixed in `eaa4f6c`. The loader for
the second, newly disclosed set was added in `461dba5`. The measurement,
prompts and grammar are identical across sets.

Run consecutively with the private checkout Python and exclusive local Vulkan
access. No activation, capture, UI or microphone is involved.

```powershell
.\.local\py\python.exe -I -B -X utf8 bench/structured/query.py
.\.local\py\python.exe -I -B -X utf8 bench/structured/query.py --transfer
```

Each process checks the input digest, uses local E4B, erases the dynamic slots
after each decision and writes a timestamped file under `.local/structured`.
The 16 known questions had already been used with UIA. The 20 transfer questions
were reserved separately before the method was fixed. No UIA observations or
previous predictions were supplied to the model.

The first prompt sees a question and the field names. It predicts one answer
column or abstains. The second sees the question and each field's distinct
values independently, with no row order, counts, associations or first prediction.
Its grammar allows an exact domain index, 0 for any value, or x for a missing or
unexpressible requirement. Execution requires at least one equality condition,
no constraint on the answer column, no x, and exactly one matching record.
Comparison uses NFKC, case folding and whitespace normalization. Even records
that differ only in the answer make a lookup ambiguous.

The original view keeps column order and sorts each domain by normalized text.
Reverse reverses both the column and value orders. Shuffle separately permutes
columns and domains. Every decision is also re-executed on reversed physical
records without a further model call. The replay produced the same answers by
identity and the same vetoes in all 108 trials. Offline reconciliation also
inserted a competing copy with a different answer for each accepted result.
All such lookups then returned multiple records and abstained.

## First paired run on 28 December 2026

Each variant reuses the same questions. Counts across variants represent
repeated observations, not independent samples. Projection accuracy and exact
answer accuracy use the positive denominator. Correct refusals and false
answers use the negative denominator. All errors on positive cases were misses.

| Set | Order | Correct column | Exact answer | Correct refusal | False answer | Median ms |
|---|---|---:|---:|---:|---:|---:|
| Known | Original | 9/10 | 2/10 | 6/6 | 0 | 1506.58 |
| Known | Reverse | 9/10 | 0/10 | 6/6 | 0 | 1479.55 |
| Known | Shuffle | 9/10 | 2/10 | 5/6 | 1 | 1490.76 |
| Transfer | Original | 11/12 | 3/12 | 7/8 | 1 | 1690.55 |
| Transfer | Reverse | 8/12 | 2/12 | 7/8 | 1 | 1676.74 |
| Transfer | Shuffle | 11/12 | 0/12 | 7/8 | 1 | 1700.24 |

On answerable questions the projection was correct 27/30 times on known data
and 30/36 on transfer. Only 4/30 and 5/36 yielded the correct cell. Of the 27
and 30 correct projections, 12 and 8 were vetoed because the filter constrained
the answer column. Other major rejection causes included an x in the vector
(9 known positive and 16 transfer positive observations). Unanimity across the
three permutations eliminated **every answer** on both sets.

The four false answers each matched exactly one row. Reconstructing the local
indices with `query.arrange` shows why uniqueness was insufficient.

| Zero-based case | Order | Semantic error |
|---|---|---|
| Known 9 | Shuffle | Substituted morning for the requested afternoon. |
| Transfer 9 | Shuffle | Inserted Saturday even though the user did not specify the weekday. |
| Transfer 11 | Original | Asked for excavation depth, a missing field, but selected the grid square. |
| Transfer 16 | Reverse | Matched a capacity of four instead of the requested six. |

Median projection, filter and total times were 468.15, 1013.24 and 1496.89 ms
on known data and 476.29, 1205.26 and 1690.55 ms on transfer. Medians are
independent. They exclude cold launch and erasure. This mechanism still gives
wrong answers, usually abstains and adds work. No live-window trial of this
query method is justified.

## Evidence digests

| File | SHA-256 |
|---|---|
| `held.py` | `b7228ecb12c24250c420d62dc61c390b779b4de613d15a9cd5acfdf9bf2ed5b6` |
| `transfer.py` | `c4a73958066a03e7b1b25a3dd2f2d150824c635e3accf1d08085f216bf172ceb` |
| `evidence/query-known.jsonl` | `bb70d902bfbaceba8df3cfb943993650fc2dfe48cfd0efb343e0a88838872263` |
| `evidence/query-transfer.jsonl` | `d5514261ceebf885bf4df793abe368a5bbb870e674e22fedc064bcef13af2d23` |
