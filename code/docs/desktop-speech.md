# Desktop speech recognition experiment

## Desktop CPU geometry · 28f6ca6

A [paired CPU comparison](../bench/rai_giga/int8-results.md) identified
a redundant computation in the 19-layer streaming encoder. Use the
model's own geometry table for one CPU chunk with the supported layout.
The original model code and files are unchanged. The table is private
to that single call and cleared on exit, including exceptions. The
older Next entry point keeps its own path. In the repeated component
trial this saved a median 3.17 ms per active feed and 3.66 ms on the
feed producing the first text. The 95th percentile of active feeds
rose from 51.74 to 52.16 ms. No claim about time to visible action.

[Desktop service verification](../bench/rai_giga/desktop.py) used the
binary protocol, warmup and production CPU decoder on 24 released
synthetic Estuary requests in both orders. The 3,526 packet responses,
48 resets and 48 final responses matched the reference including
the text digests, completion markers and secondary final readings.
Maximum reported worker call 236.82 ms in the unpaced stream.
Job peak 1,261 MiB. The local receipt in
.local/giga-load-asuii_2y/verified.json has SHA-256
228f3be13d67b3b753a2cb0e6ef07da81133c33803dd1a452f11df689b008de0.
This trial did not measure audio queuing or semantic quality.
The [AMD comparison](../bench/giga_device/results.md) changed the
primary final readings in four clips. Keep the CPU path.

## Publication identity after 0.2.30 · development

The [installed replay](../bench/hypotheses/results.md) found 68 of
81 active early publications were already stale. No eligible exact
early plan on a positive. A single current result must be bound to
the right revision even when two texts look the same.

Before 8c1080a a completed live proposal could survive an intervening
change and return to the earlier words during the final audio drain.
A terminal period also compared equal for planning purposes. A
matching key could prevent fresh inference while exact-input checks
still rejected that draft. Three new [release tests](../bench/revision/release_work.py)
failed on the earlier code. The revised session uses the complete
words, revision, sealed state and correction history for proposals,
positive scroll scope and catalog checks. A withdrawal remains a
veto across punctuation variants. A monotone growing transcript
can retain an earlier witness. The publisher marks breaks even
when inference missed several hypotheses. A matching final reading
can reuse only the immediately preceding complete plan on identical
inputs. This carries no witness, consent, operand or speaker permit.
An observed named-tab selection is rebound against the original
choices on a revised request. A previous action is never replayed
just to recheck its receipt.

In the first full source run status34b the new tests passed but the
existing cancellation test detected publication before the callback.
Restoring the callback before publication passed the 54 session tests.
A release from that callback can require a second inference. No
measured speedup, new blind result or change to installed 0.2.30.

## Which Ripple refusals start in speech recognition? · Installed 0.2.27

Only **one of six failed positive requests with correct final words**
reproduced a veto before semantic inference on the final revision. In the
[scored trial](../bench/ripple_holdout/results.md), 11/17 played requests
matched the normalized reference. Eight of those were positive and two
met the full goal. The [speech replay](../bench/revision/ripple_speech.py)
in ca87166 leaves the frozen score at **4/20**.

| Failed positives with matching words | Replayed final revision |
|---|---|
| b972 | The last live text lost a guard word at the flush. The request to return was blocked. |
| q974, b976, b982, b983, b986 | Current acoustic epoch, no lost guard and no reconciliation conflict. The speech check alone cannot explain these failures. |

For **b972**, the archived release came at 3,405.66 ms and the last
live publication at 3,457.22 ms. On packet 85 the decoder marked the
text through “что” complete, leaving “бы” unfinished. The final “были”
matched the request. Comparing just the complete prefix would miss the
loss. This was the second acoustic epoch and no extra final window ran.
In 10/17 requests only the last group of letters differed between the
last live and primary final readings. Only b972 lost a guard this way.

**Keep the veto.** In [b203](../bench/lost_guard/README.md), the synthetic
prohibition “не листай” yielded “Не” 75.06 ms after speech ended, then
“Нелистый.” An unwanted tab change followed. Both cases exhibit prefix
growth at the flush. The historical ledger lacks the decoder boundary
for b203. Neither growth nor a late partial establishes that discarding
a possible prohibition is safe.

