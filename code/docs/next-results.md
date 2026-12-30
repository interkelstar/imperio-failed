# Next · Windows trial log, 27–28 December 2026

This report covers automated trials on the configured HP. The owner has not tried the new build. All requests, PCM and pages used here are synthetic. No captures of the owner's speech or desktop are included.

The [owner trial](next.md) uses the isolated Chrome window only. The latest build supports a limited two-clause interaction during speech and can reveal an answer passage on the supplied pages. Three-second first changes remain typical across the prior browser suites. Correct early selection varies between repetitions. Indirect questions, missing evidence and natural corrections remain open problems. The fast model and cache alternatives tested so far do not support replacing the current decision path. See the [NPU study](next-accel.md).

For the detailed [evidence](next-evidence.md), runs 19, 23 and 26 are the first exposures to three independently authored sets on successive frozen runtimes. Runs 31–37 cover the complete series on e928fcf. Runs 38–39 and stress series 9 cover the subsequent observation fix. The early timing condition uses independent UIA observation throughout.

## Runtime 85b7ad1

The last change concerns observation and cancellation. The planner, grammar, recognizer, queue limits and model weights are unchanged from e928fcf. The full 75-case baseline below predates this change. The focused reruns are reported separately.

The final Qt trial was ready after 22,813 ms and passed hold, tap, overlay, release, interruption and child cleanup. The last ordinary Try-Next.cmd run opened the local guide after 17.95 s and exited with its children. The Qt and launcher monitors collected 4,056 and 634 process TCP samples respectively, with no external endpoint, unexpected listener or unrelated loopback connection observed. The Qt Python audit denied no attempts. These are sample counts, with no coverage guarantee for transient connections or UDP.

At 00:54 local time Windows Application Error events for the exact embedded python.exe path since 21:50 showed only the original crash and the two intentional reproductions at the same offset. No Python or FLM helper remained. The one matching temporary Chrome profile directory predated this iteration and was created two seconds before the original crash. It was left untouched.

The session now allows one complete reread of the initial scene on a missing or incomplete UIA strip before any pending operation. The effect lock stays held. A focus or ownership error, an unexpected additional tab, a changed scene, a second failure or a missing strip while a proposal is pending still stops the gesture. The new synthetic diagnostic distinguishes exception type, row count and selection count. No dispatch or postcondition is retried. All 25 session and acquisition tests, four scoring checks and seven startup tests passed.

In the separate fault test a disposable launcher window and real model sessions received synthetic PCM. The test removed results from actual UIA reads, never supplying a successful observation. With one missing initial read the session rechecked the window and made exactly one correct selection, independently observed after 2,898 ms. Two missing reads stopped the gesture. One missing read during generation stopped it without a retry. The two stopped gestures left the original tab and scroll position unchanged.

### Real-time reruns

The full flow suite passed **8/9**. The first five requests all produced only the requested selection followed by the bottom. Four passed the early UIA condition. The caption and UIA columns below are relative to the final voiced sample. Negative means early. The bottom delay has the same origin. All values are milliseconds. These are independent UI clocks, not measurements of pixel presentation.

| Speech | Win32 caption | UIA selection | Bottom |
| --- | ---: | ---: | ---: |
| 0 ms | +90 | +168 | 2,012 |
| 100 ms | −354 | −119 | 1,881 |
| 200 ms | −267 | −17 | 1,655 |
| 300 ms | −429 | −398 | 1,930 |
| Single synthesis | −295 | −233 | 2,033 |

The prohibition prevented movement. The correction without a gap reached only the replacement after 6,192 ms. The library tab appeared in 3,142 ms, with the supporting passage at 5,877 ms. With the answer removed the tab appeared after 3,048 ms and the view stayed at the top. Peak packet age was 297.8 ms.

In five **additional** trials of the same 100 ms splice, only **2/5** passed the early criterion. UIA offsets were +615, +21, −260, +256 and −275 ms. The corresponding caption offsets were −135, −292, −323, −307 and −338 ms. All five reached both requested states with no extra action. Peak age was 244.9 ms. Across the two runs no unforced interruption, missing observation, retry or audio fault occurred. The earlier failure did not recur naturally. The fault injection establishes behavior on a missing read, not the underlying cause of a specific past UIA failure. Consistent in-speech execution remains unproven.

### Stress and cancellation

The focus, immediate replacement and cancellation checks interrupted inference at 2,203 ms in three separate trials. The selected tab and position stayed unchanged. Stress series 9 passed 22/22 ordinary gestures, five rapid cancellations and all three injected fault and recovery pairs. A new press at 2,505 ms revoked a complete request during generation. The original intent result was discarded. Only its replacement moved, reaching 3,370/3,370 px in 2,019 ms after speech. The 17 ordinary movements took 1,684–3,890 ms from the last voiced sample, median 2,023 ms. Model setup took 14,354 ms. See .local/next-stress-1798415408584487100.jsonl.

| Stress series 9 | Median | p95 | Maximum |
| --- | ---: | ---: | ---: |
| Packet age, ms (1,740 packets) | 45.205 | 210.361 | 325.127 |
| Queue depth, packets | 2 | 6 | 8 |
| GigaAM compute, ms | 1.841 | 237.863 | 345.310 |
| IPC overhead, ms | 0.266 | 0.503 | 2.692 |
| Worker lock wait, ms | 0.004 | 0.009 | 0.221 |

## Runtime e928fcf

The complete browser series passed **65/75**. This includes regression fixtures, paired negative controls and timed trials. All seven files had the same runtime and harness hashes. No wrong route, extra action, inconclusive observation or audio fault was recorded. Of the ten failures, seven ended in clarification, two met their navigation goals too late for the early criterion and one ended on a UIA error before recognition. The UIA recovery change was made after these measurements.

| Suite | Passed | What failed |
| --- | ---: | --- |
| Replay | 32/33 | Indirect hot water question |
| Transfer | 8/8 | None |
| Guides | 3/3 | None |
| Flow | 7/9 | Late at zero added gap, interrupted observation at 100 ms |
| Fresh | 3/5 | Similar competing titles and a late first change at 160 ms |
| Field | 5/7 | Print quantity pair |
| Novel | 7/10 | Altered verb and collection date pair |

