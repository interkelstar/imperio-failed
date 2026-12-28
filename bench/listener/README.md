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
