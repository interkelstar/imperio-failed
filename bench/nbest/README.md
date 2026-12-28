# Streaming alternatives on shared GigaAM frames

This is a retrospective CPU diagnostic. It cannot issue an operation,
authorize a visit, read a real window or activate the microphone. Run
only with exclusive access to the test resources.

~~~powershell
& .\.local\py\python.exe -I -B -X utf8 bench\nbest\study.py --smoke
& .\.local\py\python.exe -I -B -X utf8 bench\nbest\study.py --measure
~~~

The inputs come from the already disclosed Arbor, Marquee and Mailroom
trials. Each original synthetic generator runs in a separate process.
Check the source generator, evidence journal and every played PCM
digest before inference. Exclude absent or incomplete input and count
repeated audio once. The smoke subset uses three Arbor requests. The
labels identify withdrawals and reported speech separately from positive
corrections. Asking for an absent fact is still a request. No label,
title, expected operation or original text is available to the decoder.

## Fixed comparison

Run the production 160 ms CPU encoder and punctuated RNN-T head with
dynamic INT8 linear layers. Keep the greedy decoder running normally
and tap precisely its input frames after any language fusion. Give a
second search over that same head up to four live prefixes per
expansion. Advance time on blanks and reuse the per-prefix recurrent
prediction. Sum alignment probabilities when a label history meets
again. Prune at each symbol and bound emissions by the model's limit,
requiring a blank to close each frame. This is approximate search.
The quantized joint network can use different activation scales for
batched alternatives and greedy frame windows. The head and encoder
weights are shared. There is no independent speech witness.

Report the greedy and leading search output, plus the optimistic
minimum word edits among the four retained hypotheses. That oracle
uses the original transcript and could never drive an application.
Compare a separate full-context greedy pass over the same PCM. Count
the exact last two words separately on repairs. That only measures
acoustic preservation of the ending. It cannot prove the intended
target, resolve an objection, or verify a correction in a window.

Treat hypotheses within a factor of ten of the best retained path
mass as plausible. These masses are conditional on pruning, not
calibrated confidence. Compare the existing lexical veto on the last
real packet, all four right-context packets, the flush and full-context
output against the same union extended by plausible alternatives on
the last real packet and at flush. This tests additional warning
opportunities only. The runtime has further constraints on revisions,
quotation, onset and eligibility for the extra pass. This test fixes
one release boundary per clip and does not run the session controller.

For live readings, exclude the last potentially incomplete word.
Compare the greedy prefix with the longest prefix shared by greedy
and all plausible readings. Count a clip with any matching prefix of
at least three words before the end of real speech. Separately count
clips with any wrong prefix, including those later corrected. These
overlapping counts measure recognition only. A matching prefix need
not specify a complete action. Also report the first live lexical veto,
which can appear on a partial word and disappear on a later update.

Use the measured greedy and combined packet service costs on two
virtual 40 ms clocks. Carry backlog between packets within each clip.
The extra time distribution includes the beam search on emitted
chunks, including release. Peak packet age excludes silent context
after release. The comparison omits IPC, competing desktop work and
execution. It does not imply installed latency.

Advance the additional veto to a prospective shadow study only if it
catches a missed withhold case, adds no vetoes on positive requests,
and does not reach 850 ms projected packet age. A better oracle alone
cannot justify replacing a transcript or relaxing an existing check.
