# Acting during Russian speech on this laptop

Review on 28 December 2026. All public pages below were read on that date.
No new inference, downloads, device tests or private data in this review.

**Follow-up.** The [D1-Omni-2B Windows measurements](../bench/omni/README.md)
now cover 72 separate Russian requests at four rates and 786 causal
cuts. The AMD NPU was active but the speech decision missed its
predeclared safety and latency criteria. The [CPU acoustic study](../bench/acoustic/README.md)
also found false proposals on 4/48 non-target cases at the strict
threshold, with only 1/12 positives producing a pair within 300 ms
of the initial clause. Feeding D1 both audio and the actual recorded
tab lists recovered 23/41 intended targets and proposed 9 unwanted
switches on 30 controls. The 303 streaming calls supplied no matching
pair on two fresh growing ASR revisions. None of those candidates
were permitted to act. The hardware uncertainty below refers to
the review before the runs.

## What has to fit

A 0–300 ms gap between clauses does not measure response time. Count the
first externally verified change from the end of the first actionable
clause and separately from the end of speech. Also count early changes
on withdrawn requests, incorrect targets, extra effects and complete goals.

* In [nine successful compound tasks](desktop-latency.md#earlier-studies-through-installed-027)
  the median remaining speech was 2,635 ms. A later extending transcript
  survived a median 164 ms. In a separate [installed replay](desktop-latency.md)
  all 20 early select-tab callbacks in the first six requests were stale.
* The [160 ms INT8 recognizer](desktop-speech.md#dynamic-int8-on-the-cpu)
  supplied an exact first clause with a word boundary before end of audio
  on 12/16 synthetic clips. Even among those hits the median delay from
  clause end was 574 ms. A meaningful shorter prefix can appear earlier.
  The reported 160 ms is an encoder setting, never an end-to-end guarantee.
* [Native Radeon decoding](desktop-latency.md#direct-native-decoding-with-concurrent-speech-and-input)
  brought the median first effect on successful short requests to 496 ms
  after speech with four early effects, but no early complex success.
  Cloned ASR forecasts and a trained text span detector also failed to
  supply reliable early decisions. Faster token delivery alone leaves
  recognition, grounding and revocation on the critical path.

## Two experiments worth separating

1. **One NPU decision on a short audio prefix.** The previous
   [2/13 result](next-results.md) used 600M with text.
   [Liquid's d1-Omni-2B](https://huggingface.co/LiquidAI/d1-Omni-2B)
   explicitly includes Russian speech and returns typed probabilities.
   The [XDNA 2 package](https://huggingface.co/FastFlowLM/D1-Omni-2B-NPU2)
   accepts in-memory audio on FLM 1.0.16 or later. Its authors measured
   median HTTP calls of 110 ms for four seconds of audio with three
   questions and 80–81 ms for a short text question on a Ryzen AI MAX+
   PRO 395 running Ubuntu. Windows on this Ryzen AI 7 445 remains untested
   for that workload. Try the isolated portable server with updates off,
   one bounded pending prefix and no actuators. Compare audio and matched
   text for a direct, present request to select an existing tab by subject.
   Record queue age, replacement cost, p95 through reply, placement and
   agreement with independent targets. Each clip may require a full pass.
   Device overlap and Russian self-corrections could erase the gain.
2. **Read the existing acoustic stream once.** Add a small causal
   classifier in a development copy of the CPU worker, consuming only
   already emitted [GigaAM v4](https://huggingface.co/ai-sage/GigaAM-v4)
   encoder frames, including frames without a new word. Compare against
   a final-frame readout. Supervise the earliest unambiguous prefix,
   continued validity and withdrawal separately on independent synthetic
   voices. [Heard Enough to Act](https://arxiv.org/abs/2610.34653)
   (10 December 2026 revision) motivates that labeling. Its 0.48 held-out
   tool-state macro-F1 and lead estimates conditional on correct calls
   leave considerable uncertainty. An academic lead time cannot establish
   safe execution on a desktop.

Both experiments should first score **every** premature proposal in shadow
mode. A proposal may prioritize existing work. It cannot authorize action,
replace a title match, suppress a veto, or renew an expired plan. Measure
how often an independently corroborated target and a current semantic plan
would still coexist after the new computation. Keep the 850 ms packet-age
bound and all final speech, scene, focus and postcondition checks.

## Why a direct replacement is premature

[Skydive-Neo](https://arxiv.org/abs/2612.36607) (22 December 2026) reports
313 ms to a first voice token with eight-way tensor parallelism and a 27B
backbone. Even four bits per parameter would require about 12.6 GiB before
buffers, above the [11.2 GiB available in the local comparison](desktop-engine.md#ordered-actions-28-december-2026).
[AmphionLive](https://github.com/AmphionTeam/AmphionLive) (16 December 2026)
reports a best 0.7 s from request end to full tool call on its macOS
demonstration. The [VoiceControl checkpoint](https://huggingface.co/AmphionLive/AmphionLive-VoiceControl-9B)
proposed four unwanted closes in five English negation tests. The smaller
[LFM3-Audio-2B](https://huggingface.co/LiquidAI/LFM3-Audio-2B) advertises
streaming and tools but omits Russian from its speech locales. None of
these sources demonstrates grounded, interruptible Russian Windows control
within 300 ms on this hardware.
