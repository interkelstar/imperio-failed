# Fixed-size cache for speech decisions

The [paired test](protocol.md) passed its original workload digest
after repinning the unrelated control additions in d3d6675. The first
eight cold workers in ABCDDCBA order completed at 05:58 local on
29 December. The comparison **failed** on all three designs.
Differences are milliseconds relative to A in the respective half.
Gate and cycle medians cover the two disputed visits, total covers
all six cycles. Spills counts individual requests across all six.

| Arm | Public prime | Gate | Cycle | Total ms | Spills |
|---|---:|---:|---:|---:|---:|
| A | 5624 | 0 | 0 | 36479 | 1 |
| B | 6144 | -2446 | -2461 | 30548 | 3 |
| C | 6851 | -2906 | -2557 | 31255 | 10 |
| D | 6833 | -2877 | -2479 | 31594 | 2 |
| D | 5989 | -1449 | -969 | 31715 | 2 |
| C | 7418 | -1223 | -862 | 31429 | 10 |
| B | 6596 | -843 | -732 | 32216 | 3 |
| A | 5718 | 0 | 0 | 34119 | 1 |

The logical request hashes match. On **every** alternative run,
the same post-visit purpose call on b2717 fell from slot 3 into
scratch. The response SHA-256 went from 200f5bb9… (answer) to
aed0602e… (page movement). All other response hashes matched.
A repeated its original hashes. The change in placement correlates
with that output. It does not isolate a particular driver or model
cause. D also added 1268 and 558 ms to the local question control.
Across all eight workers minimum system free commit was above
2 GiB and private commit peaked at 6825 MiB. All four cancellation
probes on each worker had to show a drained reader and all expected
slot restores. No user actions or device input.
Local .local/engine-lab/residency-xy7xroaz/summary.json SHA-256
08b1e92badee091deea744a57e35108e148595ecf58460af313e677f4284483b.

## Predeclared follow-up

Use --live --order AEEA on the unmodified model service. E uses B's
public scope slot. It can reuse that same slot for shorter uncached
speech checks after scope, only if the existing reservation covers
the whole request and generation, without displacing attribution.
No private text tokenization, lowered reserves, higher limit, change
in sequence or change to the workload. Keep the original agreement
and timing criteria on this now disclosed development set. Require
another comparison on different inputs before any release decision.
