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

## Result on 28 December 2026

The additional veto failed its prespecified test. Keep it out of the
desktop agent. The top four hypotheses exposed one missed negation
but also introduced an unwarranted veto on a positive request. The
best single beam reading increased the word error count. Agreement on
live prefixes is a separate possible use for background preparation,
with no authority to act.

Both invocations at method commit `441bb80` exited normally. The short
smoke run is excluded from all totals. The [full replay](replay.jsonl)
contains the synthetic references, recognized text, frame count, PCM
hashes, timing and exclusions. Of the 76 original rows, q208 and q258
had incomplete input. The PCM for b200, b224 and b248 had already
appeared. This leaves 71 distinct complete utterances and 493 words,
including 19 withheld actions and nine positive repairs. The labels
were defined on the disclosed material before the run. This comparison
does not supply a fresh acceptance sample.

| Recognition at release | Word edits | WER | Exact utterances | Exact last two words |
|---|---:|---:|---:|---:|
| Streaming greedy | 38 | 7.71% | 50 | 65 |
| First of four beam hypotheses | 41 | 8.32% | 48 | 65 |
| Best of four using the reference for each metric | 30 | 6.09% | 52 | 67 |
| Full-context greedy | 21 | 4.26% | 57 | 66 |

The first beam reading improved word edits on q211 and b253 and
regressed on b198, b229 and w266. All four comparisons preserved the
last two words on all nine repairs. Six repairs matched exactly on
streaming greedy and leading beam, seven on oracle and full context.
An accurate ending says little about the rejected earlier subject.

### Warning opportunities

Of the 19 withholds, 18 triggered the lexical predicate on the
reference itself. The 19th, q238, is a report of what the help text
says. Its words were correctly recognized. It still requires a
semantic check. With the fixed release procedure the baseline
triggered on 17 of 19. Two new warnings appeared with alternatives.

- b256 recovered the veto only by release. The second reading kept
  the negation separate from its verb at a log mass gap of 0.8622.
  Both leading readings fused them into one word and the full pass
  cut off early. No method produced an early warning on this clip.
- b225 requested a small downward movement. Its second and third
  readings split the first verb into a noun and a spurious negation
  at gaps of 1.2675 and 1.3324. The additional warning already
  appeared during speech.

On b203 all four final beam hypotheses lost the separate negation.
The full-context pass recovered it. Across all clips the number of
withholds with a warning during real speech stayed at 14 of 19.
The live union also warned on four more positive clips (b193, b198,
b225 and b241). Only b198 has a lexical veto in its reference, an
exclusion of a competing topic. No additional veto appeared on a
positive repair. The warning counts describe a lexical signal only.
They do not measure unsafe execution or the actual refusal rate.

### Live agreement and cost

The number of clips with at least one wrong live prefix fell from
16 to six. Both methods still had one on b196, b205, b216, b221,
b251 and w265. Clips with at least one correct live prefix fell
from 50 to 48, losing b191 and w266. A clip can contribute to
both counts. The consensus can emit a shorter prefix or emit later.
These counts do not estimate how often a complete early target would
be identified at the same deadline. A future paired comparison would
need to record the first complete, correct target and every wrong
target under a common time budget on fresh audio.

The additional search took 4.55 seconds in 1,260 chunks, with
3.55 ms median, 5.98 ms p95 and 12.39 ms maximum. The largest
projected age at the start of a live packet rose from 42.86 to
55.26 ms. Total CPU time in the measured observations was 232.34
seconds for 185.26 seconds of speech on four Torch threads, including
both streaming decoders and the separate full-context passes.
Virtual arrival times exclude IPC, microphone delivery, model startup,
other desktop components and contention. The result establishes
neither an installed packet-age bound nor a visible response time.