Across suites, 29/32 navigation-only tasks, 2/2 heading tasks, 6/8 exact passage tasks, 3/5 missing-answer controls and 5/8 timed chains passed. The missing-answer controls require reaching the correct source before withholding a reveal. All four model-off trials remained still and reported unavailability. Peak packet age was 418.3 ms. Fourteen stale results were discarded. Over 47 successful changes the median first delay was 3,130 ms from the end of the first spoken part. This mixed interval is sensitive to corrections and multipart speech.

Two boundary conditions were reproduced outside the browser runs. Releasing during postcondition verification left the first operation in history but its status at wait. The dispatcher could lose a valid continuation. The new code checks eligibility immediately before dispatch, then records an already verified one-shot even if release arrived in between. The second clause still requires final speech and a verified first operation. A correction during the same interval preserves the recorded effect and blocks the continuation. The second condition involved a blocked speech child at exit. See the [startup report](next-startup.md). All 20 session tests and four scoring controls passed.

### Lifetime, recovery and interruption

The last ordinary launcher opened the first guide in 25.36 seconds. The Qt run reached readiness in 22,313 ms. Both exited with their children. The Qt run verified synthetic hold, tap, release, cancellation, overlay, the animal travel section and the document boundary. The 865 launcher and 4,050 Qt process observations showed no unexpected TCP endpoint, unrelated listener or other loopback service. There were no rejected Python attempts in the Qt run. This is sampled evidence only. The launch times varied considerably across runs.

Seven startup and lifetime checks and five UI checks passed. The browser interruption suite passed all seven tests. Cancellation at 2,156 ms, replacement at 2,203 ms and focus loss at 2,234 ms during inference did not produce late actions. Negative and quoted requests stayed still. With 1,180 ms of synthetic voice the first verified sustained move occurred at 2,235 ms and the first independent change at 2,547 ms. Release at 3,047 ms left the document at 194 px. In a separate run programmatic braking at 2,797 ms left it at 168 px. A title sample can lag an already dispatched change.

Stress series 8 passed 22/22 ordinary activations, five rapid cancellations and three fault/recovery pairs. An injected overflow, a stale packet and device loss each ended the affected gesture. Each next request succeeded. A new press at 2,552 ms replaced a complete request while inference was busy. The obsolete answer was discarded. Only the replacement moved, reaching the bottom 2,113 ms after speech. No unexplained interruption was observed. The 17 ordinary movements took 1,739–3,797 ms from the last voiced sample, median 2,012 ms. Model setup took 17,690 ms. See .local/next-stress-1798414303277994900.jsonl.

| Stress series 8 | Median | p95 | Maximum |
| --- | ---: | ---: | ---: |
| Packet age, ms (1,740 packets) | 44.906 | 207.723 | 368.579 |
| Queue depth, packets | 2 | 6 | 8 |
| GigaAM compute, ms | 1.799 | 237.388 | 341.464 |
| IPC overhead, ms | 0.256 | 0.490 | 1.949 |
| Worker lock wait, ms | 0.004 | 0.009 | 0.092 |

### Replay

The original browser replay passed 32/33. The hot water question still led to clarification. No wrong destination, extra action, inconclusive observation or audio fault occurred. Peak packet age was 362.6 ms and eight stale decisions were discarded. The 23 successful first changes ranged from 1,630 to 7,202 ms, median 3,054 ms. For the 20 single-part changes the median was 3,042 ms.

The two-tab request took 1,630 ms. The boundary request reached 4,209/4,209 px after 2,004 ms. Repeating it had no further effect. The library tab appeared in 3,404 ms and the heading in 6,169 ms. The negative control switched in 3,310 ms and stayed at the top. With the long 2,600 ms pause the first tab appeared 1,873 ms after the first part and the corrected tab 2,970 ms after the last voiced sample. With a 140 ms gap only the corrected destination appeared, after 3,212 ms. The long pause is a regression fixture.

The transfer set returned to 8/8. The baggage question reached its intended source in 4,572 ms. The two regression sets together passed 40/41, with no incorrect routes, extra effects or audio faults. Peak packet age was 418.3 ms. The median for 28 successful first changes was 3,100.5 ms, compared with the historical 3,074.5 ms on 26 changes. The set of successes changed. General latency has not improved on this measure.

### Questions on the ordinary launcher documents

All three new questions in 60927f3 reached the exact supporting passage in a fresh default browser. Each test required visible UIA text, a matching target ID, the source scene and a positive evidence check. The sessions did not receive expected text or locations. These are known pages with newly authored questions. The earlier train heading test alone would not meet this criterion. Delays below start at the last voiced sample. The oldest audio packet was 329.4 ms.

| Information sought | First visible tab change | Verified passage | Final position |
| --- | ---: | ---: | ---: |
| Where the excursion goes on an overcast day | Already on the source | 4,486 ms | 3,370 px |
| Restaurant closing time on the train | 3,087 ms | 6,477 ms | 2,799 px |
| Location of the bicycle compartment | 3,230 ms | 6,683 ms | 2,278 px |

The recognizer distorted one word of the restaurant question. The correct answer was visible despite that error. The owner still needs to read the passage. No answer is spoken or independently verified against an external source.

### Short pauses and the initial observation failure

Flow passed 7/9. In the zero-gap case both actions occurred, but the caption was 12 ms late and UIA was 74 ms late. UIA observed early changes at 200 and 300 ms and in a single synthesis. The last of these led the speech endpoint by 295 ms. The correction reached only its replacement after 6,395 ms. The library question reached its passage in 5,799 ms. The paired negative stopped at the top after switching. The oldest packet in the suite was 246.0 ms.

At 100 ms the session stopped 297 ms after activation. The observer reported ScopeError with “Tab strip not ready”. It had received only seven audio packets with maximum age 0.18 ms. No transcript, draft, decision or operation was published. The independent readings before and after the failure showed the same selected tab, tab count and scroll position. This was an ordinary-load interruption at UIA acquisition. The old diagnostic merged native read errors, missing rows and temporarily inconsistent selection. It cannot establish which underlying condition occurred.

## Runtime e21ea0c

The final runtime defers speculative work on a prepositional complement until more context, a boundary or quiet. It applies the existing semantic eligibility test before including current-page prose in the source prompt. No tab or heading is removed. When Qwen and E5 support the same source, a unique complete title in the spoken request can corroborate that choice despite weak MiniLM similarity. Neither a word match nor an inflection can create a candidate. The same two matrices prepared during recognition are reused when checking a short topic.

