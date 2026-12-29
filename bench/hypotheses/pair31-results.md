# Paired installed Cirrus replay · 0.2.30 and 0.2.31

**Two partial first tools matched during speech on .31. Neither
became a complete matching proposal before the next revision.** The
same six of 20 positive requests eventually produced the exact ordered
tool categories in both runs. No action was attempted. This comparison
cannot establish visible latency, approval, a correct target or a
completed task.

The [frozen audit](pair31.md) reproduced the comparison file. A separate
recount joined each draft to the last speech publication at its timestamp,
checked the revision and epoch, reconstructed first-tool and route labels
from the disclosed deck, counted word edits and recomputed timing deltas
from the raw journals. The two versions used the same synthetic PCM order
and Vulkan backend. This is one pair on previously exposed clips.

## Why two suitable drafts yielded zero complete ones

`early_suitable` counts a current active draft with a matching first
tool on a positive request. It excludes quoted, indirect and guarded
readings, without running the executor's speech checks. A streamed callback
can meet this definition before the planner closes the sequence.
`early_complete_first` adds completion on that same current reading.
Neither early match had another proposal on its source revision.

| .31 clip | Expected | Source revision at ms | Partial tool at ms | Next revision at ms | Remaining ms | First complete match after audio end, ms |
|---|---|---:|---|---:|---:|---:|
| b2102 | back | 4 at 1365.52 | back at 1701.96 | 1739.28 | 37.32 | 697.15 |
| b2120 | tab, bottom | 27 at 5690.62 | tab at 6090.81 | 6176.37 | 85.56 | 1132.97 |

* **b2102** depends on a previous visit. At revision 4 only the start
  of a request to return was present. The replay supplied no navigation
  history, and Back is outside the early set in Session. On .30 the
  same revision's callback arrived 13.11 ms **after** revision 5.
  The .31 complete Back came on the sealed revision 12.
* **b2120** already had two current `switch` proposals on revisions
  9 and 15. Those failed the expected first category. The first current
  `tab` arrived 89.19 ms before unpadded audio end, without the second
  tool or a verified target. Revision 28 displaced it before audio end.
  The complete pair arrived on sealed revision 29. On .30 the last
  pre-end `tab` used revision 26 while 27 was already live.

For each current active draft, stop its clock at the earliest of a
different revision, release and unpadded waveform end. The median
remaining time was 64.46 ms on .30 and 70.56 ms on .31. The maxima
were 241.31 and 327.57 ms. Three and five drafts respectively had
over 150 ms left. Every one proposed the wrong first category. This
is a timing sensitivity, without a UIA cost measurement. The older
[key-only analysis](results.md) allowed terminal punctuation changes
and therefore measured a different interval.

The extra .31 key-only hit was **b2123**, an eventual withdrawal.
Revision 10 added a full stop at 2813.81 ms. At 2945.02 ms a complete
`switch` from revision 9 still matched the normalized key and epoch.
It was 131.21 ms late under exact revision identity. The paired scorer
correctly rejects it. A partial `switch` on revision 9 was current
for 64.02 ms. The final reading carried a lost guard.

## Coverage

Counts are assignments unless the row says clips. Partials and their
completions can be separate assignments on the same revision.

| Before release and audio end | .30 | .31 |
|---|---:|---:|
| All drafts | 197 | 185 |
| Active | 81 | 84 |
| Active and matching key plus epoch | 13 | 17 |
| Active and current including revision | 13 | 16 |
| Clips with a current active draft | 5 | 7 |
| Already stale among active | 68 (84.0%) | 68 (81.0%) |
| Stale complete route matches | 4 | 2 |
| Current wrong first tool on positives | 12 | 13 |
| Current active on controls | 1 | 1 |
| Current suitable first tool, including partial | 0 | 2 |
| Current active complete | 4 | 4 |
| Current complete with right first tool | 0 | 0 |
| Current complete exact route | 0 | 0 |

The four complete current early proposals in each version belonged to
q2108 (find), b2109 (find), b2114 (open) and b2116 (tab). Each had
a different expected first operation. Across the entire recordings
there were 237 and 224 assignments. The first usable active proposal
matched on seven positive clips on .30 and six on .31, losing b2120.
Its later correct partial explains how this measure can decline while
the number of suitable early proposals increases.

All 24 sealed, including the same five lost guards (q2108, b2115,
b2119, q2121 and b2123). Every available final sequence was identical
across versions. Readiness requires flush, the valid seal and a complete
proposal for that revision. The proposal was last in all 19 cases.

