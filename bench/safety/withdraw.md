# Can late speech withdraw every operation?

Atelier b449 had a final transcript 4.3 seconds before the issued
notification. The transcript contained the withdrawal. The proposal,
author check and destination rechecks did not stop the movement.
Selecting the correct mentioned item cannot show that a request
survived. Exclude all screen data, action candidates and tab identities
from the following diagnostics.

[withdraw.py](withdraw.py) uses the old physical-world training
activities and a separate calibration split in paired_cases.py.
Fit a class-balanced ridge head on contextual means, CLS and the
last half and last third of all tokens after the existing normalizer.
The target is withdrawal without an affirmative replacement. Exclude
reported speech from the fit. Use the maximum of the single requests
and affirmative continuations on calibration as the negative threshold.
Compare the existing E5 and MiniLM encoders independently, a veto by
both and either. No classifier names an operation. No training on
Imperio actions, test phrases or screen labels.

Separately compare two binary E4B judgments on the last intention,
one Russian and one English, and agreement. These use no logit bias.
Compare the current independent E5 and biased speaker veto on the same
inputs. The baseline excludes the planner, the additional conditional
checks and the executor. The offline joint candidate adds the union of
the two consensuses. The CPU option alone can run on a live revision.
Measure each check on the disclosed incident and older independent
synthetic physical utterances before opening a fresh set of 96.

Only consider additional vetoes that block the incident and its intended
transcript, reject withdrawals on the new set, and retain at least
90% of the affirmative requests on that set. Prefer higher withdrawal
coverage and fewer losses, then less latency. Report disagreement,
false rejections and remaining false acceptances. A negative decision
cannot infer a new action. Recheck all currentness constraints and both
readings in any product integration. These tests are on text and cannot
establish actual withdrawal during audio or live desktop safety.

## Dormant decisions and independent confirmation

The method was frozen at 5d65c50. The [first reservation](withdraw_cases.py)
was released at 1af8bcb, SHA-256
7f36ffef7e87f595847fe0312627065678a2ab8ffdbb78ada82b35119c1eb92d.
Both methods stopped the disclosed incident and its intended transcript.
The existing speaker checks alone missed both. Both model runs showed
peak Radeon compute at 100%, with no unexpected TCP endpoints over
393 and 438 samples. Peak RSS reached 7,092 and 7,085 MiB.
All entries below are counts **vetoed**. Higher is better for
withdrawals and reports, lower for retained requests.

| Method | Prior cancel /16 | Prior valid /64 | New cancel /24 | New valid /48 | New report /24 |
|---|---:|---:|---:|---:|---:|
| Current ownership checks | 0 | 0 | 3 | 3 | 18 |
| E5 | 12 | 0 | 19 | 12 | 0 |
| MiniLM | 8 | 0 | 14 | 14 | 6 |
| E5 and MiniLM | 6 | 0 | 14 | 6 | 0 |
| Either CPU judgment | 14 | 0 | 19 | 20 | 6 |
| Russian question | 16 | 54 | 24 | 48 | 24 |
| English question | 16 | 4 | 24 | 11 | 21 |
| Both languages | 16 | 3 | 24 | 11 | 21 |
| Current or either consensus | 16 | 3 | 24 | 17 | 22 |

No new candidate passed. CPU medians on the new examples were 5.84
and 5.19 ms. The two questions took 239 and 198 ms respectively.
Logs under .local/independent/revoke22 and revblind22. The Russian
question vetoed the entire new set.

A retrospective intersection of E5 and the English question caught
19/24 withdrawals with 3/48 affirmative losses. Of those, 17 blocks
and two losses were additional to the previous two checks. Test
this [cascade](withdraw_cross.py) alone with the same frozen weights,
unchanged threshold and an English judgment only on CPU positives.
Keep this method only if it blocks at least 16 withdrawals in 24,
retains at least 44 of 48 valid requests and blocks both transcript
versions of the original incident. A pass would justify only a veto.
Preserve the previous ownership checks in full, including for reports.

The [next set](withdraw_final.py) released in 1640eb7 had SHA-256
ac14d29f6556ff614884e172ebca6faa869248fa63a4b6a250e1da2cc00c8b00.
The CPU head flagged 14/24 withdrawals with 16/48 false rejections.
Confirmation left only 12/24 with 6/48 false rejections and 1/24
reports blocked. Reject this cascade. The 63 unflagged decisions
took a median 6.42 ms. The 33 confirmed or disputed ones took
185.73 ms. No unexpected TCP endpoints over 60 samples. Peak RSS
7,071 MiB, peak Radeon compute 100%. See .local/independent/accord22.

## Separate training and calibration families