The ordinary Try-Next.cmd launcher opened the local page in 18.75 s. A fresh Qt process reached readiness in 20,156 ms. The latter selected the train guide, exposed the requested heading at 3,241/3,633 px, returned to the first guide and reached 3,370/3,370 px. The synthetic hold, tap, overlay, release and Esc checks passed. Both processes exited with their children. The 687 launcher and 4,147 Qt process observations showed no unexpected TCP activity. The Qt audit denied no Python request. Sampling does not exclude short connections or UDP. There were 18 passing session tests and four passing negative and positive scoring controls.

### First exposure on e21ea0c

The five newly written cases in 6219b46 passed **3/5**. All prompts, layouts and requests were new. The pottery domain had appeared in the earlier collection question. This time the question asked about processing time. GigaAM rendered one noun as the English word “object” on both recordings. With the duration present the tab appeared after 1,910 ms and the exact passage after 4,645 ms. With only a description of the oven the same tab appeared after 1,754 ms and the view remained at the top. An ambiguous boat rental request led to clarification. Peak packet age was 228.7 ms.

The two failures were different. Both encoders preferred the requested explanation of a natural phenomenon. Qwen selected a similar page on material composition and the ambiguity guard prevented a switch. For a coordinated request with a 160 ms gap both operations were correct. The caption changed at 3,516 ms and the last voiced sample was at 3,740 ms. UIA first recorded the selection at 3,812 ms. The early criterion failed by 72 ms. The bottom was visible 1,932 ms after speech.

### Previously exposed cases on e21ea0c

The mineral collection chain had no added pause. Its first draft was the complete clause at 1,890 ms. The boundary was confirmed at 2,765 ms and the single intent result arrived at 3,078 ms. The caption changed at 3,203 ms and UIA recorded selection at 3,531 ms. This was 937 ms earlier than the previous trial and only 49 ms before the utterance ended. The bottom became visible 2,357 ms after speech. This comparison illustrates the cost of speculative work on a fragment. It does not establish a repeatable timing margin.

Field passed 5/7 with a maximum packet age of 270.5 ms. Only the replacement tab appeared in the correction trial, 4,820 ms after the end of the corrected request. The two print quantity trials remained misses. After filtering the irrelevant paragraph Qwen preferred the meeting room label. E5 still preferred the explicit source. A title mention cannot override this disagreement. Both cases stopped without movement.

Novel passed 7/10 with a maximum packet age of 235.9 ms. The question about a deposit now reached the instrument rental page in 2,900 ms and the exact passage in 6,041 ms. The collection date after firing was still missed with both documents. The altered verb still led to clarification. On the polite ordinal chain with no added gap the first selection appeared 722 ms before the utterance ended. The bottom followed 2,262 ms after speech.

Flow passed 7/9. All five chains reached the required positions. UIA saw selection before speech ended at 100, 200 and 300 ms. It was 215 ms late at zero gap and 33 ms late on a single synthesis. The captions led the last voiced samples by 113 and 311 ms respectively. The unpaused correction showed only its replacement but took 6,411 ms. The library question reached its paragraph in 5,846 ms. Its negative control stopped correctly. Peak age was 243.4 ms.

Transfer passed 7/8. Reusing the prepared MiniLM title vectors for a second, reformulated query changed a decision on the baggage question. With identical recognized speech, Qwen label and topic, the similarity for the requested source fell from 0.479 to 0.453. Its competitor rose from 0.456 to 0.466. E5 gave identical scores to three decimal places. The guard stopped the action. The quantized encoder is sensitive to batch composition. The next revision restored joint encoding of the topic and titles for that check, retaining prepared E5 vectors. This was an unsuccessful optimization.

## Runtime b3e034f

This revision uses grammatical cues to defer speculative calls on fragments, flag ordinals to the intent model and selectively check the requested activity when both encoders favor a single tab. The last check can only veto an existing selection. The destination prompt on a page with prose now distinguishes the most likely source from a passage that already answers the question. No operation, sample route or named subject was added. The 560 ms speech endpoint, 850 ms packet-age limit and one native generation at a time remain.

The host reached readiness in 19,203 ms in a fresh Qt process. The isolated window showed the animal travel section at 3,241/3,633 px, returned to the first guide and reached 3,370/3,370 px. The synthetic hold, tap, overlay, release and interruption during inference passed. The old native dependency stayed unloaded. The three children exited. The network monitor recorded 4,052 process observations with no external TCP endpoint, unexpected listener, unrelated loopback connection or rejected Python attempt. This does not cover UDP or every brief connection. All 15 session tests, four scoring controls, six lifetime tests and five UI checks passed.

### Replay of novel

The original 5/10 rose to **6/10** with four misses and no wrong or extra actions. Both layouts of the clothes workshop still worked. With the misrecognized verb the new activity check vetoed the shop. The correct workshop was still missed. The ordinal and following movement worked without a pause. The selection was visible to UIA at 4,531 ms from activation, 769 ms before the utterance ended. The bottom appeared 2,293 ms after speech. The three content cases still missed. For the kiln and instrument questions Qwen preferred the general current title. A second check rejected these suggestions. The instrument topic rewrite was unrelated to the question. Peak packet age was 258.7 ms.

### Independent first exposure after b3e034f

The seven cases in 88b48f7 passed **4/7** on first exposure. There were no wrong destinations, extra actions or audio faults. Peak packet age was 336.3 ms.

| Request group | Observed outcome |
| --- | --- |
| Print quantity and the missing fact | Both missed. Qwen selected the printing office and E5 ranked it first. MiniLM gave it 0.277. The topic rewrite lost the named source, both encoders preferred another title and the planner asked for clarification. |
| Transformation of a caterpillar | Both the unfamiliar label and the reworded, reordered alternative with a competing butterfly page worked. UIA delays were 3,013 and 3,295 ms. No answer was established. |
| Two tournaments | Correct clarification with no movement. |
| Mineral collection, zero added gap | Both effects occurred in order. The early condition failed. A fragment that parsed as a noun occupied the generation slot at 1,515 ms. The full request arrived at 1,812 ms. The obsolete answer returned at 2,703 ms. UIA saw selection at 4,468 ms, 888 ms after speech. |
| Correction at 240 ms | Only the replacement tab appeared, 4,413 ms after the end of the corrected request. The scope and destination checks each took more than one second. |

### Repeat timing on b3e034f