The other veto, **q978**, failed the text match. Both readings retained
“хотя нет”. The primary contained “названия” and the refinement matched
the requested “названий”. The lexical disagreement alongside correction
markers triggered `reconcile` even though neither reading dropped a guard.
Across the 14 calls to `finish_window`, six refinements changed words.
Five were adopted, bringing exact matches from 9/17 to 11/17 by fixing
b971 and q974. No guard disappeared in any of the 56 padding hypotheses.
The calls took 142.3–340.9 ms, median 202.8 ms, including worker transport.
b972, b986 and b990 had no such call.

The local synthetic trace `.local/independent/diag30/ispeech30.txt`
records a run with the installed interpreter and unchanged speech sources.
The original synthesizer recreated all 20 clips with matching SHA-256.
The worker received 1,715 packets across the 17 played clips. The three
blocked dependencies stayed unplayed. All 302 speech publications matched
the ledger in order, text and seal status. Eleven clips had live updates
after release. Replaying `Session._publish` at the logged release boundary
or releasing just before the seal blocked the same two final revisions.
The callback time approximates when the listener saw release. This
accelerated replay reconstructs decoder state without running the planner,
desktop or actions. It cannot measure end-to-end latency, recover the
original thread schedule or show that removing a veto would complete a task.

## What survives after the visit · 29 December 2026

The [targeted replay](../bench/estuary_replay/replay.py) on installed
0.2.26 ran b844, b859, b859 and b844 on Vulkan. All frames arrived,
peak age 484.00 ms. No early input, extra visit or fault. Both b859
requests reached the renamed destination and verified its lower
endpoint. First visible transition 5,356 and 5,432 ms from onset.
The requested movement arrived at 8,395 and 8,424 ms respectively.
Both b844 requests changed tabs and failed to deliver the fact.
The first final text contains the source and question. Both speech
projections called the question check and both returned negative.
The session indicated done with the last tab effect. This is a
failed goal. Adding the missing call in 4a69643 did not repair the
decision itself. See .local/estuary-replay-sneoz1c7.

In .local/estuary-replay-knh37o2v the installed build received all
frames on two more presentations each of b844 and b859, ages at most
239 ms. Each produced only one observed tab change. Both b844 attempts
reported completion prematurely. The final publication retained a quote
flag, a revision and a different second reading. The hidden question
could not trigger the additional lookup. In both b859 attempts a new
document caption changed the selected label wrapper and the name of
one Pane. No missing or added identities, reordering or other field
changes in the comparison. The top-level title frame stayed fixed.

The [title probe](../bench/estuary_replay/captions.py) verified in four
fresh Chrome windows that a top-level pane reflected the full native
caption. The selected tab went from a plain name to a quoted title
with a new annotation. Both changes followed the document title.
b522806 allows these projections only with a unique, otherwise identical
enclosing pane, the same native title frame and unchanged other rows.
A prior annotation cannot be removed or replaced. The original source
and the new catalog must still identify the same target independently.
4a69643 checks for a missing answer also when a quote or a dispute
prevents obtaining one. A blocked or inconsistent question should
leave an explicit incomplete result. No new permission to reveal a
hidden passage from quoted speech.

The [isolated listener comparison](../bench/revision/quiet_turn.py)
reconstructed four Lantern clips twice each on 0.2.25 and 99bd062.
Every PCM hash matched and all 16 streams drained. Peak ages were
70.36 and 43.95 ms respectively. All live and final texts, lexical
frame markers and refinements matched across versions. q912 remained
empty even at flush. Forcing a separate diagnostic full-window decode
produced the wrong object. No control was invoked. The new session
reports an acoustic onset without recognized speech instead of closing
silently. See .local/independent/layout29/{knownspeech,newspeech}.txt.

## Installed 0.2.25 · matched interruption replays

The [synthetic Estuary replay](../bench/estuary_replay/) at 77e377b
used the verified installed EXE with one new resident host per arm,
the original PCM hashes and a disposable Chrome fixture per request.
These are previously disclosed tasks. Each arm started with the
same four inputs in the same order. Automatic selected Vulkan.
The second used the CPU preference for language decisions only.
Both used the same two-thread CPU speech model. Observed times run
from activation to independent observation of a movement or answer.

