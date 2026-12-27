# Next · Windows trial log, 27 December 2026

This report covers automated trials on the configured HP. The owner has not tried the new build. All requests, PCM and pages used here are synthetic. No captures of the owner's speech or desktop are included.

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
