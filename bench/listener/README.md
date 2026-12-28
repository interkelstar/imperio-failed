# A joint relevance model for changing requests

This development comparison has no desktop, dispatch or app entry
point. Training data have two authors. No benchmark or personal
recording is a training example. The held test is prepared by a
third author who does not see either file or implementation.

## Fixed design

Use the verified six-layer multilingual MiniLMv2 NLI weights from
[the safety lab](../safety/assets.py). Read the ONNX graph locally,
check the reconstructed hidden states against the production ONNX
operators, freeze embeddings and the first four blocks. Adapt two
transformer layers with a shared listwise scoring head and an
auxiliary speech loss. One row sees only the spoken request. Each
other row sees the whole current speech paired with one title and
can only compete with other rows or the null alternative. The two
heads share weights and are not independent authorization signals.
The current tab is a competing candidate. Selecting it yields no
navigation. No time, expected destination or control label enters
a prediction. Reversing the strip must preserve the identity.

One in six distinct catalogues, after seeded shuffling, is reserved
for calibration. Include the authors' independently annotated
prefixes in the matching partition. Train seven epochs on CPU in
memory and compare two thresholds. The ordinary pair requires a
positive speech logit and a nonzero winning margin on each of two
consecutive growing revisions. The strict pair must exceed the
maximum joint score of any wrong positive on calibration. Both use
the same vetoes on quotation, punctuation and possible withdrawal.
Every current pair expires on the next revision or at end of speech.
A later repair does not erase an earlier incorrect decision.

Run the frozen recognizer on synthetic PCM. Project observed service
times onto a 40 ms packet schedule and a single independent inference
lane that skips obsolete revisions. Evaluate [named and prior](../omni/current_tab.py)
as previous regressions and held as a new independent challenge.
The new utterances are each rendered once with Piper, without internal
splitting or inserted pauses, at four playback speeds. There is no
formula for end-to-end performance from this measurement. The ceiling
ignores acoustic interruptions, application loading, actual concurrent
inference costs and any final checks for authorization or dispatch.
Any wrong or withdrawn early pair, or no improvement on previous
coverage, rules out automatic use. A favorable result still requires a
separate live test with the real speech planner, role and UI checks.

An additional diagnostic on the final ASR revision omits all word and
punctuation vetoes. It has no influence on the streaming test or
calibration. Report this to distinguish agreement on the final request
from the ability to meet timing and safety requirements.

~~~powershell
.local\py\python.exe -I -B -X utf8 bench\listener\ranker.py --weights
.local\py\python.exe -I -B -X utf8 bench\listener\assess.py named prior held
~~~

## Measured transfer

The method in 2ca2379 preceded disclosure of [the held set](held.py)
in b7e2c2f. The file's SHA-256 is
a89b1568214a356174f4350669a5ae971de1425bc5084ed2a7c0dc70082b8149.
Two launch problems required an explicit Win32 extension path and
reading the pinned held file directly to avoid a module collision.
The original two regressions were already measured before the second
problem. Repeating training in isolation for held produced the same
losses, 292/441 correct in epoch seven and the same threshold.
The maximum reconstructed CLS difference from ONNX was 3.58e-7.

The original training run contained an annotation artifact. A marker
inserted between a prefix and punctuation became a space at 47 positive
boundaries. It changed tokenization on all 47. The repeat removes the
marker without inserting characters (4cafc6d). The held set was known
by then. Calibration predicted 24 correct positive choices out of 54
with 18 incorrect positive choices on 90 inputs. After the fix the
counts were 25 and 20. The strict thresholds were 2.38081 and 2.48231.
The corrected seventh epoch had 295/441 correct, 112 seconds for
training and 134 seconds total through calibration. No persisted model.

| First run | Requested visits | Other | Correct early without error | At least one risky pair | Strict correct | Strict risky | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Named | 20 | 28 | 2 | 12 | 0 | 0 | 20.89 / 29.43 |
| Prior | 13 | 16 | 5 | 6 | 2 | 0 | 25.89 / 37.64 |
| Held | 36 | 36 | 4 | 13 | 0 | 0 | 22.09 / 34.69 |

A risk means a paired target inconsistent with the eventual request,
including an intervening replacement which may not have been knowable
at the time. This is intentionally a stronger criterion than final
accuracy. On held the four clean wins included two visits and two
compound requests, no repairs. Five withdrawals and two repairs had
risky votes. Without vetoes the final transcript gave one correct
and three incorrect nonempty choices on held. On prior the first
report omitted the label new_target when counting repairs. Three of
five actually resolved on the final transcript without vetoes, two
after a risky pair.

The 48 named and 29 prior waveforms match the [live concurrency
comparison](../../docs/desktop-latency.md). Intersecting clean first-run
pair identities by both case and PCM digest with its available
intervals gives zero possible named overlaps, even omitting Gemma,
and two prior overlaps without Gemma. With Gemma only b51 remains,
and this model abstains on its final transcript. No strict overlaps
remain. This is an upper bound because these events took place in
different runs. It is not a measurement of actual synchronization.
No evidence that a joint listener can replace or supplement the
current decision path safely.

| Corrected repeat | Requested visits | Other | Correct early without error | At least one risky pair | Strict correct | Strict risky | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Named | 20 | 28 | 3 | 14 | 0 | 0 | 21.19 / 30.10 |
| Prior | 13 | 16 | 5 | 6 | 2 | 0 | 26.55 / 42.53 |
| Held | 36 | 36 | 5 | 13 | 0 | 0 | 23.42 / 37.21 |

After correction, held had three clean compound visits, two single
visits and no repairs. All thirteen risky identities persisted. At
the end of speech the model chose three correct and one incorrect
nonempty target on held, or three correct and four incorrect with
vetoes removed. There is no reason to grant this model authority
to act on changing speech. Per-clip output under .local/d1-audio in
listener.txt, listener-held.txt and listener-clean.txt. The CPU
measurements depend on system load. Small timing differences in
which clips meet a deadline do not isolate model improvements.
