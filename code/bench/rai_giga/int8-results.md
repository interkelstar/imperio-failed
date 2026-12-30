# CPU INT8 streaming ablation results

**Recommendation.** Test G first under paced desktop contention. It saved
3.66 ms on the paired median call returning the first text, improved that
p95 in both orders and added little ready memory. B gave the best overall
throughput and final-call sum but worsened the p95 of the first completed
prefix in both orders. Keep B as a separate candidate for a paced test.
Neither establishes a user-visible advance or a reliable rescore benefit.

## Evidence and independent recount

The [protocol](int8.md) was fixed at 54a1bdc. The first attempt failed in
the acoustic helper import before model load. Its import of run resolved
to the wrong benchmark module. After 45669d8 the complete rerun finished
with all eight supervised workers. No failed attempt contributed timings.

| Ignored local evidence under .local | SHA-256 |
|---|---|
| independent/speechcache34/gigaint8.txt | 4cc34d3c7c65883008e4bc15d1ec254cec829ad3497bcc14bc6687dfc6f28809 |
| independent/speechcache34b/gigaint8.txt | c2b907143e850f5ed663bcb0c8654241710f978b686c9da1bfb3b23c2f0fa90a |
| giga-load-9niyi9yn/verified.json | bd8236544f93ff31613aaec442e0899daffb8d089bf029dba38fbb8c68fa3b4a |

The recount verified the manifest digest and all eight labelled JSON
digests in its files map. It used the raw measurements.samples arrays
independently of the benchmark's summary and paired fields. Within each
order all event records matched after excluding only keys ending in _ns.
Each worker logged 1,763 packets including padding plus 24 finishes and
24 rescores. The first text and positive lexical marker always coincided.
The benchmark verified 3,526 timed packets per variant against the stock
reference including marker pairs, final transcripts, rescores and model
fingerprints. No transcript or audio was needed for the recount.

The separate forward-order audit of all four modes had matching SHA-256
digests for six ordered tensor sequences. They covered 2,850 projections,
8,569 layer outputs, 451 encoded chunks, 24,354 recurrent layer tensors
and 24 complete rescore outputs with lengths per mode. Geometry construction
counts fell from 8,569 in A and P to 902 in G and B. These are bitwise
checks on this synthetic workload. The reverse order had packet verification
without a second internal tensor audit.

## Service times

Mode A is the original worker, G shares geometry within a single chunk,
P reuses pre-scaled immutable projections and B combines them. Block 0
ran AGPB with forward clips, block 1 ran BPGA with reversed clips. Each
cell is median / nearest-rank p95 in milliseconds. Use sorted element
ceil(0.95 × n), counted from one. There were 403 live feeds with a chunk
and 24 clips per worker. For the last column, sum the four padding feeds,
finish and rescore **within each clip** before taking quantiles.

| Block and mode | Active feed | First text feed | First completed prefix feed | Rescore | Final call sum |
|---|---:|---:|---:|---:|---:|
| 0 A | 45.44 / 51.39 | 43.85 / 50.47 | 44.97 / 48.55 | 136.77 / 177.53 | 229.13 / 271.65 |
| 0 G | 42.19 / 54.47 | 41.12 / 49.85 | 42.07 / 48.93 | 138.00 / 183.82 | 229.33 / 269.76 |
| 0 P | 43.24 / 59.78 | 44.27 / 63.09 | 45.47 / 54.49 | 136.71 / 173.14 | 228.52 / 284.47 |
| 0 B | 39.84 / 53.44 | 40.54 / 55.28 | 39.80 / 55.58 | 139.21 / 177.27 | 222.11 / 274.60 |
| 1 B | 37.80 / 51.11 | 36.94 / 48.30 | 38.61 / 50.56 | 135.28 / 165.73 | 218.99 / 243.13 |
| 1 P | 41.15 / 47.58 | 40.36 / 46.01 | 41.50 / 45.32 | 127.74 / 174.97 | 222.26 / 263.52 |
| 1 G | 38.55 / 49.94 | 36.92 / 42.53 | 38.09 / 43.47 | 131.98 / 178.33 | 214.81 / 274.97 |
| 1 A | 41.67 / 52.44 | 40.83 / 54.00 | 40.81 / 45.68 | 137.42 / 180.08 | 227.93 / 281.56 |

