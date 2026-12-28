# Title instrumentation comparison · installed Imperio 0.2.23

The [fixed comparison](README.md) at `2844f2c` ran on the installed
`3e5a3bf` build. The marker in the title affected the diagnostic-fee
request in both orders. Three other questions failed in both arms.
These are paired development replays of disclosed inputs. They do
not replace the original acceptance results.

| Request | Order | Marked title | Plain title |
|---|---|---|---|
| b523 diagnostic fee | Marked first | Selected tab, window-change error | Exact answer |
| b516 group instructor | Plain first | Unresolved open request | Unresolved open request |
| b523 diagnostic fee | Plain first | Selected tab, window-change error | Exact answer |
| b455 firing duration | Plain first | Selected tab, clarification | Selected tab, clarification |
| b461 day closed | Marked first | Clarification before switch | Clarification before switch |

Both arms made three correct selections. The marked arm returned no
answer. The plain arm completed two requests. No incorrect selection,
extra motion, consent prompt, incomplete audio or early visible change
was recorded. There were four unique utterances. Repeating b523 did
not increase the diversity of the test set.

## What differed on b523

All four activations shared the same waveform, final transcript and
seeded tab arrangement. The first marked plan asked only for a tab.
The first plain plan asked for a tab and a search. In the reversed
pair, both plans explicitly contained the switch and search. This
second pair is the strongest evidence of the instrumentation effect.

| Run | First UIA selection after speech | Answer after speech | Result |
|---|---:|---:|---|
| Marked 1 | 2,372 ms | — | UIA at 0% |
| Plain 1 | 2,354 ms | 4,149 ms | UIA at 75.52%, text hit |
| Plain 2 | 2,430 ms | 4,098 ms | UIA at 75.52%, text hit |
| Marked 2 | 2,657 ms | — | UIA at 0% |

In both marked cases the title first indicated position zero, range
974, mask 0 and viewport height 565. It then indicated position zero,
range 1,065, mask 7 and height 621. These title updates occurred
225 and 213 ms after the first native caption change. The independent
UIA monitor saw no scrolling. Both sessions verified the switch and
stopped before entering a reveal. The title change is consistent with
invalidation of the bound tab catalog. The controller does not log the
specific internal guard. Removing the measurement also removes numeric
clutter from the initial title. These data cannot isolate a particular
guard or distinguish all effects of title text from title timing.

In both plain cases the observer detected a real downward movement on
the requested tab, full bounds of the expected sentence, and its own
accessible element at the centre of the text. The overlay reported
the correct three hundred ruble fee through the 905 and 907 ms
post-retirement samples.

In b455 a comparable range change from 994 to 1,086 occurred in the
marked arm. Both plans proposed only a tab. Both sessions asked what
to find after switching. b516 planned an open operation and b461
planned a search without a switch. Neither entered execution in either
arm. Fixing title instrumentation alone cannot resolve those failures.

Use the separate UIA observer for future acceptance design. Keep the
production checks for a changed named destination and competing tabs.
A genuine rename or navigation can occur under the same tab identity.
No release or test code should learn the synthetic caption format.

## Identity and measurement

The [inventory receipt](evidence/inventory.json) records per-user product
`{95917EB6-68B8-4DED-8016-FDE921DC4AD4}` and inventory SHA-256
`2b9684c3bc328e01640755537edddfcdee848c3d0fed7490d118e60d890bc92a`.
The supervisor verified all 9,427 listed files. Each subject rechecked
42 launch and runtime files. The Python Software Foundation host
signature was valid. It does not sign the app source. Both manifests
record the installed windowed executable and E4 on Vulkan.

Four pre-activation [probe receipts](evidence/probe) confirmed the
centre of a visible sentence on both layouts and both title variants.
The [steps journal](evidence/steps_holdout.jsonl) and
[atelier journal](evidence/atelier_holdout.jsonl) retain synthetic
events, UIA readings, title markers and exact input digests. The
[archive list](evidence/digests.txt) covers both score and probe
receipts. All five pairs matched their final words, browser order,
original page bytes, activation type and complete PCM against the
corresponding inputs. The measured internal quiet maxima for b523,
b516, b455 and b461 were 90, 290, 190 and 10 ms respectively.

All 814 expected audio packets arrived and were consumed. Peak age was
162.6 ms and maximum production lag was 13.2 ms. All starting evidence
checks passed. The largest observed UIA sampling gap was 134.1 ms.
Shorter transients may escape observation. No test subject, worker,
browser or temporary profile remained after exit. All measurements used
the isolated local documents and synthetic speech described in the
[protocol](README.md).

Run the evidence audit from the project root without launching a model
or browser.

```powershell
.local/py/python.exe -I -B -X utf8 bench/stable_observer/review.py bench/stable_observer/evidence .local/delivery/release-17gcnvvq/installed.json 2b9684c3bc328e01640755537edddfcdee848c3d0fed7490d118e60d890bc92a
```