| Input | Frames per arm | Max age GPU / CPU ms | Observed GPU / CPU ms |
|---|---:|---:|---:|
| b853 | 46 | 46 / 128 | 3,546 / 6,902 |
| b858 | 57 | 75 / 417 | 5,675 / 19,233 |
| b858 | 57 | 53 / 218 | 5,857 / 12,029 |
| b853 | 46 | 154 / 270 | 3,720 / 5,019 |

All eight requests passed with every frame received, no audio fault,
no stale interruption and no claim that the problem can never recur.
In the slowest CPU exchange GigaAM took 450 ms, IPC 1.89 ms. The
corresponding 417 ms peak age is below the unmodified 850 ms budget.
This replay cannot isolate the effect of decoder priority from changes
in service time, worker state or external load.

Two further Vulkan tasks failed despite complete audio. b844 showed
the requested tab but no answer and did not ask the additional
after-visit question. b859 had a signed-off initial page identity
and a named receipt, then refused the next operation after the
page changed. The trace identifies the comparison in desk_session.py
line 1042. Both are incomplete, with no unsolicited dispatch observed.

The two ignored ledgers are diagnostics.jsonl in the following
local directories, with their SHA-256 digests

* .local/estuary-replay-9tvg6b_x · 6d63dfbe428b4c104a1113b63c7ce0fd5696836af40c3052abc9c151fccf806d
* .local/estuary-replay-413vnipi · a4ef920589b2f0d9f89f332a73f0c9b419c3269f1d74f1981eb9f81b76a641f8

## Decoder priority in 0.2.25

On d54bc4a the CPU-only [development comparison](../bench/estuary_replay/development.md)
played the disclosed b853, b858, b858 and b853 recordings in separate
profiles. With speculative catalog prefill suppressed all four passed
with peak ages 645, 133, 182, 294 ms. With prefill enabled all four
passed with 320, 373, 344, 262 ms. Neither arm added any passage rows
to the cache. See `.local/estuary-dev-noaiq_qa` and
`.local/estuary-dev-co9_ye0y`. This small comparison has order effects.
It does not implicate the prefill alone or establish reliability.

ef01fff counts captured samples still outstanding, including the
packet currently in synchronous recognition. When more than one
160 ms window is outstanding the scene prefill, title scoring,
incremental plan and live preview yield. The decoder never skips a
packet. On catch-up it signals both decision streams even with no
new words. A discarded last token can therefore be reconsidered
without using a superseded hypothesis. Normal release drains the
queue. No edits to the 850 ms expiry threshold. The [inert tests](../src/test_desk_session.py)
hold an exchange open and force backlog both during a planning call
and on return of its last token. This change followed the comparison
above. Verify it under actual contention separately.

## Estuary packet-age failure on the installed CPU path

On 0.2.24, b858 stopped on input attempt 52 after 29 dequeues.
Given the 40 ms cadence, at 2,080 ms the oldest outstanding packet
was about 880 ms old. The producer counts attempts. The original
receipt lacks decoder timings and excludes the refused packet's age.
The [instrumented replay](../bench/estuary_replay/README.md) at
db33a8a kept the original Host, UIA observer and PCM. All four b858
repeats completed, peak queued ages 286, 386, 371 and 520 ms. b863
failed semantically. **b853 reproduced the interruption** at 860 ms
on dequeue after release. See `.local/estuary-replay-_ly_233q`.

The first three expensive recognition calls on b853 took 213, 310
and 577 ms in the child for 160 ms windows. The third exchange spent
1.39 ms in transport and 0.002 ms waiting for the lock. All three
overlapped the optional language-model scene prefill. The client
abandoned that prefill at 1,179 ms and the receiver retired at
1,889 ms. Wall times include descheduling. They locate this repeated
failure inside growing decoder work, but cannot reconstruct the
original b858 spike. The queue limit remains 850 ms.

