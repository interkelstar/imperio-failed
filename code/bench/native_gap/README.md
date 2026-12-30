# Where unfamiliar native requests stopped

Retrospective engineering screen, 29 December 2026. Run
`.local/py/python.exe -B -I -X utf8 bench/native_gap/recount.py`
from the checkout. The script reads only the five published trial ledgers and
the four released top-level decks for Gale through Drift. Lantern groupings
and known speech matches come from its published account. No application,
model, UIA, audio, private file or reserved directory is needed.

## What users got

| Installed study | Complete positive goals | Scored withdrawals | All |
|---|---:|---:|---:|
| [Lantern .25](../lantern_holdout/results.md) | 3/7 | 1/1 | 4/8 |
| [Gale .26](../gale_holdout/results.md) | 3/7 | 1/1 | 4/8 |
| [Ripple .27](../ripple_holdout/results.md) | 0/4 | 1/1 | 1/5 |
| [Cirrus .28](../cirrus_holdout/results.md) | 0/5 | 1/1 | 1/6 |
| [Drift .29](../drift_holdout/results.md) | 0/5 | 0/1 | 0/6 |
| Combined | 6/28 | 4/5 | 10/33 |

These are different requests, voices and layouts on two related Qt fixture
families. The series cannot measure a version regression or general desktop
accuracy. Every positive pass used scripted approval. All five withdrawals
had zero reviews and sends. q2708 failed the speech criterion. The generic
fixture refusals do not identify the exact attempted target or establish
what would have happened without the examiner.

| Outcome requested | Completed | Missed |
|---|---:|---|
| One direct setting | 3/8 | q912, q957, q974, q2104, q2704 |
| One corrected setting | 0/4 | q921, q959, q978, q2121 |
| Two settings in order | 1/6 | q962, q985, q2117, q2713, q2723 |
| One visible row | 2/5 | q914, q2108, q2720 |
| Reveal a list and choose a row | 0/5 | q917, q948, q981, q2113, q2716 |

## First observable gap

This partition records symptoms. An event time alone cannot bind a model
response to a transcript revision. A different tool sequence means that
the last plan differed from the direct actions needed by the fixture.
For example a selection can still enter the checkbox direction check.

| Evidence on the 22 misses | Count | Cases |
|---|---:|---|
| No final speech | 1 | q912 |
| Last reported plan predates final speech | 5 | q959, q978, q2108, q2121, q2713 |
| Later empty plan or wait | 2 | q962, q2723 |
| Later different tool sequence | 11 | q917, q921, q948, q957, q981, q985, q2104, q2113, q2704, q2716, q2720 |
| Matching tools without review | 1 | q974 |
| Review rejected for an unspecified reason | 1 | q914 |
| First toggle verified, second unresolved | 1 | q2117 |

The [speech replay](../../docs/desktop-speech.md) reproduced q912's empty
flush and q978's disagreement between two readings during a correction.
The same replay found no acoustic veto for q974. Its check proposal was
followed by a request for clarification. The ledger cannot distinguish
the downstream vetoes. q957 changed a removal to a choice and q2713
changed a conjunction. Counting every word difference as a lost intention
would also misclassify q927, which succeeded.

Of the 14 positive requests on .27 through .29, **all seven with matching
final words failed**. Five involved visible settings. q2104 and q2704 got
find, q2723 got wait, q974 reached a check proposal and q2117 reached the
second target. q2113 got scroll then select and q2716 got maximize then
select. Perfect transcription alone would leave these seven untouched.

## Where to intervene

1. The [native projection](../../src/desk_intent.py) chooses a tool family
   from speech after seeing a coarse layout type. A window or scroll result
   can drop into the general tool grammar. Only later does
   [grounding](../../src/desk_ground.py) see the named alternatives. A
   mistaken find is already looking for evidence instead of an option.
   The grounder receives the entire sentence again for each checkbox.
   q2117 demonstrates why verifying only the first operand is insufficient.
2. The [original](../lantern_holdout/preview.py) and
   [splitter](../ripple_holdout/preview.py) panels use a push button and a
   list. The [reviewer](../ripple_holdout/panel.py) permits a reviewed
   invocation before the reviewed row. Even a perfect press and select
   forecast cannot complete that sequence in the current product.
   [Invoke](../../src/desk_actions.py) returns an unverified result after
   delivery and [Session](../../src/desk_session.py) stops there.
   [Tree disclosure](../revision/expand.md) requires an actual
   ExpandCollapse provider. Keep these contracts separate.