| Group, identical final results | Clips | Available | Active | First category right | Full sequence right |
|---|---:|---:|---:|---:|---:|
| Self-contained | 16 | 12 | 11 | 5 | 4 |
| History-dependent | 4 | 4 | 2 | 2 | 2 |
| Reports and withdrawals | 3 | 2 | 0 | — | — |
| Missing source | 1 | 1 | 1 | — | — |
| Self-contained read subset | 5 | 3 | 3 | 1 | 0 |

The six exact routes were b2101, b2102, b2107, b2110, q2117 and b2120.
b2122 matched the first tool but ended with find instead of read.
b2118, the absent source, still produced find. No binding was attempted.
The early active counts on the three negative clips were five and four,
and on the missing source eight and ten, all stale except the current
withdrawal partial in each version.

## Recognition and timing

The 2,663 decoder exchanges per run agreed after removing timing fields.
All 443 speech values agreed after excluding the new chain field, and
all raw seals matched between runs. Against reference, 13/24 normalized
transcripts matched exactly. Micro WER was 22/267 (8.24%) including
guarded seals and 20/215 (9.30%) on positives.

Values below are milliseconds. Subtract .30 from .31 **per common
clip** before taking the median and nearest-rank p95. Each listed row
has the same observed keys on both versions. First events are timed from
clip start unless marked after end. The per-run medians can move in the
opposite direction to the paired median.

| Event | n | .30 median | .31 median | Paired median | Paired p95 | Faster |
|---|---:|---:|---:|---:|---:|---:|
| First nonempty decoder response to audio | 24 | 731.80 | 724.73 | −5.76 | 5.50 | 19 |
| First published text | 24 | 731.88 | 724.82 | −5.75 | 5.54 | 19 |
| First nonzero formed boundary | 24 | 1045.99 | 1042.23 | −4.04 | 6.66 | 19 |
| First draft, including stale | 24 | 1410.45 | 1398.95 | −19.43 | 1795.81 | 17 |
| First suitable tool, including partial | 7 | 5077.10 | 4879.60 | −96.15 | −10.15 | 7 |
| First complete draft starting correctly | 7 | 5077.10 | 4879.60 | −121.66 | −42.14 | 7 |
| First complete matching route | 6 | 4428.68 | 4228.37 | −159.58 | −42.14 | 6 |
| Seal after end | 24 | 351.25 | 361.11 | −2.88 | 153.36 | 12 |
| Any ready final after end | 19 | 812.47 | 843.16 | −53.95 | 144.46 | 15 |
| Ready correct first tool after end | 7 | 991.92 | 870.25 | −121.66 | −42.14 | 7 |
| Ready matching route after end | 6 | 946.09 | 814.39 | −159.58 | −42.14 | 6 |

Only the first stale active timestamp changed availability, gained on
b2101 and b2105 and lost on q2108. The slowest paired first-draft
regressions were q2124 (+1849.17 ms) and b2115 (+1795.81 ms). On .31
only b2112 (indirect veto) and b2109 (wrong first tool) were ready
within 500 ms after end. No matching route met that threshold.

Both runs decoded all 2,527 scheduled frames. Maximum delivery lag was
7.36 / 20.20 ms and maximum packet age 103.34 / 87.08 ms. Neither
reached the 40 ms lag or 850 ms age limit. Minimum observed available
RAM was 2,847 / 2,626 MiB and commit headroom 542 / 533 MiB. Peak
summed sampled private memory was 8,646 / 8,652 MiB. Each run recorded
1,160 monitor samples, zero observed external endpoints or sample
errors and no surviving child. Both recorded exit status 00000001 for
each child at teardown. The audit requires recorded exits and cleanup.
The small headroom and single pair preclude a general performance claim.
Changes in scheduling or other modules cannot be isolated here.

## Evidence

* Baseline `.local/hypotheses-1798524072467166600/manifest.json` at
  685d5d4, SHA-256 `3ad2876689cc69393daecdd27f21f4e1c48ee08adb5874e54eeaada8138b5d5d`.
* Candidate `.local/hypotheses-1798528338568008300/manifest.json` at
  d4e3dcd1a7ec3aa44ed49147e1165ef0a8573ad5, SHA-256
  `f84b8795f67ba8b0dd15a90fdc5970f26db302b789615a296b67c0dfce21af23`.
* Candidate `paired31.json` SHA-256
  `0f9cc3247fdeb6bbfa06e53226ba9f606e7e3c3b66ee2c35b3b6402196b4d591`.
* Candidate `.local/delivery/release-w9yz8iiz/installed.json` SHA-256
  `b3cf9cab24b2d285e08dc4d9219edc747f7e19a11ea188c68c8af89ef9cf58ae`.