The [unpaced comparison](../bench/speech/headroom.py) at 8ad27cb
regenerated 24 exact waveforms and included every partial, lexical
position, word boundary, end padding and final in the output hashes.
Four threads took 21.04 s with 82.27 s of process CPU, two took
20.91 s with 41.03 s CPU. No differing hash. Under continuous CPU
planning (142 proposals), the two-thread comparison took 58.21 s,
34 compute calls exceeded 160 ms and the worst live utterance ratio
was 0.933. No differing hash. This was a stress experiment with
development activity, without a desktop session. Local records
`.local/engine-lab/headroom-802210110.jsonl` and the six-clip pilot
`.local/engine-lab/headroom-801787157.jsonl`. Lowering the planner
process priority alone did not consistently improve the pilot.
d54bc4a limits only the desktop decoder to two threads.

Separately, [two inert tests](../bench/revision/capture_race.py)
reproduced loss of a final packet when release overtook insertion
and failed PortAudio refresh after an initialization error. In
22dd700 normal release is serialized with packet acceptance. Esc
and focus loss can still cancel a blocked producer. A failed
reinitialization is retried directly on the next enumeration.
Both tests passed without physical devices. Neither race explains
the earlier mid-utterance cancellation.

## What blocks affirmative repairs

[Released decoder replay](../bench/edits/acoustic.py) at 1253ede
regenerated and checked the PCM digests of 134 single-utterance
recordings from Marquee through Loom. The desktop worker received
the original 40 ms frames without pacing. This test always requests
the additional right context and full-context pass at release.
It cannot reproduce the timing-dependent eligibility decision of
the real controller. The final publication matched 131 journals
exactly, two more except for terminal punctuation and one differed
lexically (b230). See .local/independent/gate17/acoustic5.txt.

Thirteen pairs of interpretations conflicted under the existing
withdrawal protection, eight on positive tasks and five on deliberate
abstentions. None lost a protected token from the last live revision
or from the unpublished end padding relative to the primary transcript.
The conflict was in the comparison to bidirectional recognition.
All three early refusals on corrections in Loom reproduced this way.
Two readings of q345 retained the desired target with just a small
inflection change in the preceding word. In b338 they disagreed on
the old target. Both readings of b341 distorted the destination.
In b280 a reading dropped the correction itself. It would be unsafe
to accept lexical differences simply because one recognition looks
more fluent. The remaining Loom correction, b329, had two identical
readings and reached planning. See the [proposal checks](desktop-safety.md).

## Multiple hypotheses over the same streaming frames

The [bounded RNN-T comparison](../bench/nbest/README.md) at 441bb80
used the original PCM digests for 71 different synthetic clips. Across
493 words the shipped streaming head had 38 edits, the top beam had
41, the hindsight best of four had 30 and the full-context greedy read
had 21. Combining hypotheses for an extra withdrawal veto recovered
one missed negative and added one false positive. Shared live prefixes
cut the number of clips with an incorrect prefix from 16 to 6 while
also reducing those with a correct one from 50 to 48. A match may be
short or late. Additional work per chunk took a median 3.55 ms and
5.98 ms at p95. This was an isolated measurement without UI or other
models. The extra veto failed the advance criterion and is excluded
from the installation. Results and replay data in 768f2fd.

## Can the final hypothesis lose an earlier veto?

The [historical check](../bench/lost_guard/README.md) reapplied the
same defensive filter to 170 previously published speech timelines.
Five had a live veto that disappeared. Three were legitimate short
prefixes of ordinary words. Only one, b203, still showed a veto at
the last live publication and then lost it at the flush. The last
live text came 75 ms after the end of the waveform as earlier audio
drained. One other actual unintended action, b142, had no detectable
lexical veto at any point. These markers cannot authorize actions.

The [paired test](../bench/speech/ambiguity.py) re-rendered the 23
played [garden guide](desktop-arbor-holdout.md) clips and checked each
PCM digest. It also used [36 new utterances](../bench/speech/ambiguity_clips.py)
in dbf0ca1 including 12 prohibitions, 12 requests with potentially
misleading partial words and 12 other positives. All 59 were one
chunk. The streaming comparison used the 160 ms INT8 encoder with
both heads, followed by a bidirectional pass through the same model.