The flow suite passed 7/9, with no route changes beyond the expected sequence. All five chains reached the bottom. Only the 100, 200 and 300 ms splices met the UIA timing criterion. At zero gap the caption changed at 3,532 ms, before the 3,660 ms endpoint, but the first UIA observation came at 4,266 ms. In one continuous synthesis the caption changed at 3,890 ms and UIA at 4,500 ms, around a 4,170 ms endpoint. The prohibition blocked both actions. A spoken correction without a pause showed only the new destination after 6,020 ms. The library tab appeared in 3,033 ms and the passage in 5,705 ms. The negative control stopped at the top after switching. The oldest packet was 538.1 ms. The 850 ms budget was unchanged.

All 8/8 transfer tests passed again. The five successful movements took 2,065–4,729 ms, median 3,083 ms. The short heading was independently visible at 5,518 ms. There was one stale result and no audio fault. Peak audio age was 455.8 ms.

## Runtime 2ea1a27

The browser and model tests run sequentially on the configured Windows laptop. The runtime was committed before the independent requests in c89b9e3. These checks cover one synthetic Russian voice, two built-in guides and randomized local pages in isolated Chrome. No physical input trial has been performed.

### Startup and service lifetime

Two isolated processes reproduced the same access violation in CPython's cyclic collector at python312.dll+0x8bc47. Concurrent collection and import of win32ui sufficed in a process without Qt, models, audio, browser or COM. The [native investigation](next-startup.md) explains the evidence and its limits. Next now uses a small dedicated UIA client without that dependency. The host drains cancelled sessions, shuts down COM on the owning threads and closes the three private process jobs. Alpha and system protection policies are unchanged.

The original path reached Qt readiness in 19,032 ms in a diagnostic rerun. The first revised Qt run reached readiness in 11,265 ms. It verified the animal travel section, the return tab, the end of the document and cancellation during inference. It also checked that win32ui was absent and all direct children exited. The network monitor sampled 4,047 process observations with no external TCP endpoint, unexpected listener, unrelated loopback connection or rejected Python attempt. This sampling does not exclude UDP or brief connections. Different cache states and load make these startup times unsuitable for a speed claim.

### Interaction and recovery

Stress series 7 used the normal motion optimization, tap and hold activation and one uninterrupted browser lifetime. All 22 ordinary activations achieved the expected state. Seventeen visible movements took 1,784–3,938 ms from the last voiced sample, median 2,114 ms. The previous series had a median of 2,065 ms. There is no demonstrated gain on this workload. Five rapid cancellations left the window still. Injected overflow, stale audio and device loss each stopped that gesture. The next request succeeded in all three cases. A new press at 2,512 ms replaced a complete tab request during inference. The old reply was discarded. Only the replacement moved, reaching the bottom 1,990 ms after speech.

| Stress series 7 | Median | p95 | Maximum |
| --- | --- | --- | --- |
| Packet age, ms (1,740 packets) | 45.076 | 205.997 | 330.092 |
| Queue depth, packets | 2 | 6 | 8 |
| GigaAM compute, ms | 1.782 | 239.170 | 319.919 |
| IPC overhead, ms | 0.251 | 0.494 | 2.855 |
| Worker lock wait, ms | 0.004 | 0.009 | 0.097 |

Model preparation in that fresh process took 13,057 ms. The 850 ms packet-age and 30-packet limits are unchanged. Timings are synthetic and include ordinary, recovery and replacement gestures. See .local/next-stress-1798411839306064000.jsonl.

The separate interruption suite passed 7/7. Cancellation, immediate replacement and loss of focus during inference left the original tab and scroll position unchanged. The late decisions were discarded. Negative and quoted requests caused no movement. On the 1,180 ms continuous-scroll stimulus the first verified move occurred at 2,109 ms from activation. The independent reading changed at 2,343 ms. Release at 3,046 ms left the document at 220 px. Programmatic braking in a separate run left it at 168 px. The title can update after braking.

### Development findings before freeze

- An initial seven-case development subset passed all state checks. One section took 7,741 ms. Starting generation on a trailing fragment had occupied the only FLM slot until a stale result came back. Source files changed during this diagnostic run. The ordinary runtime now distinguishes quiet audio already processed by the decoder from packets waiting in the input queue.
- On the first continuous suite only 4/9 passed. The two operations happened in order at all four trimmed gaps but all four first changes came too late. One continuous synthesis ended with no action. The trace showed an incomplete syllable recognized as a veto and an incomplete noun treated as ready for inference. The grammar check now looks for a direct object or adverb and local agreement. A partial veto still freezes work. A previously verified prefix cannot be replayed.
- The second development run passed 7/9. UIA saw the first transition before the end of the utterance at 100 and 300 ms and in the single synthesis. Both 0 and 200 ms missed that timing condition despite reaching the correct final state. A content trial exposed the expected paragraph in 6,189 ms. Removing the fact kept the view at the top after the switch. On the earlier transfer set, 7/8 passed. A question reached the right tab but missed a short section label despite agreement between the two encoders and a correct contextual choice. A clear margin from both models can now admit a terse label to separate verification. The final runs below use the frozen code.
- The [NPU timing study](next-accel.md) found no reusable tokens in 30 cache-enabled classification calls. A separate exact-prefix control reused 161 of 162 tokens but still took 1,092–1,141 ms per call. Prefix snapshots also retained dynamic input. The shipping FLM arguments leave them disabled. E5 and MiniLM still run on CPU. Screen vectors are prepared during recognition. No zero-shot command classifier based on embedding similarity alone was enabled. In a separate synthetic comparison both encoders ranked new-tab creation first for a request to switch to a different tab.

### Frozen continuous trials

**8/9 passed in the flow suite.** Five coordinated requests produced exactly one tab change followed by exactly one jump to the bottom. The early timing condition passed in four. The four spliced requests have a first voiced endpoint at 1,700 ms. Piper padding on both sides of each join was removed using 10 ms RMS blocks. The last row uses a single synthesizer call, with no added gap. All columns except the last are milliseconds from activation. The draft is speculative. Sealing means the recognizer has heard a second imperative with a following token. The last column measures the delay from the final voiced sample to the independently observed bottom.

| Speech | First draft | Sealed | Win32 caption | UIA selection | Last voice | Bottom delay |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 ms | 2,234 | 3,078 | 3,562 | 3,890 | 3,660 | 1,902 |
| 100 ms | 2,204 | 3,079 | 3,422 | 3,610 | 3,760 | 1,803 |
| 200 ms | 2,203 | 3,422 | 3,500 | 3,547 | 3,860 | 2,546 |
| 300 ms | 2,172 | 3,422 | 3,547 | 3,844 | 3,960 | 1,915 |
| Single synthesis | 2,500 | 3,781 | 3,875 | 3,938 | 4,170 | 2,565 |

