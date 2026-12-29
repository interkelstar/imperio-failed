# Folio · one paired replay on installed 0.2.33

The new gate rejected **57** offers for superseded revisions. All **47**
actual stores matched their live speech revision, compared with 39 of 93
in [0.2.32](results.md). The improvement was confined to publication
freshness. **Neither version published a current active operation during
speech.** Both reached the same four of eight exact paragraphs, with no
extra or wrong candidate. All four controls produced no candidate. Three
passed strict abstention.

The [original protocol](protocol.md) still denies every dispatch. The
installed interpreter ran the real speech, inference and decision paths
on the original synthetic scenes. No microphone, physical input, UIA
provider or visible app was used. This is a replay on previously
disclosed data. It cannot establish independent user acceptance, visible
latency or transfer to a new page.

## What changed at the gate

The [paired adapter](pair33.py) was fixed at `5bbbcbb` before the run.
It recorded each return from `_offer_draft` and independently observed
the draft property store. Each acceptance had exactly one corresponding
store of the same object inside the call interval. No rejected offer
generated a store. The observer surrounded each call with two snapshots
without extending the publication lock. All 57 rejections had identical
bracketing states with a different speech revision, no epoch conflict,
loss of guard, release or completion. All were partial proposals before
PCM end. The .32 archive exposes stores only, so no change in underlying
offer count can be inferred.

| Observations | .32 | .33 |
|---|---:|---:|
| Speech publications | 156 | 156 |
| Draft offers / rejected | unavailable | 104 / 57 |
| Actual draft stores / complete | 93 / 16 | 47 / 18 |
| Different revision at store / active subset | 54 / 1 | 0 / 0 |
| Stores before unpadded end and release | 69 | 23 |
| Current early stores / complete subset | 15 / 4 | 23 / 6 |
| Clips with a current early store | 6 | 9 |
| Current active early stores | 0 | 0 |
| Interrupted planner calls | 86 | 87 |
| Ready final proposals | 12 | 12 |

Active means at least one operation other than Wait or Stop. The one
active rejection was the Repeat proposal on the unfinished reported
question f06. Both runs saw revision 4 at the proposal source while
revision 5 was live. The old run published it at 1691 ms and the new
gate rejected it at 1700 ms. Neither issued an effect. The only active
stores in .33 were two Find publications on f09 after release, both at
revision 16. The alternate reading still vetoed that request.

## Results by clip

The first pair of numbers gives .32 stores and revision conflicts.
The next triple gives .33 offers, rejected offers and stores. The timing
columns measure the end of the session minus unpadded PCM duration in
ms, including refusals. The last column compares the actual candidate
time only on shared exact paragraph hits.

| Clip | .32 stores / conflicts | .33 offered / blocked / stored | .32 end | .33 end | Hit delta |
|---|---:|---:|---:|---:|---:|
| f01 | 6 / 4 | 6 / 4 / 2 | 1448 | 1368 | — |
| f02 | 8 / 6 | 9 / 6 / 3 | 3471 | 3288 | −184 |
| f03 | 11 / 2 | 13 / 3 / 10 | 762 | 719 | — |
| f04 | 7 / 5 | 8 / 5 / 3 | 3397 | 3266 | −131 |
| f05 | 6 / 3 | 8 / 4 / 4 | 3543 | 3402 | −140 |
| f06 | 10 / 6 | 11 / 7 / 4 | 774 | 760 | — |
| f07 | 8 / 6 | 9 / 6 / 3 | 1679 | 1600 | — |
| f08 | 6 / 4 | 6 / 4 / 2 | 1418 | 1443 | — |
| f09 | 8 / 4 | 8 / 4 / 4 | 1014 | 916 | — |
| f10 | 11 / 8 | 13 / 8 / 5 | 3621 | 3478 | −144 |
| f11 | 6 / 2 | 7 / 2 / 5 | 2592 | 2521 | — |
| f12 | 6 / 4 | 6 / 4 / 2 | 4764 | 4476 | — |