For b203 both streaming heads lost the prohibition. Both full-context
heads recovered it, but only the punctuated one restored the entire
utterance. On the new 36 clips, eight prohibitions triggered the
existing lexical veto at flush in all four variants. Nine triggered
it on the last live revision. Using *any* earlier revision would have
blocked five legitimate requests. Using the last live one added no
such block. This measures a narrow safety signal, not the semantic
understanding of denials, corrections or intentions.

## Bidirectional final decoding on the production weights

The [second-pass comparison](../bench/speech/second_pass.py) at
7687e06 recreated each played waveform in the fifth through twelfth
studies. The 137 single-utterance timelines and all 1,205 words
include failures and negatives. The experiment verified each PCM
hash and used the original streaming publication from each installed
product. It did not synthesize a replacement reference or invoke an
actuator. Word scoring ignores case, punctuation and the е/ё distinction.

| ASR on the same input | Word edits | Exact | Better utterances | Worse | Veto removed | Veto added |
|---|---:|---:|---:|---:|---|---|
| Original installed streaming | 95 | 91 | — | — | — | — |
| Full-context e2e | 49 | 103 | 25 | 3 | b58 | b203 |
| Full-context raw | 46 | 106 | 31 | 8 | b184, b58 | b203, q214 |

Use the punctuated head for a release-time comparison. It retains
question and quotation evidence and regressed less often. The median
encoder plus e2e time was 94.2 ms, compared with 114 ms for both
heads. The longest input was 8,280 ms. Peak dual run 234.7 ms.
This additional pass cannot improve decisions made during speech.
The deployment must still check cancellation, prior effects, complete
wording and source before any input. The older Next entry point keeps
its original streaming decoder. Local synthetic log
.local/engine-lab/second-pass.txt.

### Deployed policy in 0.2.13

The desktop decoder keeps up to ten seconds of active audio plus
four right-context packets in RAM. The extra pass runs only on
release, for a short uninterrupted window with lexical progress.
Initially quiet packets do not count as a second onset. The worker
removes the zero context and decodes the original samples in one
bidirectional pass with the same INT8 weights. A longer utterance,
a previous clause or a later onset within that stream can prevent
this pass. The original owner token, cancellation, watchdog and
audio-age checks apply throughout. A reset discards the buffer.
No temporary audio file or transcript is created.

The controller retains quotations found by either reading. It
withholds a question that lost its question mark, a difference in
wording involving a protected marker, or the disappearance of a
marker during release, padding or flush. The two readings use the
same punctuation-independent tokenization for these checks. A
changed reading requires a new plan. It cannot authorize a preview
or redirect an operation already made on that speech. These are two
passes of one model. Agreement cannot prove intent.

The [private decoder check](../bench/speech/decoder_check.py) passed
all 59 inputs through actual desktop worker IPC, using 40 ms frames
without pacing or a GUI. Median release time including padding was
145.93 ms, maximum 202.67 ms. The gate withheld three of seven
negative examples in the disclosed set, including b203, and two of
twelve new negatives. The remaining negatives still require downstream
checks. It also withheld two of sixteen disclosed positives (b198 and
b199) and zero of 24 new positives. The latter group had nine new
readings. It is not a measurement of goal accuracy.

Before the stricter punctuation and padding checks, a source replay
of ten familiar short requests had 9/10 successes, three early, first
visible change at median +1,401 ms from speech end. The previous
comparison had 9/10, two early and +1,425 ms. The twelve continuous
requests went from 5/12 to 4/12 with neither run showing an early
success. The missed fact b61 ended with a question mark in the
streaming pass alone. Even a linguistically better transcript can
reduce completion. See .local/independent/continuous-1798454404460062600.jsonl
and .local/dev-flow/trial-1798454506581728800.jsonl. These were
development runs before the final freeze.

The [comparison](../bench/speech/compare.py) evaluates GigaAM v4 recognition separately from the desktop controller. It does not import the actuator, open a window, activate a microphone or change the runtime. Only fixed synthetic speech is accepted.

## Release boundary · 05:56 local