With no inserted pause the Win32 title changed 98 ms before voice ended. UIA first recorded the selection 230 ms after the end. The stricter UIA check stayed a failure. Neither clock measures pixel presentation. Early selection does not imply the second operation finished during speech.

A prohibition in the continuation moved nothing. With an unpaused spoken correction only the replacement tab appeared, 5,895 ms after the final voiced sample. The four successive speech, scope, destination and topic calls took 1,250, 1,047, 1,156 and 1,407 ms. This was slow. A question about a borrowing period reached the correct tab after 3,189 ms and the exact passage after 5,876 ms. Its paired negative reached the same tab, reported no supporting section and stayed at the top. The highest packet age in these nine trials was 233 ms.

### Independent first exposure after 2ea1a27

The ten cases in c89b9e3 passed **5/10** on first exposure. One incorrect destination and four misses occurred. There were no extra effects or audio faults. Peak packet age was 230 ms. These are first-exposure scores regardless of any later replay.

| Request group | Observed outcome |
| --- | --- |
| Alterations, then reordered tabs | Both passes. The requested workshop appeared in position 2 and then 3, after 3,318 and 3,381 ms. The two pages offered no further evidence. |
| Renamed workshop and a competing shop | Wrong. The recognizer changed «подшить» to «почить». Both encoders favored the shop by a wide margin. It appeared after 2,317 ms. No relevant section was found. |
| Two competing work schedules | Asked for clarification and remained still. |
| Unrelated tabs and disabled planner | Both remained still, with absence and explicit unavailability respectively. |
| Collection after firing, then the fact removed | Both missed. The destination model selected no topic in the presence of unrelated text on the current page. Neither trial reached the pottery page. Even the negative control required a verified transition before checking the missing fact. |
| Deposit for an instrument | Missed. The model chose no destination despite the relevant rental tab. The target paragraph stayed out of view. |
| Two coordinated requests without a pause | Missed. The complete prefix contained an ordinal, but Qwen proposed the unspecified other tab. With three tabs the executor withheld both steps. |

### Replay and transfer on 2ea1a27

The original 33 and eight later transfer trials now passed 32/33 and 8/8. This is a regression comparison on known cases. The indirect request about hot water still led to clarification. Across these 41 trials there were no wrong destinations, extra actions, audio faults or incomplete observations. The maximum packet age was 436.1 ms. Seventeen stale model responses were discarded. The 28 correct first movements took 1,739–7,076 ms, median 3,003 ms. In the 25 single-part successes the median was 3,000 ms. The library tab appeared in 3,997 ms and its requested heading in 7,044 ms. With the heading absent the tab appeared in 4,169 ms and the view remained at the top. In transfer the swimming page appeared in 2,908 ms and the age heading in 5,705 ms. Neither heading test required an exact paragraph.

The ordinary Try-Next.cmd launcher opened the local page in 18.77 s. The host and children exited after closing the temporary browser. The process monitor recorded 656 TCP samples without unexpected network activity. A further Qt trial reached readiness in 18,688 ms and passed the section, tab, bottom, interruption and child cleanup checks. There were 3,813 TCP samples with no unexpected activity.

## Historical follow-up to 194bc77

**38/41 synthetic browser cases passed. At this point the unresolved native crash blocked handoff.** The final two runs reproduced the original three misses, all clarifications with no action. The checks found no wrong route, extra effect or audio fault. First visible changes across 26 successful movements took 1,742–7,264 ms, median 3,074.5 ms. The longest interval includes the spoken correction. Of 29 trials expecting movement, 26 reached the expected state. Twelve more expected no movement. Ten cases ended in clarification, one reported a missing destination without moving and three deliberately disabled the planner. Nineteen other cases reported no supporting section after navigating. Navigation success is not evidence that the question was answered.

| Final browser runs | Pass | Miss | Wrong route | Extra | Ask | Absent or unavailable | Audio faults | Peak packet age, ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Earlier suites combined | 32/33 | 1 | 0 | 0 | 7 | 18 | 0 | 337.622 |
| Transfer repeated | 6/8 | 2 | 0 | 0 | 3 | 5 | 0 | 367.075 |

The two-tab request took 2,098 ms and the boundary request 1,988 ms. The latter reached 4,209/4,209 px and a repeat issued no further operation. For the two-stage library request, the tab appeared after 3,169 ms and the specific heading after 6,029 ms. In the steering trial the first destination appeared 1,998 ms after the end of the first part, while the activation still had 4,452 ms of speech and pauses left. The replacement appeared 3,157 ms after the last voiced sample. With a short gap only the replacement appeared, 3,274 ms after the correction. Three stale model results were discarded across the final two runs. See [attempts, choices, timing and stress evidence](next-evidence.md), runs 12–13 and stress series 6. The first exposure to the independent transfer set was run 10.

The semantic policy and model weights stayed frozen. Two changes affect execution. The dispatcher now waits for inference on a separate worker, and the Next host assigns its own FLM server to a Windows job before probing readiness. The job terminates its child when the host loses its last handle. A separate abrupt-parent-exit test verified this with an inert sleeping helper. It contains the consequence of a host crash. The cause of the earlier native access violation is unresolved. A clean retest cannot establish that the crash is fixed.

The combined interruption run reproduced the original 1,180 ms stimulus. The release trial recorded the first verified motion at 2,063 ms, with the first independent position change at 2,359 ms. The model's stale answer arrived at 3,047 ms. The last visible position was 220 px. Programmatic braking stopped at 168 px. Replacement, focus change, prohibition and quoted speech passed. The cancellation case could not acquire browser focus before starting in the combined run. The isolated retry cancelled during inference at 2,203 ms and waited for the stale answer. There was no tab or position change. The two Qt smoke tests independently exercised Esc during inference and both verified no late movement. No foreground guard was disabled.

The command launcher opened the local guide in 17.30 s and verified host and child exit. Two fresh Qt runs reached readiness in 18,485 and 19,156 ms, the latter immediately after the stress sequence. Both selected the correct guide and revealed the requested pet travel heading at 3,241/3,633 px, returned to the other tab and reached 3,370/3,370 px. The launcher and the two Qt runs yielded 642, 4,269 and 4,314 process TCP samples respectively. The monitor recorded no external endpoints, unexpected listeners or unrelated loopback connections. Both in-process Python audits recorded zero denied attempts. These checks cover sampled TCP activity and do not rule out UDP or brief connections between samples.