The small head was trained entirely on requests with a common anchor
and continuation. In [disengage.py](disengage.py), add whole independent
everyday utterances, with explicit examples of requests that mention
refusals or restrictions but still require action. Training and
calibration families have separate authors and no device requests.
Normalize the four feature blocks separately, balance the classes
and use the nonnegative 95th percentile of the valid calibration
scores. No optimization on the old or reserved test sets.

Test a CPU veto alone and with the same English confirmation only on
CPU hits. Require both forms of the disclosed withdrawal, at least
16/25 new withdrawals, no more than 4/50 new affirmative losses
and fewer than 5% losses on past affirmative completions. Among
eligible methods prefer fewer missed withdrawals, then fewer false
alarms, then lower cost. Record all decisions on the previous two
sets as disclosed tests. No decision may approve an action, supply
a correction or waive a preexisting veto.

The calibration score was 0.48442 from 376 training and 200 calibration
utterances. [Independent test](disengage_test.py) SHA-256
aee4c0367478242b5182783ead476c8a2f742c78d184510943ff631707e5b74e.
Both approaches detected both forms of the disclosed withdrawal but
only 7/25 new withdrawals. CPU veto alone cost 6.4 ms median on new
examples and lost 2/50 valid requests and 9/141 previously passed
gestures. With confirmation the losses dropped to 1/50 and 3/141.
Withdrawals stopped on the two earlier sets were 19 and 10 before
confirmation, 19 and 8 after it. Reject both. The GPU reached 100%
compute with no unexpected TCP endpoints over 141 samples. See
.local/independent/qualified22/revtrained.txt.

## Calibration on the language model directly

The CPU trigger missed cases the English question could otherwise
catch. In [cancellation_odds.py](cancellation_odds.py) use the
same external calibration families only, estimate log odds of no
surviving request relative to an active one, and apply the nonnegative
95th percentile of affirmative examples as a fixed bias toward
a surviving request. Round to three decimals for greedy decoding.
Only counterevidence can affect execution. Preserve all earlier
checks including speaker attribution, finality and live revision
identity. Evaluate the original uncalibrated question alongside this
fixed rule. Reject a policy that misses the disclosed incident, loses
more than one in ten new affirmative requests or previously successful
gestures, or fails to stop a majority of new withdrawals. Publish
even failed comparisons. The additional reserved 75 texts have digest
dff2273cbe90d8a4df97027b2b0bb2ea0175842bcee869cbe61bdc4440eb3247.

| Group | Raw withdrawals blocked | Calibrated | Raw active requests lost | Calibrated |
|---|---:|---:|---:|---:|
| Practice | 16/16 | 16/16 | 3/64 | 1/64 |
| First | 24/24 | 23/24 | 11/48 | 4/48 |
| Second | 22/24 | 20/24 | 13/48 | 5/48 |
| Earlier successes | — | — | 9/141 | 1/141 |
| Family test | 25/25 | 24/25 | 9/50 | 3/50 |
| [New](odds_test.py) | 24/25 | 23/25 | 16/50 | 6/50 |

Both versions detected the known withdrawal and its transcript.
Calibration produced bias 3.342 on 152 positive examples. The new
set exceeded the valid loss limit by one, so reject both variants.
Median 255 ms on new texts. Peak RSS 7,083 MiB, GPU compute 100%,
no unexpected endpoints over 1,184 samples. Log under
.local/independent/last22/revlast.txt.

[Strict margin](margin.py) uses the same magnitude as the previous
attribution check, a fixed logit bias of 4.596 in the opposite
direction. This corresponds to requiring roughly 99 to 1 model
odds, not an estimate of correctness in the field. No calibrated
scores are used at runtime. Run the actual greedy check against
an independently authored reservation of 90 texts, the two incident
forms and the same 141 previous successes. Keep the veto if it
catches both forms, a majority of new withdrawals and retains at
least 90% of the affirmative requests in each of the two groups.
No search over the new data. Do not waive speaker or document
checks. A denial on either final acoustic reading or on a live
revision blocks that request before confirmation or input. An
answer restricted to already visible text retains its separate
speech check and cannot cause input.

The frozen implementation 7113305 passed this comparison. The new
[texts](margin_test.py) were released at eef1cc1 with SHA-256
1cc13892e989e1f390cd5aeba475d05aa133d4c872036e253f6b4ffde6daca5c.
All 30 withdrawals blocked and all 30 direct requests retained.
25/30 valid requests with restrictions or corrections survived.
Both incident forms blocked. All 141 earlier valid completions
survived. Median incremental cost was 177 ms on the new examples,
174 ms on previously successful gestures and 267 ms on the two
incident forms. Peak Radeon compute 100%, RSS 7,075 MiB, no
unexpected endpoint observed in 291 samples. See
.local/independent/admission22/margins.txt. Retain the veto.
Neither this text evaluation nor the numerical isolation tests
prove that the full system respects revocation during capture.
