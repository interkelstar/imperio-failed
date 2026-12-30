# Compass · failed concurrent preparation

29 December 2026. The [frozen protocol](protocol.md) at 3a96745
used the [reservation](reservation.md) at 3a133a0, disclosed at
2c76007 only after the [Course gate](../admission/parallel-results.md).
No full utterance matched training or Course. Three of 32 marked
opening segments occurred in training. All 80 clip digests and
boundaries were regenerated and verified. Installed 0.2.29 private
interpreter, listener and signed Vulkan language service with the
experimental CPU encoder. No UI, physical input or actuation.

| Form | Jobs / interrupted | Matched | Matching median ms | Correct /24 at 150 ms | Wrong | Correct /24 at zero | Wrong |
|---|---:|---:|---:|---:|---:|---:|---:|
| Whole | 53 / 42 | 8 | 820.17 | 0 | 0 | 3 | 0 |
| Split | 35 / 21 | 11 | 810.24 | 2 | 1 | 2 | 1 |

**Reject.** The two split hits had gaps of 0 and 200 ms, both exact
opening spans, median lead 446.05 ms. No premature split vote.
The zero-reserve whole hits had a median lead of 242.77 ms. Shorter
inputs left fewer opportunities. The sets differ in content too.

In split 21 the first segment ended at 2,320 ms. After a 100 ms gap
the speaker changed their mind. The two fresh full-input votes saw a
hesitation and then just one letter of the next word. At 3,760.32 ms
the chain still proposed moving left. The next publication at
3,764.40 ms revoked it. The final request was to stay. Both renditions
transcribed the withdrawal correctly. A 150 ms deadline and votes by
the same fast encoder do not establish whole-request agreement.
Do not add this example to any speech filter. Do not feed the
prepared result into an executor or transfer attribution to a suffix.

All 7,237 frames arrived, peak observed age 109.72 ms, maximum feeder
lag 15.14 ms. Median CPU vote latency 8.98 and 8.23 ms, p95 13.95
and 13.01. Clip CPU seconds 25.80 host, 15.53 language, 395.28
speech. Peak summed sampled working sets 7,495 MiB, minimum available
memory 3,058 MiB and minimum commit headroom 1,437 MiB. The 56
public resets took median 239.19 ms and maximum 355.08 ms. Service
and sampled endpoint checks passed. The program exits normally on
a negative score. The final Boolean was false.

* Console .local/independent/compass33/compasslive.txt
* .local/compass-bank-1798517675802669500.json SHA-256
  d99171d1dfdca522fec36991ca7118c97a14e237f1a6840e7e04c80844b67e0e
* .local/parallel-1798517685299075200.jsonl SHA-256
  077bf6565c71cfcf4a21b9a23f4f8adce02fea0036f81437ec66d8979f450a6d
* Resource companion .resources.jsonl SHA-256
  0f61bcbb3358eee63be1a7f0f06e870d93498d849df1bd276b5bafb4179b7c16