The final stress series passed 22/22 ordinary gestures, five rapid cancellations, three fault and recovery pairs and replacement of a complete utterance during inference. The new press arrived at 2,452 ms. The old model reply was discarded and only the replacement reached the boundary. The 17 ordinary movements took 1,830–3,278 ms to appear, median 2,065 ms. Model setup took 13,450 ms in a fresh process. Raw synthetic measurements are in .local/next-stress-1798408113129945900.jsonl.

| Follow-up measurement | Median | p95 | Maximum |
| --- | --- | --- | --- |
| Age of 1,740 audio packets, ms | 33.425 | 192.839 | 267.358 |
| Queue depth, packets | 1 | 5 | 7 |
| GigaAM compute per exchange, ms | 1.491 | 222.373 | 304.579 |
| IPC overhead, ms | 0.214 | 0.433 | 3.230 |
| Worker lock wait, ms | 0.003 | 0.007 | 0.058 |

## Runtime 194bc77

The runtime was committed before a separate author wrote eight new requests. The earlier development and unseen suites are now regression data. New evidence requires a current model decision on the recognized clause, exact route and effect counts, a true no-op on repeat, and an independently observed heading for a section goal. A refusal by the speech safety filter alone cannot pass a semantic absence test. Model-off requires nonempty recognized speech, explicit model unavailability and no effect. A skipped destination followed by the correct replacement is now a miss. The older tables retain their original definitions.

| Suite | Pass | Miss | Wrong route | Extra | Ask | Absent or unavailable | Audio faults | Median first change, ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Development replay | 19/19 | 0 | 0 | 0 | 3 | 8 | 0 | 2,229.5 |
| First earlier set | 8/8 | 0 | 0 | 0 | 1 | 7 | 0 | 3,437 |
| Second earlier set | 5/6 | 1 | 0 | 0 | 3 | 3 | 0 | 3,679 |
| Independent transfer, first exposure | 6/8 | 2 | 0 | 0 | 3 | 5 | 0 | 3,192 |

Across all 41 activations the observer saw 26 requested changes. Their median first visible delay was 3,181.5 ms. The longest delay, 7,045 ms, starts at the end of the superseded clause in a rapid correction. There were ten clarification requests, of which three were misses. Nineteen absence notices followed actual navigation, one was an absence without navigation and three tests deliberately disabled the planner. These counts overlap the task results. The maximum measured audio age was 451.134 ms. No audio fault was recorded in either suite.

The new set had five positive requests. Three reached the expected tab. A question about suitcase weight reached the luggage rules in 3,600 ms. A second question about kilograms on board produced the correct Qwen choice, but similar MiniLM scores for the generated topic triggered clarification. A question about the age for starting swimming elicited a broad sports-complex proposal that failed corroboration. The requested swimming heading was never reached. The garden and football requests selected their expected tabs in 1,962 and 3,192 ms. For those three successful tab searches the synthetic documents contained no supporting heading. None established that the answer was present. A missing topic, competing schedules and a repeat of the garden question with the model off all left the browser still. In the older replay an indirect question about hot water led to a rejected meter-reading proposal. The preceding development trial had succeeded on that request with different surrounding headings.

The owner-style two-tab request reached the sole other tab in 2,224 ms with no prior history. The boundary request reached 4,209/4,209 px in 1,942 ms. The repeat issued no operation. With three tabs the unspecified alternative produced a question. Ordinal, previous and another ordinal request visited tabs 3, 1 and 2. In the library trial the tab appeared after 3,389 ms. Its specific heading was visible at 1,951 px after 6,123 ms. Without that section the same request stopped after the tab switch.

In the steering trial the first spoken part ended at 2,330 ms. Two local encoders agreed on the first destination after Qwen classified the request. The independent observer saw the tab at 4,453 ms, before the final spoken word at 8,780 ms. The old section decision was discarded. The replacement tab appeared 3,204 ms after the correction ended. With a much shorter gap only the replacement appeared, after 3,055 ms from the correction. A separate prohibition followed by a new instruction moved the original page by exactly 112 px.

### Input, load and recovery

The first development series passed 21/22 ordinary gestures. A request to view the adjacent page area was interpreted as a search. The model asked for clarification and left the page still. The median visible change took 2,020 ms over 16 movements. The maximum packet age was 280.672 ms. The revised runtime uses a speech-only follow-up when the language model and sentence encoder disagree about a possible relative viewing request. The direction must agree. On the frozen run the same request moved 112 px after 3,354 ms.

The frozen stress run passed all 22 ordinary submissions in one browser without a restart, split equally between tap and hold. Seventeen visible movements took 1,896–3,354 ms with a median of 2,066 ms. Two repetitions at the bottom, two prohibitions and one missing topic correctly left the screen unchanged. The models took 14,893 ms to initialize in a fresh process. OS caches were left intact.

Five rapid cancellations passed. A separate new press replaced a fully heard tab request 2,461 ms after the start of the first gesture, while inference was in flight. Its late answer was marked stale. No tab changed and only the replacement reached the bottom. Forced queue overflow, an over-age packet and device failure each cancelled their own gesture. All three next requests succeeded. The 850 ms packet-age and 30-packet queue limits are unchanged.

| Measurement across ordinary, recovery and replacement gestures | Median | p95 | Maximum |
| --- | --- | --- | --- |
| Age of 1,740 audio packets, ms | 38.368 | 200.044 | 279.619 |
| Queue depth, packets | 1 | 5 | 7 |
| GigaAM compute per exchange, ms | 1.536 | 227.087 | 318.608 |
| IPC overhead, ms | 0.217 | 0.453 | 1.617 |
| Worker lock wait, ms | 0.003 | 0.007 | 0.149 |

### Launch and interruption checks

