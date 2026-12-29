# First reading on wake · retained speech worker

The [ABBA comparison](wake.md) passed the predeclared screen for a
separate integrated trial on development source
`8cd1a297cf2d47a2c77e05db04704bf486847b13`. With the question available
at wake, the three-slot prime saved **2.113 s and 1.995 s** through the
last reading check. B still took **11.58–12.71 s**. Both arms allocated
the same 15 physical slots and reservations. The comparison covered
one repeated synthetic question and contained no speech input, live
screen, answer display or installed-host interaction.

## Elapsed time

Milliseconds in presentation order. The differences are B minus A in
each mirrored pair. Cumulative times start at the request to reload the
language worker. A used the ordinary request, B set `waking=True`.
The original speech and encoder load preceded both.

| Phase or cumulative milestone | A0 | B1 | B2 | A3 | B1−A0 | B2−A3 |
|---|---:|---:|---:|---:|---:|---:|
| Language launch and sizing | 6589 | 6568 | 6179 | 5976 | −21 | +203 |
| Public prime | 5675 | 1748 | 1505 | 5303 | −3926 | −3798 |
| Ready after Resident.need | 12264 | 8317 | 7684 | 11279 | −3948 | −3595 |
| Monitor setup | 34 | 2 | 1 | 1 | −32 | 0 |
| First planner token from wake | 12522 | 8555 | 7913 | 11484 | −3967 | −3571 |
| Active reading checks alone | 2527 | 4394 | 3898 | 2297 | +1867 | +1601 |
| **Through last check from wake** | **14825** | **12712** | **11582** | **13577** | **−2113** | **−1995** |
| Erasure | 761 | 774 | 635 | 619 | +13 | +16 |
| Through erasure from wake | 15587 | 13486 | 12218 | 14196 | −2100 | −1978 |
| Unload | 640 | 611 | 592 | 576 | −30 | +16 |

An independent subtraction of the resource journal's request and
checks timestamps gives −2112.84 and −1994.50 ms. Removing the measured
setup interval leaves −2080.79 and −1994.22 ms. The raw client spans
from first request start to eighth response return reproduce the active
penalty to within 0.1 ms in both pairs.

The price after readiness is material. A processed 333 fresh and 852
cached tokens, B processed 904 fresh and 281 cached. The additional 571
fresh tokens came from the visible question, current fact, evidence,
scope, byline and line checks, respectively 125, 111, 58, 52, 117 and
108 tokens. Summed worker prompt time increased by 1862 and 1547 ms.
Generated-token time changed by −39 and +31 ms. Inquiry spilled to
scratch in every arm. The [previous comparison](results.md) found the
same cache loss when the question followed an action. Keep the scope
limited to demand after standby. This finding does not justify moving
the reading cost into ordinary use after a completed warm startup.

## Equivalence, process lifetime and resources

The recount compared all 32 stream rows directly with the pinned
`1-read` control and checked the control against the older signed
record. All eight physical slots in order (0, 8, 10, 13, 14, 6, 9, 1),
request bodies, logical routes, reservation vectors, terminal slots,
raw generated text hashes and returned answers matched. Parsed outcomes
also agreed. The maximum policy reservation was 5766 of 6144. Each
reader drained before its successor. Each erasure restored precisely
1, 0, 6, 8, 9, 10, 13 and 14 with matching public bodies.

One speech process stayed alive through the four language starts.
Each language process closed before the next request. The final record
shows five intentional terminations with exit code 1 and no surviving
descendant. All four language processes showed GPU activity. The
resource trace contained 540 samples and the per-worker GPU and endpoint
monitor recorded another 98. No external endpoint or guard trip was
recorded. Sampling has gaps.

Sampled summed private memory peaked at 8515 MiB. Minimum available RAM
was 1627 MiB. The 2272 reserve checks recorded minimum commit headroom
of 854 MiB. The separate resource journal captured **853 MiB** during A0.
The commit limit changed from 35130 to 36172 MiB during the run. The
smallest margins came during the first launch, so the four measurements
cannot establish a memory benefit from B.

## Recovery change after the freeze

`401367e83cc86b1a3aa1eb685da1718d1b7e8b26` subsequently bound wake
eligibility to the speech worker and encoder objects at request time.
If recovery replaces either while the wake is queued, a new language
worker receives full preparation. The [recovery double](../revision/waking.py)
checks the replacement case. The four measured wakes retained both
objects. No worker replacement or PCM was exercised, and these timings
belong only to 8cd1a29. Validate ordinary wake and recovery separately
on the updated runtime.

## Local record

All digests are SHA-256. The first three files are in
`.local/engine-lab/wake-read-_6fumsxe`.

| File | Digest |
|---|---|
| summary.json | `3b76d9d845b65299f6f56d78018ef7d88f88cfeb271943869e6886cbd59e6e7c` |
| profiles.json | `1a4f5a4eb305459f53d916e90234ca0ca264e05881b7126cea726643c7230197` |
| resources.jsonl | `616cf5c867f55e450d999dde7fad983e5fbbb3547f060780e248998a45cfd163` |
| .local/independent/wake35b/wakeRead35.txt | `6ed6f250a65dd863e72d51fa0bf21f0a9e8cc086b40e772b4cd41912c44082fb` |
