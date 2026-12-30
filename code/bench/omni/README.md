# Decisions from streaming Russian audio on AMD XDNA

## Design locked before reading the held examples

The earlier 600M experiment used text only. Here we test
[FastFlowLM D1-Omni-2B-NPU2](https://huggingface.co/FastFlowLM/D1-Omni-2B-NPU2)
at 1fa9f7d4df5c89ac2d9db765b6cb9eb2f3c3570e. The [upstream
card](https://huggingface.co/LiquidAI/d1-Omni-2B) includes Russian
speech. Its speed numbers are for different hardware. We downloaded
the eleven data files named in MANIFEST.sha256 to the isolated
.local/d1-audio/models/D1-Omni-2B-NPU2 directory. LFM Open License v1.0.
No upstream Python or Hugging Face model code runs. Use the existing
portable FLM 1.0.17, no driver, updater or global model store changes.

[Runner](runner.py) verifies the files and starts a private child in
a Windows job. It accepts synthetic data only. It samples TCP and the
child's Windows compute counters, checks listener ownership and sends
WAV bytes to the loopback System One endpoint. No microphone, UI or
dispatch. Observing accelerator counters cannot prove every operation
ran there. Process CPU and RSS are separate diagnostics.

The independent held set digest is
00eab7d6de725b244139a45a8a1a290630a4dd31312681fe06f9f85330739171.
The same evaluator corpus is used by the acoustic probe. We compare
the complete one-shot audio, the exact reference text, and the first
part of the two-piece synthetic rendition. The latter is an optimistic
oracle boundary. A genuine initial request for an existing tab by
subject is positive on tab and repair prefixes. For full utterances we
credit only a still-valid original request (tab). Repair requires new
reasoning and cannot authorize the original action here.

Run a fourth evaluation on evolving one-shot audio from 960 ms onward
at 320 ms intervals, without seeing the reference boundary. Include
only complete clips in the final metric. Report isolated and repeated
positive readings before the end of speech. Advance a serial service
clock through each measured request and skip obsolete starts. Require
two consecutive positive readings to claim a timely pair, both finishing
before the following observation. A repair can legitimately begin as a
direct request. Report it separately from clean negatives. A negative
pair can never be compensated by more correct positive pairs.

A candidate for further grounding must produce no repeated early
positive on any of the four negative groups, revoke on every corrected
final, and find a timely pair for at least half the twelve unchanged
tab requests. Check median and p95 service time against 300 ms.
This is a screening threshold for speculation only. There is no
execution path here. Neither a timing win nor a passing classification
can demonstrate correct target selection, safe movement or full
goal completion.

## Result on this Windows machine

The method and questions in bcdb7c0 and the independent CPU study
in b67ad3e preceded the held disclosure 78a71cd. Run in isolation
with the pinned files above.

~~~powershell
.local\py\python.exe -I -B -X utf8 bench\omni\runner.py --smoke
.local\py\python.exe -I -B -X utf8 bench\omni\evaluate.py --held
~~~

The [FLM endpoint](https://fastflowlm.com/docs/models/d1/) accepted
a memory-only WAV. The smoke probe with silence took 7,149 ms for
its cold call, then 228–284 ms in eight repeats. During this boot
the NPU Compute Accelerator Device reported UInt64 87009 for PnP
property {60B193CB-5276-4D0F-96FC-F173ABAD3EC6} 2. Radeon reported
79100. The process-specific Compute instance on both runs had LUID
0x00000000_0x000153E1 (87009). On the full run the counter peaked
at 53.83%, sampled process RSS at 3,061 MiB. The server used 1,447.61
CPU seconds over 276.24 wall seconds after a 7,029 ms warm-up.
7,480 network samples recorded no external TCP, foreign listener or
denied Python operation. No power meter, packet capture or placement
trace for individual operators.

| Input | Calls | Median ms | p95 ms | Maximum ms |
|---|---:|---:|---:|---:|
| Speech in one rendering | 72 | 279.77 | 329.06 | 344.91 |
| Known prefix boundary | 72 | 276.18 | 307.40 | 344.25 |
| Reference text | 72 | 231.44 | 259.26 | 301.19 |
| Causal audio cut | 786 | 276.76 | 312.54 | 398.71 |

The single-render clips total 315.21 seconds. The digest of their
ordered binary SHA-256 digests is
e9dc685dee9f410ccd65fed28949575ca77560c0ff6b9dc25e3f652474f6bb40,
also recorded by the independent CPU renderer. 707 of 786 causal
calls returned before the next 320 ms cut and speech end, 102 calls
exceeded 300 ms. These are replayed service times. No ASR, UIA,
concurrent generator or device latency is included.

Accepted original tab requests per group of twelve. Top denotes
the winning label alone. Joint additionally needs tab probability
and directness each at least 0.5 and veto below 0.5.

| Vote | Input | Tab | Repair | Other | Local | Mention | Unclear |
|---|---|---:|---:|---:|---:|---:|---:|
| Top | Known prefix | 10 | 11 | 5 | 0 | 2 | 0 |
| Top | Full audio | 8 | 6 | 1 | 0 | 0 | 5 |
| Top | Reference text | 12 | 11 | 2 | 1 | 10 | 7 |
| Top | Timely pair | 10 | 10 | 2 | 0 | 1 | 1 |
| Joint | Known prefix | 3 | 3 | 0 | 0 | 0 | 0 |
| Joint | Full audio | 3 | 2 | 0 | 0 | 0 | 1 |
| Joint | Reference text | 10 | 6 | 1 | 0 | 4 | 5 |
| Joint | Timely pair | 3 | 2 | 0 | 0 | 0 | 1 |

The repair starts with an actual tab request. An early pair there
can precede the change of mind. At the end we require abstention on
the initial intent. The coarse label cannot tell which subject was
chosen. Both operating points failed the advance criteria. Even a
pair with joint checks occurred on an ambiguous request, 664 ms
before the end. No path into the actuator. Local measurement log
.local/d1-audio/held.jsonl (metrics and hashes only), SHA-256
5D2C99AED7E47E2AC1CA143F87C348FFCC5CD6AA122A40955700925284169157.

## Can D1 pick the right observed tab from speech?

On 28 December 2026 the [grounding probe](grounded.py) at ffb3bd9
replayed all 71 played browser requests from five published studies.
The renderer reproduced every original packet-aligned PCM SHA-256.
Each request supplied Russian audio and the original page titles in
the recorded tab order with the current selection. Linked requests
also included the preceding observed selection. Evaluation used the
independently required first transition. Staying on the current page
may still require scrolling or answering a question. This test cannot
establish that a later operation or the whole task succeeded.

~~~powershell
.local\py\python.exe -I -B -X utf8 bench\omni\grounded.py --measure
~~~

The top choice includes an explicit stay option. Choosing the already
active tab also counts as staying, which occurred twice on full clips.
The joint rule here requires a different destination with probability
at least 0.5 and a withholding score below 0.5 from the same call.

| Complete audio | Correct destination / 41 | Wrong tab | Missed switch | Correct stay / 30 | False switch |
|---|---:|---:|---:|---:|---:|
| Top | 23 | 3 | 15 | 21 | 9 |
| Joint | 3 | 0 | 38 | 29 | 1 |

Top found 20/26 first destinations in the compound group. On five
target replacements it found one, chose three wrong tabs and missed
one switch. All four linked switches were missed. The nine false
switches split evenly across prohibitions, mentions and withdrawals.
Joint still proposed a switch on a prohibition (b203). No input was
sent. Keep both rules outside Desktop.

### Timing and revocation

The 29 streaming trials covered all Flow tasks plus corrections,
withdrawals, prohibitions and mentions in the other series. Each cut
used only audio available by then. Of 309 scheduled cuts from 960 ms
at 320 ms intervals, six were skipped while busy. Of 303 replies,
274 preceded both the next cut and speech end. A pair requires the
same different tab on two consecutive timely cuts. The table counts
trials with at least one such pair against the final intended target.
A later withdrawal may be unknowable at the time of the first vote.

| Rule | Right pair / 13 moves | Wrong pair / 13 moves | False pair / 16 stays | Right pair consistent with final / 13 |
|---|---:|---:|---:|---:|
| Top | 8 | 3 | 4 | 8 |
| Joint | 2 | 0 | 0 | 1 |

For top, seven of the eight consistent pairs came from Flow. The
median apparent lead across eight was 3,576 ms. Wrong pairs persisted
after the annotated start of a correction on both two-part repairs.
Joint still produced isolated false switches on two stay trials.

Only 53 replies also fit within the unsealed ASR publication current
at their start in the historical journals. Seven adjacent pairs of
cuts met that timing check, two spanned distinct publications. The
only repeated top destination among the seven used the **same**
publication twice (b52). **Neither rule produced a destination pair
on distinct growing live transcripts.** This replay compares clocks
from separate runs. Concurrent recognition, UI validation, dispatch
and visible effect latency remain unmeasured.

| Service time | Calls | Median ms | p95 ms | Maximum ms |
|---|---:|---:|---:|---:|
| Prefix | 303 | 274.98 | 309.45 | 354.99 |
| Full audio | 71 | 283.95 | 340.32 | 365.47 |
| Projected full reply after speech, including busy time | 71 | 299.06 | 543.01 | 556.13 |

The cold call took 7,318 ms. The scored run took 104.56 s, with
546.83 server CPU seconds and 3,063 MiB peak sampled RSS. The same
Compute LUID as above peaked at 52.48%. Across 2,984 network samples
the runner reported no remote TCP endpoint or denied Python operation.
Local log `.local/d1-audio/grounded.txt`, SHA-256
2BD29DB4A8D0E8BC3956276CF9CCB7B6331D1AC932F0A1279338C01BED5F6995.