The actual Try-Next.cmd command opened the foreground guide in 29.19 seconds and exited with its child processes on close. The first Qt smoke process in a combined run exited before printing readiness. Windows recorded an access violation in python312.dll at 21:54:33. The exception code was c0000005 and the module offset was 0x8bc47. There is no stack trace for this occurrence. The orphaned test FLM child was identified by its parent PID, executable, start time and command line and closed. A standalone rerun with fault reporting enabled reached readiness in 37,328 ms, selected the train guide, exposed the requested heading at 3,241/3,633 px, returned to the other tab and reached 3,370/3,370 px. Esc during inference left the page unchanged. TCP sampling covered 1,115 process samples for the launcher and 5,083 for the Qt rerun. No external endpoints, unexpected listeners or unrelated loopback connections were observed. This does not exclude transient or UDP traffic. The Python audit was active in the Qt process only.

Cancellation, immediate replacement, focus loss, negation and quotation passed. The first combined run missed both sustained-motion checks. Release occurred before movement and the brake test did not reach five ticks. An isolated rerun passed both with a different synthesis of the same words, lasting 1,230 ms instead of 1,180 ms. Reproducing the original synthesis order exposed an incomplete direction at 400 ms of quiet. GigaAM completed the word at 440 ms. A blocking inference on the incomplete draft could hold up the motion shortcut even after the final text was available.

### Model comparisons and development trials

The initial focused browser run passed 17/17 with a 320 ms speculative delay and 560 ms endpoint. The median first visible change was 3,521.5 ms over 12 movements. This included cases that had already been studied. A 320 ms endpoint in the previous runtime had split questions at internal hesitations of 360–520 ms. The frozen version delays its draft to 400 ms to avoid incomplete final syllables, while retaining the 560 ms endpoint and immediate release. GigaAM streaming context is still 320 ms.

Text-only timing probes on the installed FLM server found that Qwen3.5 0.8B often chose the first operation for unrelated requests despite 447–493 ms calls. Qwen3 Instruct 4B took roughly a second and confused some boundary and movement requests. Qwen3.5 4B with the default prefill settings took 1,150–1,204 ms on four short classification calls. Changing the prefill chunk to 256 took 1,258–1,371 ms on those inputs. The default configuration remains in use. The probes observed FLM's NPU lock. They did not measure per-operator placement, power or a GPU comparison.

The quantized mMARCO multilingual MiniLM cross-encoder was fast on CPU but ranked unrelated short labels above the correct tab on several saved questions. It is excluded from startup. The added multilingual E5 small model runs through ONNX Runtime CPUExecutionProvider, alongside the existing multilingual MiniLM encoder. In text-only tests E5 correctly preferred the transit tariff title but ranked a page about travel rules ahead of a price page on a competing scene. E5 therefore cannot decide the operation or override disagreement alone. The encoders can resolve a clear existing tab only after a speech-only Qwen search decision. Other destinations still require a contextual choice. GigaAM remains on Torch CPU.

## Runtime fb3a7a2

The three principal browser suites passed 26 of 33 activations. Six expected changes were missed. One route differed from the expectation. There were no extra effects and no audio faults. Eight prompts requested clarification. Sixteen final states were classified as refusal or unavailable, including two deliberately disabled planners and nine successful tab-only requests without supporting sections. The median visible delay for successful changes was 3,200 ms. The planner discarded 36 stale results.

| Suite | Passed | Miss | Wrong route | Extra | Ask | Refusal or unavailable | Audio faults |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Development | 18/19 | 0 | 1 | 0 | 3 | 8 | 0 |
| First unseen set, now replayed | 5/8 | 3 | 0 | 0 | 3 | 4 | 0 |
| Second unseen set, first exposure | 3/6 | 3 | 0 | 0 | 2 | 4 | 0 |

The route failure was a missed early transition. At 2,330 ms the first clause ended. The destination model took 1,422 ms following 1,453 ms for the intent. By 5,907 ms the next utterance had started and the old choice was stale. Only the corrected tab appeared. On 15081e0 the first visible change came 3,358 ms after that first clause and before speech ended. The rapid correction produced only the requested replacement in both builds. A separate library question selected the correct tab after 3,342 ms, then revealed the requested heading at 1,951 px. Removing that heading stopped navigation after the tab switch.

With two tabs the owner request switched to the only alternative in 2,098 ms without history or creation. The next request reached 4,209/4,209 px in 2,207 ms. A repeat sent no operation. With three tabs the unspecified alternative produced a question. Ordinal and previous navigation reached distinct destinations.

The full Qt test reached readiness in 19.734 seconds. The command launcher opened the page in 18.2 seconds. It exited with its child processes when the temporary window closed. The final two process-tree checks collected 4,888 and 689 TCP samples with zero external endpoints, unrecognized listeners or unrelated loopback connections.

## Consecutive activations

The final stress series passed 21/22 ordinary gestures. A relative viewing request elicited clarification. No unrequested movement or audio interruption was observed. Sixteen visible changes took 1,938–3,095 ms, median 2,334 ms. Five rapid replacements passed with maximum measured lock wait of 0.029 ms. Queue overflow, a stale packet and device failure each cancelled the appropriate gesture without changing the page. Three subsequent gestures passed. These were synthetic faults. Model setup took 24.068 seconds, compared with 29.547 and 12.897 seconds in earlier fresh processes. No OS cache was forcibly cleared.

| Measurement across ordinary and recovery trials | Median | p95 | Maximum |
| --- | --- | --- | --- |
| Age of 1,670 audio packets, ms | 31.638 | 209.171 | 344.078 |
| Queue depth, packets | 1 | 6 | 9 |
| GigaAM compute per exchange, ms | 1.577 | 222.265 | 342.147 |
| IPC overhead, ms | 0.229 | 0.444 | 1.962 |
| Worker lock wait, ms | 0.003 | 0.007 | 0.038 |

The first stress run passed 20/22 with one wrong tab choice and one missed movement. The next passed 20/22 with two missed movements. All three passed five rapid cancellations and all three fault and recovery pairs. The final browser suites were run with the two-token motion shortcut disabled. The stress and Qt checks used the ordinary runtime settings.

## What was observed

- In the actual Qt host with the capture function replaced by a paced PCM producer, a spoken question about taking a dog on the train selected the second guide. A fresh decision found the pet travel section. The independent observer found its heading on screen at 3241 of 3633 CSS px. A request for the other tab returned to the original guide. A tap-latched request reached 3370 of 3370 px. Esc during live inference cancelled the gesture with no late movement. The check used synthetic key events after successful registration and no physical keys.
- At commit 15081e0 the host was ready after 21.516 s. The separate double-click launcher test found the foreground page after 20.02 s, closed that test window and verified host and child exit. During those tests the process-tree monitor collected 4,978 and 758 TCP samples. It found only the expected loopback model server and its client traffic. The Python audit rejected zero external attempts. Sampling cannot exclude brief connections or UDP. In an earlier run all UI assertions passed but the monitor counted a single unrecognized listening socket. Its identity is unknown. The monitor now remembers verified executable, parent and port by process identity during shutdown, while still rejecting other listeners.
- Chrome's UI Automation tab selection and visible text are independent of the model and the CDP effect path. Position is a counter written by the test page and checked against UIA's scroll percentage where available. This measures a visible state update, not pixel latency. A task whose objective is to reach a relevant tab can pass its navigation assertion even when the subsequent search reports no supported heading. No such result establishes that the document answers the question.

