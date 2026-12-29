# Tab context preparation on the signed Vulkan worker

The [interleaved comparison](protocol.md) used 24 trials in each order
on separate workers. A was ordinary preparation, B no scratch warming,
C cumulative prefixes with checks for foreground demand. Eight of
eight triplets matched plan and choice hashes and were correct in
each order. Both workers also completed cancellation and reset.
One late warm send in C on the reverse order independently fails the
screen. The answer time also rules out both candidates.

| Order | Change | First token | Plan | Choice alone | Through choice |
|---|---|---:|---:|---:|---:|
| Forward | B minus A | -257 | -246 | +406 | +271 |
| Reverse | B minus A | -209 | -195 | +404 | +169 |
| Forward | C minus A | -140 | -142 | +207 | +97 |
| Reverse | C minus A | -96 | -99 | +154 | +105 |

Milliseconds, medians across the six fixed delays in each pass.
Separate ready controls for B cost 597/390 ms extra on the longer menu
and 396/309 ms on the shorter. C saved 51/94 ms on the longer menu
and cost 27/17 ms on the shorter. These controls grant an arbitrary
lead to the cache. Neither test includes audio or a visible effect.
Do not move time from planning to selection on this evidence.

Local summary.json files under .local/engine-lab

* prewarm-only-p99xizyu SHA-256 8aa3040888ab2af741035676f06538b3174738cce80f85ce11ef84463d510ed2
* prewarm-only-fvh0h93h SHA-256 b17f48bca7b7b372da1c493591bbcfd18a72d3e92f36dedfea3e725a43d16563