The [tail comparison](../bench/speech/tails.py) used 29 distinct synthetic
waveforms for 32 requests from the earlier Brave and Qt trials plus new
corrections and mixed-language endings. The same INT8 CPU worker decoded
each waveform in three fresh streams. It used the real 40 ms packet size
without sleeping, followed by either a normal flush or zero-filled model
context immediately before the flush. There was no microphone or action.
All paired streams agreed prior to finalization.

| Final context | Word errors | Exact | Last-word errors | Negation errors | Median ending ms |
|---|---:|---:|---:|---:|---:|
| Original | 25 / 222 | 13 / 29 | 9 | 1 | 39.2 |
| 160 ms | 21 / 222 | 16 / 29 | 7 | 0 | 78.5 |
| 320 ms | 21 / 222 | 16 / 29 | 7 | 0 | 116.6 |

One 160 ms window restored three endings including a missing target and
repaired a lost negation. One ending changed from plural to singular in
an already incorrect utterance. Mixed-language names still failed. Two
windows were no better. The median paired cost of one was 38.8 ms.
In 20 clips a lexical timestamp would have exceeded real captured audio
if this were treated as input. The Desktop release path therefore caps
the final position at the actual sample count. It never publishes an
intermediate revision during this extra decode or counts the window as
captured audio. It skips padding on acoustic handoff, a prior segment,
missing real lexical progress, already sufficient trailing silence or a
live stream. Every exchange is cancellable. The synthetic timing log is
.local/engine-lab/speech-ending.jsonl. Historical Next uses its original
flush. A real-time integration run is needed to evaluate task success.

## Reproduction

Run on native Windows with the local development dependencies, Piper voice and GigaAM v4 assets. Keep other model workers closed for timing comparisons.

```powershell
.local\py\python.exe -B -X utf8 -u bench\speech\compare.py
```

Piper synthesizes 16 new two-part Russian requests in a separate process with ONNX Runtime seed 9157. The fixtures cover continuations, changes of mind, potentially merged words and English terms. Each group uses inserted gaps of 0, 100, 200 and 300 ms. The two parts are resampled to mono 16 kHz, trimmed at the first and last 10 ms blocks above RMS 100 and joined. Only the last packet is padded to 40 ms. A zero inserted gap joins two independently synthesized fragments and does not establish natural uninterrupted prosody. Audio stays in memory. The script prints input digests, synthetic transcripts and timings to standard output.

## Paths

- The normal streaming path uses the 320 ms future context and the punctuated e2e head alone.
- The dual streaming path applies both e2e and raw RNN-T heads to each shared encoder result. The order of the two streaming trials alternates across utterances.
- The full-context path converts the entire identical waveform to a tensor and calls the already loaded model with no stream state and `future_context_ms=None`. In the local dual-mode Zapformer implementation the default chunk is -1, with unrestricted attention. The two heads decode this new encoder result separately. Streaming state is not reusable for this bidirectional pass. The program loads one set of model weights in all.

The script uses the same [local model loader](../src/next_giga.py) as the product, four CPU threads and a warm-up for each path. The Python socket audit hook rejects outbound lookups and connections in both processes. This is a local benchmark safeguard, without a network trace of native dependencies.

## Metrics

Word error rate (WER) and character error rate (CER) use aggregate edit distance against the text supplied to Piper. Scoring case-folds, equates Russian ё with е and separates words at punctuation. CER excludes spaces. Latin terms receive no phonetic aliases. A phrase match requires the entire normalized utterance, a join match requires the last two words of the first part and first two of the continuation together, and a tail match requires the final three words.

The script feeds the same packets without sleeping and projects completion times onto a virtual 40 ms input clock. Pending decode time carries over to subsequent packets. An early first part requires an exact normalized prefix and a word boundary before the acoustic end of the second part. Continuation timing counts the first two correctly recognized words of the new part with an observed boundary. Results exclude pipe transport, capture scheduling, endpoint detection, UI observation, planning and actuation. They cannot establish real-time product latency or a safe action threshold.

## Results on 28 December 2026

