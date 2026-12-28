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