3. Before changing inference, collect synthetic-only rejection stages and
   revision IDs for the acoustic check, attribution, withdrawal, tool
   projection, binding, proposal, review, dispatch and postcondition.
   Measure complete goals, wrong prompts and verified effects separately.
   Missing late plans leave the behavior of target ranking unknown.

## Proposed first comparison

Prioritize the 18 setting requests, including 14 misses. This count bounds
the subject area only. Four exact-speech misses since .27 expose a wrong
tool, wait or unresolved second target on visible settings. A fifth, q974,
needs a separate veto diagnosis. The sample offers no projected pass rate.

* In shadow at release, let the local language model express the intended
  result without a catalog. Ask for bounded references to original speech
  spans, who is to act, which outcomes must change or remain untouched,
  their order and any replacements. Retain the entire utterance for
  negation and context. Fail closed on conflicting readings, ambiguous
  scope, reports, missing guards or an invalid reference. Only speech
  can request a change. No phrase table, fixed topics or title cues.
* For each proposed outcome test competing propositions against the whole
  speech and the untrusted observed control labels. Compare enable,
  disable, preserve, ask for information and insufficient evidence. Use the
  same opaque control IDs across hypotheses. First predict the requested
  state with current bits withheld. Then calculate the actual differences
  from observed state, including already satisfied requests. Require a
  unique full assignment and retain explicit exclusions. A UI label can
  disprove a binding and cannot supply a missing request.
* Before accepting the first proposal, test the complete assignment in a
  second, contrastive pass. Removing a necessary target must make the task
  incomplete. Flipping only a current state must change the required work
  while preserving the goal. Measure the impact and latency of this pass
  offline first. A model agreement cannot authorize a control.
* If independently qualified, issue only the current reviewed action.
  Reobserve the exact provider, direction and unchanged competitors, then
  revalidate the remaining identities against the original request before
  proposing another review. Stop on any drift. No fallback to generic
  search, window commands or speculative clicks.

The [known-direction joint assignment](../binding/results.md) reached
11/16 complete with five wrong lists. Reversal agreement left one wrong
list. [Cross-label fitting](../align/results.md) recovered no exact
assignment. [Joint E5](../conjunction/results.md) had two exact and two
wrong lists. [Paired correction agreement](../concord/results.md) reached
binding on zero of twelve positives. [Adding state and prior identity](../../docs/desktop-ranking.md#what-survives-into-a-follow-up)
also increased wrong selections. The proposed comparison changes the
prediction target to speech-grounded desired outcomes and preservation,
with paired no-op and target-removal tests. It remains untested. Extra
inference time and shared model errors are major failure risks.

For hidden lists, study a separate bounded proof of disclosure only where
a trusted structural relationship identifies the dependent list before
the press. Require the exact reviewed button, the same scope and a stable
newly visible list with unchanged selection and no other effects. Require
a fresh review for any choice. A changed button caption or the appearance
of an unrelated list cannot establish causation. Where the relation is
unavailable, explain the missing step and allow the user to expose it.
Do not treat arbitrary invocation as a verified transition.

## Proposed promotion criteria

Freeze the comparator before an independent author supplies unfamiliar
panels, speech and layouts. Keep these retrospective cases for regression.
Use identical real ASR publications, separately supplied reference text
for attribution, and a paired baseline on the same scenes. Include at
least 12 new requests per positive family, 24 negative requests and
paired scene changes for missing targets, no-ops, changed labels and
competing providers. Measure intent, exact full binding, first review,
unrequested reviews, sends, complete independently observed effects,
and median and p95 time from speech end. Use synthetic data only.

Proposed shadow target for visible settings is at least 9/12 direct,
8/12 corrected and 8/12 double requests with zero wrong nonempty
assignments, zero proposals after a veto and no loss on paired controls.
Reject a slower p95 to the first correct review than the paired baseline
on shared successes. Only then consider an isolated UI trial. Require
independent verification of every requested effect, no extra changes and
continued compliance with the 850 ms packet-age limit. Independent safety
evaluation remains necessary.