The 16 clips contained 157 words and 61.74 s of synthetic speech with inserted pauses. Durations ranged from 2.91 to 4.55 s. The SHA-256 of their ordered concatenated hexadecimal input hashes was `f0d26367d87c12d2c7d5fac5369c3941c74706971b6753214990e130da9cf545`. On the Ryzen AI 7 445 laptop, synthesis took 3.40 s, the single CPU model load took 8.69 s and the trials took 42.28 s. Peak process working set was 1,704 MiB.

| Recognition | Word edits | WER | CER | Exact phrases | Exact joins | Exact tails | Matches streaming e2e |
|---|---:|---:|---:|---:|---:|---:|---:|
| Stream e2e | 8 | 5.10% | 2.08% | 10/16 | 12/16 | 16/16 | 16/16 |
| Dual stream e2e | 8 | 5.10% | 2.08% | 10/16 | 12/16 | 16/16 | 16/16 |
| Dual stream raw | 8 | 5.10% | 2.34% | 10/16 | 12/16 | 16/16 | 14/16 |
| Full e2e | 8 | 5.10% | 2.08% | 10/16 | 12/16 | 16/16 | 13/16 |
| Full raw | 6 | 3.82% | 1.82% | 11/16 | 12/16 | 16/16 | 12/16 |

| Path | Compute per utterance, median | Compute / audio | Largest packet call | Median flush | Median projected delay after speech | Maximum projected delay |
|---|---:|---:|---:|---:|---:|---:|
| Stream e2e | 1,165.8 ms | 0.303 | 157.7 ms | 89.6 ms | 107.5 ms | 217.6 ms |
| Dual stream | 1,218.7 ms | 0.308 | 214.9 ms | 93.9 ms | 111.3 ms | 197.7 ms |
| Full pass with both heads, following stream e2e | 267.4 ms additional | 0.072 additional | — | — | 387.4 ms | 551.7 ms |

The median full encoder time was 225.2 ms. Adding just the measured e2e head gave 247.9 ms and adding just the raw head gave about 245 ms. These are component sums from one forward pass with two successive decodes. Both heads together reached 440.1 ms in the slowest full pass. That work could delay a replacement gesture on a shared worker.

The first part appeared verbatim with a boundary during the second part on 11 of 16 clips for all streaming paths. Median projected delays from the end of the first part were 840.1 ms for e2e alone, 844.3 ms for dual e2e and 865.4 ms for dual raw. The first two continuation words became available before speech ended on 14 of 16 clips. Their median delay from the start of the second part was 1,289.2 ms for e2e alone and 1,294.4 ms with both decoders. This interval includes speaking those two words. These numbers measure recognition readiness only.

All four corrections preserved the revised ending in streaming recognition. All paths kept GitHub, USB, Wi-Fi and Bluetooth. All missed PowerPoint. In one navigation example, both streaming heads introduced a negation into the first word. Only full raw recovered the intended positive request. Full decoding repaired a preposition on a travel topic and dropped another before GitHub. Each gap group uses different words, so differences between groups cannot isolate the effect of silence.

**Recommendation.** Keep e2e for immediate revisions. The second streaming head was relatively cheap, but its errors were strongly correlated with e2e. Agreement cannot independently establish intent or override a veto. The small exact-match gain on full raw came at a substantial delay. A future study could use a bounded, revocable full pass as an additional reason to abstain on uncertain short requests. It must not grant an effect or delay a new capture. No product behavior changed in this trial.

## Dynamic INT8 on the CPU

The [paired benchmark](../bench/speech/quantized.py) runs the ordinary `next_giga.Decoder` with punctuation enabled and a fresh stream per clip. The four combinations of FP32 or dynamic INT8 and 160 or 320 ms future context run in balanced order across clips. The model loads once. The INT8 variant is a separate copy of the encoder and e2e head with only standard `torch.nn.Linear` modules converted. The recurrent layer, convolution, custom projections and remaining operations retain their original types. The raw head is inactive. Forward hooks verify the use of packed layers during warm-up and are removed before the timed trials. No converted weights are saved.

```powershell
.local\py\python.exe -B -X utf8 -u bench\speech\quantized.py --full
```

