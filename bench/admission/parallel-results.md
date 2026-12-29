# Concurrent preparation on Course · 29 December 2026

**Passed only the gate to an independent shadow.** The installed
0.2.29 listener and Vulkan service ran concurrently with an experimental
CPU encoder and a shadow scheduler under [this protocol](parallel.md),
frozen in 16020a7. The test did not start a desktop observer, ask the
language model about the changing suffix or send any input. The entire
stimulus set was already known. Do not equate any lead with visible
latency, readiness for dispatch or authorization.

| Rendition | Jobs / interrupted | Matched | Median matching ms | Correct /24 at 150 ms | Median lead ms | Correct /24 at zero | Wrong at zero |
|---|---:|---:|---:|---:|---:|---:|---:|
| Whole | 69 / 50 | 17 | 803.48 | 4 | 928.10 | 7 | 1 |
| Split | 44 / 32 | 9 | 770.49 | 3 | 2,139.71 | 4 | 0 |

All seven surviving requests had exact initial spans, with no wrong
or known premature opportunity under the 150 ms rule. Only one
positive, 36, survived in both renditions. Of the three split hits
one had no inserted gap and two had a 200 ms gap. Neither a whole
correction onset nor a whole initial endpoint can be inferred. There
were no extra split controls besides corrections. **Without the reserve,
whole 2 produced a wrong adjacent move for a nonadjacent request.**
A clock can hide the wrong decision. Neither INT8 agreement nor two
biased language vetoes on a fragment establish a current instruction.

All 10,920 frames arrived on 80 streams. Peak observed age 104.93 ms,
maximum feeder lag 21.28 ms. CPU votes had medians of 10.10 and 8.70 ms,
p95 of 15.29 and 13.79 ms respectively. Over the clips, host, language
and speech workers used 38.64, 18.20 and 580.73 CPU seconds. Summed
sampled working sets peaked at 7,481 MiB including possible shared
pages. Minimum sampled available physical and commit headroom were
2,947 and 1,232 MiB. The 55 recorded slot resets took a median
228.32 ms and a maximum 343.10 ms. Process and endpoint checks passed
within the sampling limitations in the protocol.

Console .local/independent/cpu33/iparallel.txt. Local journal
parallel-1798517000392572400.jsonl SHA-256
3a8081ffdf1b1e0ecd26f9f8e556692a07b2dd6dc40d6d592872ae4e25bfe4ad.
Resource companion .resources.jsonl SHA-256
3db3e255be4838628a1144ab2ef8d4c1ca7a5f50ab658bce531dbed7f74f71d8.
The [Compass reserve](../compass/reservation.md) was disclosed only
after the passing aggregate.
