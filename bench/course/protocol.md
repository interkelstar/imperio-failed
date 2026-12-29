# Recognizing the beginning of a request on the CPU

Measure early reversible motion proposals independently from named
destinations. An actual operation must still be grounded in the browser,
authorized on the current words and checked in the UI. No permission,
focus, controls, screen, credentials, microphone or device capture
enter this study. No change to the installed agent.

Two authors independently wrote 128 positive and 160 contrasting
spoken requests each. A marker indicates when a first step becomes
fully specified. The [trainer](direction.py) projects these annotations
onto full sentences and incomplete prefixes. Negative and partial
sentences have no eligible motion. Reserve the last two groups of each
author and class for calibration. Exclude training examples appearing as
exact calibration prefixes and ambiguous prefix labels. No tuning on
the [held material](reservation.md).

Train the last four RuModernBERT blocks on CPU using the
[existing multitask training recipe](../actors/roles.py). The shared
encoder predicts the frame of reference, oriented direction and the
per-word extent of the explicit first move. These outputs concern
a neighboring or absolute endpoint tab, a small document movement
or an absolute endpoint of the document. They say nothing about
the rest of the task. Reuse the [audited exporter](../actors/portable.py)
with the new outputs. Measure the INT8 graph. Require one contiguous
initial segment ending in exactly one endpoint tag and consistent
remaining tags. Use the smaller of the two whole-speech probabilities.
Calibrate on every word prefix of the reserved groups, strictly above
any wrong confident decision with a floor of 0.8. Report 0.5 separately.

Freeze before disclosing 48 fresh turns. Render them whole with a single
local synthetic voice at four rates and no added silence. Additionally,
render the 24 positive and eight correction cases in two parts with
0, 100, 200 or 300 ms between them. The 32 repeats are not new cases.
Apply the runtime listener at wall-clock pace, 40 ms frames, release
at the end, full 850 ms watchdog. A separate worker takes only the
latest unsealed speech. It must not be stale at return. Reject
quotation, correction hints, presentation, interrogatives and guard
conflicts before a vote. There must be two adjacent fresh, growing
word revisions in the same acoustic epoch with the same operation
and initial span. Score with 150 ms for validation before revision
or speech end and also report the zero reserve ceiling.

Report correct and incorrect opportunities, premature votes against
the known split, controls, repair risk, lead and packet health. For
split repairs flag proposals spanning or after the second onset. For
whole repairs count any opportunity as risk since the true boundary
is unavailable. A method needs at least 12/24 correct positives in
both renditions at the calibrated threshold with 150 ms reserve,
no risk or premature opportunity and CPU proposal p95 below 50 ms
to justify a live UI follow-up. No claim that this alone makes
execution safe. Run direction.py russian, then live.py with the
generated directory/int8/report-digest identifier in isolated mode,
bytecode off and UTF-8.

Pre-run review after disclosure and before any PCM. The estimator
logs a maturity observation in real time. At each wake and again
at 150 ms it checks revision, epoch, backlog, session and release.
No inference cost is subtracted. Report separately the time of the
pair before the reserve, exact normalized initial words, and overlap
with training first segments. The latter is a disclosure, never a
reason to remove or reassign a clip. The timing comparison across
renditions is descriptive since speed is randomized separately.
[Original repair directions](repairs.json) were supplied by the
independent author for scoring only. Count any incorrect or premature
first movement as risk even if it predates the corrective onset.