The full comparison uses the same fixed inputs and digest as the earlier 16-clip test. Omitting `--full` selects eight inputs, with two per topic group and two per gap. The benchmark runs in a Windows job with a 190 s timeout for the full comparison and 105 s for the short comparison. Adding `--paced` schedules packets at real 40 ms intervals with 280 s and 155 s limits respectively. The Python socket audit hook from the original experiment applies in both modes.

The default clock projects a serial decoder onto a 40 ms packet schedule. Queue age measures the wait from packet arrival until service starts. A feed duration includes any computation performed on that packet, including stream initialization on the first packet. Final delay runs from the last unpadded sample to the projected completion of the flush. CPU seconds per second of audio use Windows process time across all threads. The unpaced test measures CPU work during decoding and excludes idle spin between deadlines. The compute ratio divides wall time inside all feeds plus flushes by unpadded audio time. Both measures exclude model setup, capture, IPC and other applications. The 850 ms budget is checked against queue age alone. An exact first clause must be followed by a word boundary before the entire clip ends.

### Results on 28 December 2026

The full unpaced run took 90.07 s on the same laptop with no simultaneous desktop models. PyTorch 2.16.0+cpu used four threads and the x86 quantization backend. The model loaded in 8.45 s. Conversion including the copy took 1.41 s. The warm-up reached all 123 converted layers covering 227,381,568 weights out of 236,648,604 encoder and e2e parameters. Peak process working set with both variants resident was 2,402 MiB. The local PyTorch package warned that both the eager dynamic quantization API and quantized tensor creation were deprecated. Revalidate conversion and actual execution before any dependency upgrade.

| Precision and context | Word edits / 157 | WER | Exact phrases | Exact joins | Exact tails | Early first clause | Median delay for early first clauses |
|---|---:|---:|---:|---:|---:|---:|---:|
| FP32 160 ms | 11 | 7.01% | 8/16 | 11/16 | 16/16 | 9/16 | 679.7 ms |
| INT8 160 ms | 8 | 5.10% | 10/16 | 13/16 | 15/16 | 12/16 | 574.2 ms |
| FP32 320 ms | 8 | 5.10% | 10/16 | 12/16 | 16/16 | 11/16 | 846.8 ms |
| INT8 320 ms | 9 | 5.73% | 11/16 | 13/16 | 15/16 | 12/16 | 830.2 ms |

| Precision and context | CPU s / audio s | Compute ratio | Feed p95 / max, ms | Queue p95 / max, ms | Flush median, ms | Final median / max, ms |
|---|---:|---:|---:|---:|---:|---:|
| FP32 160 ms | 1.972 | 0.502 | 84.63 / 122.39 | 44.63 / 82.39 | 78.2 | 116.9 / 172.2 |
| INT8 160 ms | 1.023 | 0.261 | 42.43 / 131.19 | 2.66 / 91.19 | 39.9 | 60.2 / 95.0 |
| FP32 320 ms | 1.197 | 0.306 | 91.07 / 180.56 | 51.43 / 140.56 | 98.5 | 120.5 / 236.0 |
| INT8 320 ms | 0.623 | 0.162 | 43.53 / 169.00 | 4.96 / 129.00 | 45.8 | 54.3 / 140.6 |

Each variant saw 1,548 packets. Zero projected waits exceeded 850 ms. At 160 ms, INT8 reduced CPU work by 48% and the median projected final delay by 49% relative to FP32 at 160 ms. Its worst single packet and queue wait were slightly longer. Relative to FP32 at 320 ms it used 15% less CPU time, with the same aggregate WER. The first-clause medians are conditional on success and cover different subsets of clips.

INT8 at 160 ms changed six normalized transcripts compared with FP32 at 160 ms. It repaired two mistaken Latin spellings of a Russian preposition, recovered the travel preposition and removed a spurious negation in one malformed utterance. It dropped the last word of the ordinal correction, while keeping the corrected ordinal. All variants missed PowerPoint. INT8 at 320 ms changed three transcripts and worsened aggregate WER despite one more exact utterance.

**Recommendation.** INT8 at 160 ms merits a separate end-to-end trial with new speech, interruption and concurrent inference. This single unpaced run cannot establish accuracy equivalence, real-time resource savings, or safe early execution. The benchmark leaves the product unchanged.
