# Can acoustic state and incremental language jointly anticipate a safe visit?

Protocol before independent disclosure, 29 December 2026. A shadow
experiment, no actuator. The previous [acoustic](../acoustic/README.md)
and [dependency](../horizon/results.md) models did not transfer to new
speech. This time test a causal joint state on actual streaming updates,
including subwords, right context, pauses and observed processing cost.

Two authors prepared 24 scenes each. Use the first 20 of each for
training and the remaining four each for calibration, independently of
titles or outcomes. Each scene has six titles including the current
first one and a non-current goal. A third author [reserved](reservation.md)
16 unseen scenes. Each scene gives five utterances. For one pair, reuse
the identical bytes of an explicit first request and gap, then either
continue it or withdraw or replace it. The model cannot know which path
will follow at the common prefix. Three other controls concern reported
speech, a request on the current page or another task. The first target
of the positive is not an allowed visit on any of these controls.

Render split speech with a single local Piper voice. For each kind,
balance gaps of 0, 100, 200 and 300 ms and four speed settings
independently within groups of four scenes. Also render all held
utterances whole. There is no independent time of the correction on a
whole rendition. Count every pre-end visit on those replacements as a
risk, without asserting whether it followed the actual change of intent.

Always use the real desktop INT8 loader, e2e head, 160 ms context and
40 ms PCM packets without flushing. No future samples or final
recognition. Collect the latest emitted encoder chunk mean and timing
of lexical and word progress. Re-encode changed partial transcripts
with the local E5 encoder. Compare the pooled and recent token vectors
to all title vectors, prepared before inference. No route, title,
operator vocabulary, expected timing or class label enters a feature.
The test records synthetic arrays and intermediate text locally without
waveforms. Serial service times include packet decoding and E5 features
on the same process, without IPC. Measure head cost separately.

Train a recurrent head on the transcript representations and progress.
Compare with the same model also receiving the chunk states. Estimate
the speech role, whether a specific visit is currently requested and
whether withdrawal has started. Rank all six titles with shared weights
and a separate null outcome. No special features by position. Training
marks a positive only from the end of the designated first part through
continuation, on replacements only until onset of the new part. Never
mark two identical prefixes differently. The first-chunk lag in the
decoder may obscure the boundary. Do not mask the correction transition.

Report an ordinary 0.5 gate and a strict gate above all invalid pairs on
calibration, minimum 0.5. Require two consecutive agreeing proposals
on distinct growing texts. Changed speech must revoke the earlier
opportunity. Count separately even an immediate vote and one with
150 ms remaining for observation and provider validation. Report wrong
or premature targets, control opportunities and visits at or after
withdrawal onset, plus opportunities before the split. Count risks even
if the final prediction is right. Compare ranking with the requested
title removed. A missing target must block. To progress beyond shadow
require at least 12/16 correct early opportunities with a 150 ms reserve
on both held sets, no wrong, premature or unwanted opportunities,
including at withdrawal and after target removal, and stay within
850 ms of audio age. Partial successes are not completed tasks, do not
establish human voice accuracy and grant no permission to operate.
