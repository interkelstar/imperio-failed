# Next · NPU prefix experiments, 27 December 2026

Keep FLM prefix snapshots disabled in the host. **Zero of 30 scored calls with caching enabled reused any prompt tokens.** The server saved dynamic prompt state even with the minimum gain set to 4,096 tokens. A positive control achieved actual reuse and still took about 1.1 seconds to process one additional token.

## What ran

The test used the installed FLM 1.0.13 and Qwen3.5 4B on the Ryzen AI 7 445 laptop. The ten synthetic Russian sentences cover three information requests, navigation, creation of a blank tab and a prohibition. Each scored call asked for one option letter at temperature zero with thinking disabled, the three-tab option list and context 4,096. Only the intent classifier was scored. No capture, browser, input registration, actions or user traces were involved. The static prompt head used the options from b8dad5d and had UTF-8 SHA-256 `ca3f6fc973376d0226e1fac138c8b8c04f47c93f3664c1b9943cb4b11c6953f4`.

The [previous comparisons](next-results.md) found poor Russian selection accuracy for D1 and the smaller Qwen variant. MiniLM and E5 run locally on CPU and contribute relevance evidence after the speech decision. This probe held the language model fixed to isolate reuse of its expensive instruction prefix.

| Prompt and cache | Server ready, ms | First scored, ms | Warm median, ms | Warm prefill/TTFT, ms | Warm decode, ms | Correct | Final RSS, MiB | Compute peak |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ordinary, off | 5,826 | 1,572 | 1,531 | 1,178.9 | 169.2 | 9/10 | 4,411 | 86.61% |
| Ordinary, automatic | 5,004 | 1,521 | 1,504 | 1,169.7 | 160.5 | 9/10 | 4,469 | 83.92% |
| Ordinary, text prefill | 5,068 | 1,516 | 1,566 | 1,188.7 | 195.7 | 9/10 | 4,519 | 84.03% |
| Separate messages, chat prefill | 4,573 | 1,561 | 1,543 | 1,183.6 | 165.3 | 10/10 | 4,470 | 85.79% |
| Separate messages, off | 5,097 | 1,587 | 1,535 | 1,188.6 | 173.0 | 10/10 | 4,411 | 84.21% |

Each row used a fresh server, the same request order and uncontrolled OS caches. Warm columns are independent medians over calls 2–10. Client times include the listener ownership check, local transport and response parsing. FLM reported the combined prefill/TTFT and decode components. Separate prefill requests are excluded from scored timings. The small between-run differences cannot establish a speed advantage. Speech endpointing, destination lookup, dispatch and visible effects are outside these numbers.

The ordinary classifier interpreted the prohibition as a request for the other tab in all three runs. The independent speech veto remains necessary. The two-turn variant classified it correctly in both runs. One improved case on a small, repeated text set gives insufficient evidence to change the normal prompt. The unscored destination probe also returned the no-match option for a question about course duration despite the presence of a duration heading.

## Cache behavior

- All cache-enabled modes used two slots, 512 MiB and a minimum gain of 4,096. The ordinary prompts shared 154 tokens. The server recorded complete end snapshots of 169–174 tokens, including the synthetic speech. Each changed request missed. An immediate identical repeat of a separate destination prompt also missed because it was no longer than the saved prompt.
- A 1,520 ms request to `/v1/completions` supplied only the fixed instruction. The subsequent chat request reported no saved snapshots.
- A second design split the static instruction, constant acknowledgement and changing speech into separate messages. A chat continuation prepared the static portion in 1,324 ms. FLM saved 161 tokens. Only 153 matched the first scored prompt, and the snapshot was unusable. Following requests shared 167 tokens with each other and missed again.
- The positive control extended a single synthetic assistant message by one token. All three continuations hit the 161-token snapshot, with 161/162 cached tokens and no additional snapshot. The initial call took 1,275 ms. The hits took 1,123, 1,092 and 1,141 ms. Server-reported prefill/TTFT remained 999–1,042 ms. This control uses no user speech and measures cache behavior alone.

All five scored servers signaled NPU lock. Windows GPU Engine counters scoped to the server PID showed activity on the same compute adapter. The maxima above are interval samples collected between calls across each series. These measurements provide evidence of accelerator activity. Operator placement, power consumption, and a matched CPU or GPU comparison remain unmeasured. The earlier [Ryzen AI investigation](rai.md) covers a separate graph and runtime.

The process-tree monitor recorded 2,163, 1,424 and 272 TCP samples in the three runs, with zero observed external endpoints, unexpected listeners, unrelated loopback connections or denied Python attempts. Sampling can miss transient and UDP traffic. The child inherited the ordinary update-check and proxy restrictions, ran in a private Windows job and exited after each variant.

## Reproduction

Run sequentially from the repository root with no other FLM instance. The probe refuses to start another server if FLM is already active. The script prints timings and cache metadata for fixed synthetic inputs only.

```powershell
.local\py\python.exe -X utf8 -u src\next_accel_probe.py
.local\py\python.exe -X utf8 -u src\next_accel_probe.py --split
.local\py\python.exe -X utf8 -u src\next_accel_probe.py --control
```
