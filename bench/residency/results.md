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

The follow-up completed at 06:11. **Rejected for cycle cost.**
All signatures matched across AEEA. On b2717 the three intermediate
checks reused the paid scope reservation successfully, but the speaker
check still raised its own reservation. The visit goal still spilled
into scratch and this time matched A. Thus the placement change alone
does not predict the output.

* Forward A and E took 33,841 and 35,328 ms for the six cycles.
  The median primary gate saved 435 ms, reset cost 834 ms more,
  the cycle cost 375 ms more.
* Reverse E and A took 35,392 and 34,671 ms. The gate saved 1348 ms,
  reset cost 1008 ms more and the cycle saved 178 ms. The b2717
  control was slower by 335 and 339 ms across the two comparisons.
* Do not displace scope for ordinary checks in the product. Keep the
  [separate comparison](transfer.md) available for future candidates.
  Local .local/engine-lab/residency-btzwtbf1/summary.json SHA-256
  363842435741c2d2bd45f99f946fffba4b412ad87db0f0daf947eb28eeab1440.