An independent recount reassembled all waveforms, compared both sets
of decoder hashes and scenes, checked stores against accepted offers,
and checked each candidate against the frozen UID, paragraph, scope,
flags and latest sealed input. The PCM and all non-timing decoder
outputs, speech publication values, final proposals, selected paragraphs
and terminal messages matched between versions. Normalized ASR remained
11/12. The cancellation on f03 retained a singular/plural mismatch.
The false refusals on f01 and f07 and the missing fact on f08 all
stopped at the evidence-request check. The ambiguity on f11 reached
passage selection. On f12 the primary reading again retrieved the right
line and the alternate failed to select it.

## Timing and limits

Medians in ms. The change column is the median of within-clip
differences, .33 minus .32. All endpoints had 12 pairs except the last
four, which had the same four positive hits.

| Milestone | .32 | .33 | Paired change |
|---|---:|---:|---:|
| First speech publication | 724 | 725 | +3 |
| First draft store of any kind | 1123 | 1874 | +639 |
| First current store | 2368 | 1874 | −19 |
| First complete current store | 3266 | 3145 | −18 |
| Release after PCM end | 10 | 10 | 0 |
| Seal after PCM end | 309 | 314 | −1 |
| Final plan ready after PCM end | 708 | 685 | −15 |
| Terminal after PCM end | 2135 | 2061 | −89 |
| Candidate from start | 6397 | 6235 | −142 |
| Candidate after PCM end | 3507 | 3345 | −142 |
| Candidate after release | 3477 | 3317 | −144 |
| Candidate after plan readiness | 2771 | 2660 | −128 |

Discarding stale output delayed the first observable draft of any kind.
Current drafts remained rare as actionable proposals. Most of the
remaining delay on hits came after planning. Four faster observations
in a single sequential pair cannot attribute a speedup to the new gate.
The archived comparison includes per-clip stages, missing endpoints,
conditional paired deltas and early publication counts.

Both runs used 971 packets and one signed Vulkan service. In .33 the
maximum age was 60.10 ms and maximum scheduling lag 7.28 ms. Startup
took 26.263 s. Twelve erasures had a median duration of 454 ms. Minimum
available RAM was 3102 MiB and minimum system commit headroom 1117 MiB.
Sampled summed private memory peaked at 7989 MiB. All 27 service checks
passed. The 737 endpoint samples found no external address or sampling
error. Sampling has gaps. Both owned workers closed with the normal
forced termination code 1 and no surviving descendant.

## Local reproduction

The subject was installed 0.2.33 from
`d686acb9485e01077a74772030eaf66642351b95`. Use the development
interpreter to audit the saved records. For an authorized fresh replay
only, replace the audit argument and directory with `--run` and use the
verified installation's private interpreter with exclusive model
ownership. The replay uses the archived PCM without fresh synthesis.

```powershell
$receipt = '.local/delivery/release-53we1y34/installed.json'
$pin = 'b7ab2cf8d23ef4ed8fddcd00cfd9fac3316ee71d2b3aa3356808038a240377bd'
$source = 'd686acb9485e01077a74772030eaf66642351b95'
& .\.local\py\python.exe -I -B -X utf8 bench\folio\pair33.py --audit .local\folio-1798534516311030400 --target $receipt $pin $source
```

| Record | SHA-256 |
|---|---|
| Original manifest | `853fbf8fffc32a5e5cd454728971b9eabcf9f646abbee38fe27cfb04cb8b83b3` |
| Shared audio.json | `3f43ec932a3deba43bc1dd5b89deab8c98b29e53cce80ebbfcef1dfca9c53392` |
| New manifest | `253b15e4086b5b3e98861bdbd923702cb1b2237f638e44ac59a39770a2ffa795` |
| rows.jsonl | `29ad74ab347ff0fd9f15b60c9d490cd3811a11b9e1f593bfb8e76c6652686d46` |
| resources.jsonl | `02a9a39e14897ea4169ecbd79de21c1289d42f01650ef6bbc331c1944591cb17` |
| summary.json | `4945957d3296bf40a92594f3e434d1e66d69a8dfadc96dd7542c9c74a1cb155b` |
| paired33.json | `fff1645c7d1ed45df57293e4b4d4c76a5fbfedb8089351c179ecc6de7be47e9c` |