The pooled p95 of active calls increased slightly from 51.74 in A to
52.16 in G and 52.34 in B. P rose to 54.59. The first text p95 was
54.00, 48.85, 54.97 and 53.03 for A, G, P and B. The first completed
prefix p95 was 48.55, 48.87, 54.22 and 55.58 respectively. Pooled
quantiles hide the forward-order first-text regression for B. With 24
clips per order the p95 is the second slowest observation.

### Same-event savings

Subtract each candidate's time from the corresponding A time within
the same block. Pool those deltas across both orders. Each cell gives
the median paired saving in ms and the count strictly faster. Positive
values favor the candidate. A difference of marginal medians can give
a different answer.

| Work | Pairs | G | P | B |
|---|---:|---:|---:|---:|
| Active feed | 806 | 3.17 · 653 | 1.19 · 506 | 4.62 · 646 |
| Whole encoder chunk | 806 | 3.12 · 664 | 1.24 · 511 | 4.62 · 653 |
| Middle stack | 806 | 1.59 · 666 | 0.75 · 544 | 2.77 · 706 |
| First text feed | 48 | 3.66 · 35 | −0.23 · 23 | 3.63 · 36 |
| First completed prefix feed | 48 | 2.55 · 38 | 0.46 · 26 | 3.41 · 33 |
| Rescore | 48 | −1.98 · 15 | 0.84 · 28 | 0.04 · 24 |
| Final call sum | 48 | 2.49 · 31 | 3.31 · 33 | 9.38 · 32 |

The rescore p95 was 180.08 ms for A, 183.82 for G, 174.97 for P
and 177.27 for B. G leaves the bidirectional path unchanged. Its slower
paired rescore illustrates run-to-run variation. For B, half the rescores
were faster and the sum over all 48 was 22.8 ms slower. B's paired median
final call saving was 11.49 ms forward and 8.88 ms reverse. Its final
call p95 rose by 2.94 ms forward and fell by 38.44 ms reverse.

## How early was the first hypothesis?

For each clip, count the 40 ms live packets through the first flagged feed.
All eight runs had identical per-clip sample boundaries. Of the 24 distinct
clips, first nonblank text required 520 ms of audio in 11, 680 ms in 12
and 840 ms in one. The first positive completed-character marker required
520, 680, 840, 1,000 or 1,160 ms in 1, 2, 12, 6 and 3 clips respectively.
The median input requirements were therefore 680 and 840 ms.

The timing gain is in processing the packet that produced the hypothesis.
The optimization does not move an acoustic boundary. The experiment
excludes capture waits, IPC, actual Session publication, planning and
screen effects. Adding a speedup for every prior chunk would overstate
the benefit in a paced stream.

## Resources

CPU and wall figures sum the two timed traversals. Private memory marks
give block 0 / block 1 in MiB. The whole job peak was 1,263 MiB in every
speech worker. Sampled minimum free commit was 8,001 MiB and available
RAM 9,659 MiB across those workers.

| Mode | CPU s | Wall s | Ready private MiB | After timing MiB |
|---|---:|---:|---:|---:|
| A | 93.30 | 47.62 | 643.62 / 643.28 | 788.02 / 791.24 |
| G | 88.88 | 45.37 | 643.74 / 644.34 | 792.11 / 791.68 |
| P | 92.44 | 46.99 | 647.45 / 648.85 | 772.88 / 772.39 |
| B | 86.88 | 44.34 | 647.98 / 648.79 | 772.20 / 772.35 |

B consumed about 4–6 MiB more private memory at readiness. Its configuration
step took 8.71–9.02 ms versus 0.60–0.63 ms in A. Allocator behavior means
that these private deltas need not equal the projection payload. The short
unpaced trial has two process orders and one set of clips. A next test
should retain the 850 ms packet-age ceiling, independent approval and
correction checks, concurrent planning, and measure first real publication
and first verified effect alongside feed and release tails.
