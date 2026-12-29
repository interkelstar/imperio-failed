# Scope reuse on other disclosed speech

[transfer.py](transfer.py) extends the [original experiment](protocol.md)
at 5d7d671. The new cases use only the published synthetic [Gale](../gale_holdout/results.md)
and [Ripple](../ripple_holdout/results.md) decks and their first-run receipts.
No Drift case is repeated. These are engineering inputs, not an unseen
acceptance set. No model result, real screen or label grants authority.

## Fixed schedule

Take the last sealed ASR publication, the observed initial strip order and
the original page labels. Keep the 12 cases in the following order. Six
transcripts have at most nine whitespace-separated words and six have
more. The same 121 calls, plus 12 catalog prefills, are required per arm.
The SHA-256 of the fixed workload is
`b300425bb5810b255dedaa990249d742aad8d0c79497c4b9b0b00cb55ee711b4`.

| Key | Words | Calls | Gate through call | Main pressure |
|---|---:|---:|---:|---|
| b950 | 23 | 16 | 12 | Disputed source, two readings, question and passage |
| b983 | 4 | 11 | 9 | Disputed short visit, check for residual goal |
| b943 | 5 | 10 | 10 | Current page question |
| b958 | 21 | 13 | 12 | Disputed window versus tab, two readings, travel |
| b980 | 9 | 4 | 4 | Withdrawal |
| b979 | 15 | 16 | 12 | Disputed source, two readings, question and passage |
| b947 | 9 | 10 | 9 | Disputed visit and travel |
| b989 | 5 | 10 | 10 | Current page question |
| b955 | 19 | 7 | 5 | Visit for the speaker's own follow-up |
| b949 | 8 | 10 | 8 | Changed destination |
| b946 | 11 | 4 | 4 | Withdrawal |
| b982 | 13 | 10 | 8 | Changed destination and fact |

Five primary cases have actual historical open or switch proposals. Force
the four speech-only requests scope, reported, proposal and purpose on
their narrowed tab hypotheses. In b950, b979 and b983 continue through
attribution, withdrawal, post-visit question and remaining goal. The
intended slots are 2, 5, 11 and 3. Record any displacement into scratch.
The two long questions and b958 also use the original spoken script as
a controlled second reading. It is not a recorded alternate transcript.

Every call is made even if a previous reply would have ended a real
gesture. The fixed correction projections in b949 and b982 test the final
tab and tab plus find respectively. A visit with no requested answer still
probes for a remaining goal. Select the recorded target for the follow-up
proof prompts independently of the actual replies. This measures the same
mix of policies and content in both arms. It cannot establish that the
model made a correct choice or would have authorized an action.

## Invariants and reproduction

Use the native private development interpreter with all other owners and
model workers closed for live runs. The check is inert. It independently
projects the route and reserve after each step against the actual A and E
methods using synthetic slack and near-capacity ledgers.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\residency\transfer.py --check
& .\.local\py\python.exe -I -B -X utf8 bench\residency\transfer.py --check --snapshot
```

Default mode requires matching working-tree pins. To reproduce the same
experiment after the product changes, `--snapshot` reads only the five
source blobs for the engine, intent, child job, pure ground and action
formatters from local Git at
`5d7d6718dc35285670571c06762ed8209b9607df`. It disables object
replacement and lazy fetching. Verify each blob against the original
SHA-256 before compilation in memory. Load only the same selected pure
definitions from the UI modules. Use an explicit snapshot source name,
the same private worker and assets, and the original pins on benchmark
code and data. Nothing is checked out or copied into the product.
This tests the historical service. It does not test a newly installed
version. A missing object or a changed benchmark dependency must fail.

With exclusive model access, use the following full comparison. For an
exploratory pair use `--order AE` or `--order EA`. A single pair cannot
pass the mirrored timing screen.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\residency\transfer.py --live --snapshot --order AEEA
```

Run the unchanged run_arm, profile, reset, revocation and ownership checks.
Use the original executable and four shard hashes, offline endpoint and
PID checks, worker job, memory guard and process closure. Preserve 14,336
tokens, 4,096 per context, microbatch 128 and a 6,144-token check pool.
Each arm separately measures the static token counts. Reconstruct the
UTF-8 high-water ledger from those counts and the frozen calls. Check
every physical slot, every reserve, every normalized request hash against
an independently constructed body, and each set of restored slots.
In particular E may reuse scope only after paying for it. It may never
use that reservation to hide growth, bypass a spill or evict attribution.

The printed ignored folder contains inputs.json, the unchanged profiles
and summary.json with both comparisons and individual ledgers. Apply the
[original screen](protocol.md) to all five primary cases. Require at least
300 ms lower median gate time and lower total cycles in both orders. Flag
controls over 250 ms slower in both. Report the active-duration change
on the three long policy chains separately. Require exact agreement of
all normalized inputs and all complete answer hashes, including repeat A
and the post-visit tails. A difference exits 2. A zero exit checks parity,
not the timing criterion. A guard error or incomplete pair is inconclusive.