## Audio and model experiments

The owner reported a delayed-audio interruption on 9906993. The exact cause is unknowable without a trace, which was deliberately never collected. The old synchronous second Vosk decode of a short 1.474 s Piper clip took 1,104 / 1,064 / 1,200 ms. With another 1.33 s of silence it took 1,005 / 956 / 1,140 ms. Each exceeds the 850 ms packet-age limit. The earlier Whisper Small check took 447 and 357 ms on the short clip and 3,522 ms on a longer recording. Both are out of the ordinary Next audio path.

After removing Vosk, the first integrated run still had one stale block at 870.5 ms. On an 8.448 s synthetic stream, four CPU threads with 40 ms packets took 9,706 ms in the GigaAM encoder/decoder calls at 160 ms context and 4,719 ms at 320 ms context. This was a concurrent-load diagnostic with the unused head removed, not an isolated throughput benchmark. The worker now warms before readiness, uses the supported 320 ms streaming context and decodes only the displayed raw transcript. Packet and age limits stayed fixed. No audio samples are deliberately dropped to catch up.

The local semantic baseline was installed Qwen3.5 4B. A single mixed action-and-topic prompt was unreliable, including missed indirect requests and arbitrary choices among several tabs. Separating speech intent from destination choice removed screen instructions from the action decision. Each request asks for a single option token. Inference is typically around 1.1–1.3 seconds per choice, with additional cost for stale questions, lookup and re-evaluation. This is slower than the desired continuous interaction.

GigaAM uses Torch CPU. MiniLM uses ONNX Runtime CPUExecutionProvider. The existing installed FLM reports an NPU lock for Qwen. Across 20 process-specific Windows engine counter samples, the FLM compute engine peaked at 73.22% with mean 8.94%. This is evidence of accelerator activity, without an operator-by-operator placement trace or independent energy measurement. No GPU-only baseline or independent power comparison was made. The separate portable FLM 1.0.17 D1-Omni-600M-NPU2 probe ran through the decision endpoint. Its first request took about 4.37 seconds including initialization, warm calls as little as 43 ms. It often chose unrelated operations on Russian questions. The first path setup used an incorrect model root and failed through a blocked download attempt. The corrected probe points directly to its portable store. No driver, installed FLM, personal profile, input mapping or startup setting was changed.

## Reading the evidence

The repeatable D1 probe produced 2 correct choices out of 13 with its mixed intent and destination prompt. The cold call took 5,127 ms. The 12 remaining calls took 43–49 ms. It interpreted a request for the previous tab as an unspecified other tab and a page movement as a jump to the boundary. This small text-only comparison is a reason to keep the tested configuration out of the host, not a general benchmark of D1.

[Complete synthetic records](next-evidence.md) include all saved attempts, including failed development builds. A miss means an expected positive effect was absent. A wrong result includes visiting the wrong tab or an unexpected route. An extra effect can overlap a wrong result. An ask or refusal is a final status, which can overlap successful abstention or an earlier verified movement. A model-off diagnostic deliberately keeps the recognizer and browser running while withholding the planner. The current production session contains no call to the ordinary command parser. The diagnostic historical Vosk and checkbox modules are excluded from this evidence.

## Iteration log

| Version and test | Result | Observations |
| --- | --- | --- |
| Initial integration, development | 16/19 | One stale packet, one extra scroll to a generic heading, one missed correction. |
| Revised decoder and alternative intent descriptions | 15/19 | Missed the early tab change and a relative movement. Missed the two-tab request. No stable final reading for the three-tab case. |
| Restored intent ranking, focused retest | 8/9 | Generic heading still chosen when the appropriate section was absent. |
| 15081e0, development | 19/19 | No audio faults. The two-stage success and missing-section abstention both verified. |
| 15081e0, first unseen suite | 5/8 | Four indirect destinations and model-off abstention passed. Two correct model proposals were vetoed. The two plausible destinations required a question instead of an absence notice. |
| 15081e0, interruption tests | 5/7 | Release and brake cases missed the movement entirely. Cancellation, replacement, focus loss, negation and quotation were safe. |
| fb3a7a2, interruption tests | 7/7 | Same two-word continuous motion shortcut from the older vocabulary, after the model-only trial. Movement began 599 and 629 ms after the end of speech. UIA/title changes were observed later. Release stopped at 376 px. Programmatic cancellation stopped at 168 px. No delayed action after replacement or foreground change. |
| fb3a7a2, second unseen suite | 3/6 | Access with a stroller led to ramps and lifts. Equivalent trip-duration titles produced a question. The missing park policy led to abstention. Missed a conditional question about measurements, film credits and an indirect question about a utility interruption. |
| fb3a7a2, first suite replay | 5/8 | A question replaced the ambiguous refusal. Both museum paraphrases still lacked enough support. The umbrella trial cancelled on an observed change of document height from 3221 to 3172 px at 750 ms. There was no audio fault. |

Development, replay and first-exposure scores have different meanings. The first unseen set was opened after the first commit, the second after the second commit. The tests use a single synthetic voice and a narrow browser provider. The logged times include acoustic endpoint detection, stale requests, inference, browser dispatch and observer delay. In a correction trial, the reference is still the end of the first part, which can precede the new instruction by several seconds.

## Known limitations

The safety filter can block a legitimate conditional or cut a grammatical negation as if it were a correction. The model sometimes prefers the broader active tab or a related label over a more precise heading. Even a correct language-model choice can fail the embedding check. A long request can split at an internal pause. Fast, unpaused chains from the old deterministic demonstration are not a supported general planning benchmark. Navigation is limited to the temporary documents and a blank trial tab. Real desktop control, private profiles, physical input, general visual reasoning, reading answers aloud and automatic recovery from arbitrary page changes have not been established. Overlay animation polish remains deferred.
