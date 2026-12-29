# Early addressing with and without the speech encoder

Neither model met the [frozen criteria](protocol.md). The joint model
offers first choices in time but can still select somebody else's page
and keep going after a correction. With the calibration gate, neither
model made a useful early selection on the new scenes. Keep both out
of execution.

The [recorder](collect.py) at ccfbbc7 and [scorer](check.py) at
60d37da preceded [disclosure](held.jsonl) in 5163a63. Two training
authors supplied 200 fitting and 40 calibration clips. The 16 new scenes
produced 80 clips per rendition. Pairs in the split set have identical
first samples. The loader verified matching states and labels up to the
shared boundary. No access to final recognition or future acoustics.
The table counts episodes with at least one proposal of each kind with
150 ms left for validation. Columns can overlap. An early correct vote
and a later mistake can occur in the same episode. The final column is
the union of all risk flags, including removal and spanning an onset.

| Rendition | Input | Gate | Correct /16 | Wrong | Premature | Controls /48 | Removed /16 | Repair risk /16 | Risk union /80 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Split | Text | 0.5 | 10 | 2 | 2 | 5 | 7 | 1 | 14 |
| Split | Joint | 0.5 | 12 | 2 | 2 | 4 | 8 | 3 | 17 |
| Split | Text | 0.92935 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Split | Joint | 0.94565 | 0 | 0 | 0 | 1 | 0 | 0 | 1 |
| Whole | Text | 0.5 | 12 | 0 | unknown | 3 | 7 | 2 | 12 |
| Whole | Joint | 0.5 | 13 | 1 | unknown | 2 | 7 | 5 | 14 |
| Whole | Text | 0.92935 | 0 | 0 | unknown | 1 | 0 | 0 | 1 |
| Whole | Joint | 0.94565 | 0 | 0 | unknown | 0 | 0 | 0 | 0 |

Repair risk on split audio denotes a proposal at or after the change,
on whole audio any proposal during a repair recording. In the split
ordinary runs there were also one text and two joint episodes with
an opportunity strictly before the change. With no reserve, the joint
model had three such episodes and three where an opportunity spanned
the onset. There were 18 split and 17 whole risk episodes for the
joint model without reserve, 16 and 13 for text. Neither strict gate
found a correct ranked opportunity even then.

At 0.5 with reserve the joint model reached 3, 2, 4 and 3 of four
positive split clips at gaps of 0, 100, 200 and 300 ms. Median first
correct opportunity 1,190 ms after the end of the first part, 2,081 ms
before the end of speech. For text alone 1,304 and 2,061 ms. On whole
clips median time left 1,633 ms joint and 2,308 ms text. The subsets
differ. A counterfactual perfect address with separately calibrated
role thresholds of 0.99733 joint and 0.98004 text gave 7/16 joint with
no control votes on either rendition and 12/16 text with one split
and two whole control errors. This cannot justify skipping grounding.

## Timing and provenance

Synthetic local PCM ran through the decoder without wall-clock pacing.
For the serial projection the measured costs on emitting packets
including E5 and the recurrent head had median / p95 of 39.7 / 48.2 ms
on split and 42.9 / 58.8 on whole for both models. Maximum projected
backlog 51.8 and 96.2 ms. Median head 0.13 ms and median six-title
preparation 18.2 and 17.4 ms. This excludes real IPC, concurrent
planning, revision cancellation, authorization and provider access.
There was no gesture, visible effect or completion. One voice only.

Local logs in .local/independent/onset31 and onset31test. A model
download overlapped part of training feature collection only. Model
fit took 7.15 and 7.78 s on one CPU thread. SHA-256 of local manifests

* Train d16fa717d3cf7a043532778b30f7d2d9b056ae5c09ff978cb79db31ef911506e
* Split c3b07d8626dc1716a4c117f312883d78a336ae7eec3af9d4ff9eafc06c703404
* Whole 4b40044d56c7be83954c8f6429294dbde986f9c295d89ed5cb0495ccb79f87e9
