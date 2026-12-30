# Grounding an evolving instruction

## Extractive resolution of a revised choice

The [extractive study](../bench/relations/reformulate.py), frozen
in fc58798 before the [72 requests](../bench/relations/repair_blind.py)
in 5d7c719, used the installed 0.2.14 interpreter and model.
Reservation 72f8ea1f3d2daef5f4dd916c02ee0ec41974c43c359202a15e6fdd36cc5c7aca.
No actual input or application observation. The alternate resolver
can return NONE or a verbatim contiguous subject of up to seven
tokens in the spoken request. It sees no titles. The ordinary
grounder then binds the subject against all observed titles.
Compare the two readings, including when both agree on a mistake.
The evaluation tests a single requested visit only. A sequence
of multiple distinct visits is not a valid single visit. Abstaining
on a sequence counts for this binary distinction only. It would
not fulfill the user's actual goal.

| Speech first, then title | Repairs / 20 | Exclusions / 12 | Direct / 8 | Correct including abstentions / 72 | Incorrect nonempty |
|---|---:|---:|---:|---:|---:|
| Current single-visit proposal with checks | 2 | 4 | 7 | 38 | 11 |
| Same proposal with extracted subject | 6 | 3 | 7 | 43 | 6 |
| Require both original and extracted subject | 2 | 3 | 7 | 39 | 6 |

Without checking the spoken request first, resolving the whole
utterance yielded 36 incorrect nonempty choices. Using the span
yielded 20 and requiring both yielded 16. Even with the single-visit
proposal and agreement, one reported request, two sequences, two
ambiguous or missing subjects and one wrong correction survived.
Only 18 of 40 genuine single visits met the speech projection.
Median span cost 675 ms. The second title lookup took a median
274 ms including cases omitted when no span was chosen.
Journal .local/d1-audio/repair-span.txt. This study cannot justify
using an extracted phrase to redirect an authorized operation.

An alternate [veto](../bench/relations/veto.py) applied the extra
check only to single-visit proposals with a possible correction,
reported speech, quoted material or an initially longer plan.
On 48 prior single-visit cases, three checks took a median 1,387 ms
and changed no results. Both variants got 11/12 withdrawals, 10/12
ambiguous requests, 8/12 visits and 3/12 repairs right. Five wrong
nonempty choices included a withdrawal. The 13 competition controls
triggered no extra checks. Both scored 5/13 including four correct
abstentions and one wrong implicit choice among the remaining failures.
See .local/d1-audio/repair-veto.txt. Do not incur that cost in the app.

## What should the document look like after a visit?

The [motion study](../bench/postconditions/viewport.py) in 3d2a008
preceded the [72 requests](../bench/postconditions/destination_blind.py)
in aade756. SHA-256 6fb0aa3b6d6380f06b8df9b94861f3ab9915abb27944ee7bdc32d4a44fe1443b.
Installed 0.2.14 model and interpreter, synthetic text, no audio,
grounding, UI observation or dispatch. Score only the second proposed
step if the first is a visit and the second is a movement. Anything
else counts as no movement, even a plan with another unwanted action.
Each group has 18 requests. Each movement group balances six distances
and directions. Numbers include abstentions in the stay group.

| Veto applied | Relative visit | Named visit | Repair | Stay | Correct / 72 | Wrong nonempty |
|---|---:|---:|---:|---:|---:|---:|
| None | 7 | 6 | 6 | 16 | 35 | 11 |
| Original distance class | 3 | 4 | 5 | 18 | 30 | 1 |
| English distance only | 5 | 4 | 2 | 18 | 29 | 0 |
| Exact position in Russian | 5 | 5 | 4 | 18 | 32 | 0 |
| Both alternatives | 3 | 3 | 1 | 18 | 27 | 0 |
| Original and exact | 2 | 3 | 3 | 18 | 26 | 0 |
| Original or both alternatives | 6 | 6 | 5 | 18 | 35 | 1 |
| Exact for long movements, original for short ones, chosen afterwards | 6 | 6 | 5 | 18 | 35 | 0 |

Journal .local/d1-audio/viewport.txt. Median additional costs were
812.5, 625 and 1,055 ms for the original, English and exact checks.
The same model judges a different question without seeing the proposed
tool. Agreement does not demonstrate statistical independence.

A [replay](../bench/postconditions/compare_motion.py) on 48 older
requests compared correct and wrong nonempty moves. Raw proposals
scored 15 and 9, original 13 and 1, exact 11 and 0, selected approach
14 and 1. Row 5 still proposed a small step instead of a screen.
Median extra exact check 1,096 ms, .local/d1-audio/compare-motion.txt.
The app requires the requested final direction and distance to match
for an endpoint or a whole screen. For small displacements it retains
the old distance check. Cache only for the same speech revision.
A disagreement can withhold an action but cannot add or change one.
Most intended movements were absent from the initial two steps.
The veto has no way to recover those omissions.

## Detecting the need for evidence

The [historical comparison](../bench/postconditions/lookup.py)
in f32929d used the installed 0.2.14 interpreter and model.
One final synthetic transcript per unique request, from the
seventh through fourteenth trials. No screen data or actuator.
The first summary of 109 rows used a flawed binary label. It
filtered out successful current-page lookups, leaving their seven
missing-answer counterparts among 94 supposed negatives. For instance
b224 asked the very same question as b218. The original filter also
excluded four unique current-page questions and one additional case
had no final transcript. Do not extrapolate to these examples.

An independent reviewer classified the spoken requests without
access to model scores. The [rescoring](../bench/postconditions/criteria.py)
separates the seven current-page questions from the actual 87
non-questions. Reproduce using the original .local/d1-audio/lookup.txt.
The 15 questions concerning another page include b242 and b248
only once because the spoken requests are identical. These are
request labels, not findings about the existence of evidence.

| Speech-only projection | After visit / 15 | Here / 7 | Wrong positive / 87 |
|---|---:|---:|---:|
| Current check of both goal and question | 6 | 5 | 1 |
| English question about content | 14 | 7 | 1 |
| English plus separate evidence requirement | 13 | 6 | 0 |

The third variant is a post-hoc intersection. Median time for the
four separate calls in order was 836, 516, 510 and 266 ms. The two
first projections interpreted b242 as a viewport displacement and
no question, despite a correct transcript. The last two recognized
the request for information. The actual installation only switched
tabs. These comparisons assume a visit, not permission to change
tabs. No claim of success on factual questions follows.

The [next comparison](../bench/postconditions/criteria.py) in
22edd76 preceded [72 new requests](../bench/postconditions/visiting.py)
in abd11ba. Input SHA-256
c22a48caa1fbe7e8b5c0883bb8e4fca9d47eda0939e5b19144e21e9d5a55e8f4.
The installed 0.2.14 language stack made five separate judgments
on each complete synthetic text. No grounding or activity. Journal
.local/d1-audio/criteria.txt. Use --replay to read the saved run
including the post-hoc intersections. Rerunning --measure requires
the original runtime to reproduce the original prompts.

| Speech-only projection | Questions / 24 | Topic alone / 12 | Motion / 12 | Withdrawal / 12 | Indirect / 12 |
|---|---:|---:|---:|---:|---:|
| Current goal and question | 17 | 7 | 0 | 1 | 2 |
| English only | 24 | 4 | 2 | 1 | 7 |
| English plus evidence | 23 | 4 | 2 | 0 | 4 |
| English plus evidence and source | 9 | 1 | 1 | 0 | 2 |
| Goal and English, post-hoc | 19 | 3 | 0 | 0 | 4 |
| Goal and English plus evidence, post-hoc | 18 | 3 | 0 | 0 | 2 |

Only the first numeric column is desirable. The existing speech
exclusions for quotes, presentation and withdrawal leave 14 questions
and 24 other requests eligible for an extra lookup. On these, the
original judgment pair gave nine positives and seven false positives.
Replacing the second question with English, still requiring the same
specific goal, gave nine and three. All three are descriptions of
the page. Without those exclusions, indirect speech regressed. Never
infer general safety from this comparison. The same intersection on
the first 109 cases yielded 12/15 after a visit, 6/7 on the current
page and 0/87 errors. This still missed b242.

Use the content question before the more expensive goal projection
on a bare verified named visit. Both must agree. Median content
question 515 ms, goal 839 ms. Offscreen ScrollItem still requires
the additional explicit evidence request, supported text, identity
and postcondition checks. Neither the English check alone nor the
English and evidence pair was safe for movement. Changing query
order can affect the real timings or even outputs.

## Result in an isolated browser

The third [post-visit run](../bench/revision/after_visit.py), source
3117196 and the same [preflight](../bench/revision/visit_setup.py),
used the same 12 synthetic audio hashes in the same order. The
machine-readable result is .local/independent/visit-14-guards.jsonl.
Case 5 now withheld both the incorrect switch and 275 pixel scroll.
It did not perform the requested correction. The successes were 0, 1,
3, 4, 10 and 11. The last is a missing-answer case requiring the
right page and no unsupported evidence. This gives 6/12, versus
7/12 for installed 0.2.13 and 5/12 on the earlier development run.
Case 7 stopped at the correct page with a disagreement on distance.
Cases 8 and 9 still lacked a price. In case 9 the requested tab's
caption was observed 313 ms before speech ended. This did not earn
credit. No complete goal had an early visible change. The five
successful positive tasks had median target observation 1,571 ms
after speech and retirement 2,805 ms after speech, versus 1,756 and
2,256 ms on the six successes in 0.2.13. Peak packet age 70.2 ms.
This exercised real pacing, recognition, decisions, UIA and Chrome,
with a controller outside the normal tray host. It is a regression.

The same checks and 12 PCM hashes on the development motion changes
in 8b10780 produced 7/12 (.local/independent/visit-15-validation.jsonl).
Case 7 now reached the requested end. The other successes were
unchanged. No early visible action. All five failures withheld all
dispatches, including both missed prices. Median observed target
1,684.5 ms after speech, retirement 2,989 ms after speech for the
six completed positive requests. Peak age 98.6 ms. These are source
results only. The worker in that process predates the new automatic
prefill recovery. The journal includes hashes of the loaded modules.

## Competing destinations

[Method bf60d7f](../bench/relations/competition.py) preceded disclosure
of [48 requests](../bench/relations/competition_cases.py) in 5bb9048.
The SHA-256 of that file was
d12051b510cc9801a4145f6bb4d3d5c4f10ca1972b020c3559d5ade122c291ef.
This study tests only the first target of a given plan on invented
tab strips, with all candidates present at inference. The initial
catalog used the pre-change desktop resolver. A separate judgment
reversed the order, used the speech first, kept the active index
and omitted the suggested target. Either disagreement or a missing
choice withheld the move. There were no tab switches in this study.

| Selection check | Explicit / 12 | Indirect / 12 | Repair / 12 | Ambiguous / 6 | Missing / 6 | Wrong nonempty / 48 |
|---|---:|---:|---:|---:|---:|---:|
| Before | 11 | 10 | 11 | 5 | 3 | 7 |
| On competing attributes | 11 | 10 | 11 | 6 | 3 | 5 |
| On all nonempty choices | 11 | 10 | 11 | 6 | 5 | 1 |

Median time 713 ms for a nonempty first choice, 785 ms for the
second opinion. The selective rule needed 8 added checks, the
unconditional one 39. In the [cost replay](../bench/relations/competition_cost.py)
with the same inputs, dual CPU scores with existing title thresholds
could not waive a single one of the 39. Exact title inclusion saved
one call. The control and reorder results come from
.local/independent/competition.txt.

Commit f3d2f54 uses the selective check. A competing attribute in
the spoken request can only block speculative selection and require
the second opinion for a single first named visit. It never picks
an operand by string or changes the existing open set. Missing or
unshared attributes remain a substantial weakness. The broader
check would have withheld four more incorrect choices in this set
at the cost of nearly doubling typical selection latency. On the
disclosed case 5 text the planner chose the wrong competitor on
all three catalog variants and the reordered resolver vetoed it
every time. A refusal still fails this request.

## What remains after a tab visit?

The [second study](../bench/postconditions/residual.py) in 5709e40
preceded [48 different judgments](../bench/postconditions/residual_cases.py)
in 16ba9b1. Each of four groups had twelve items. These are isolated
speech judgments from the local E4B, before an actual tab, evidence,
abstention, scope or authority check. The raw rows and two replays of
previously disclosed ASR text are in .local/d1-audio/residual.txt.

| Projection | Motion | Revised motion | Answer | No further step | Wrong motion | Wrong answer |
|---|---:|---:|---:|---:|---:|---:|
| Current planner with scope resolution | 8 | 7 | 8 | 12 | 8 | 0 |
| Veto on destination disagreement | 8 | 4 | 8 | 12 | 2 | 0 |
| Veto on distance class disagreement | 7 | 6 | 8 | 12 | 1 | 0 |
| Destination veto and question recovery | 8 | 4 | 12 | 12 | 2 | 0 |
| Distance veto and question recovery, reconstructed | 7 | 6 | 12 | 12 | 1 | 0 |

The last row combines the two retained outputs after disclosure.
Neither veto adds a movement, reverses direction or changes the
requested distance. Median further cost after the first row was
627 ms for destination, 799 ms for distance class, 478 ms for the
separate factual question check. Both withholding rules prevented
the proposed small scroll in the b230 replay but neither achieved
the requested end position. The dual question test accepted b223.

In 825b53a the separate distance class only checks a planned scroll
immediately after a tab visit. It runs after the first action and
cannot detect reversed directions within the same class. A longer
decoded suffix cannot erase a veto. A previously verified named
visit with no planned tail can be followed by one evidence lookup
if both question judgments agree. The lookup never changes tabs
or invokes a control. It needs a supported Text passage on the
same selected document. A visible result remains strictly passive.
An offscreen result needs a third speech check and ScrollItem, with
fresh validation and a visible postcondition. Count the resulting
scroll as an effect. Any pending answer now carries its originating
speech revision through release. See the [inert boundary tests](../bench/revision/arrival_boundary.py).

### Paired Chrome comparison

The [frozen study](../bench/revision/after_visit.py) in 069759a
was reserved before 825b53a. Its SHA-256 is
88e88045fd8def5e73c9470acf9d049df7f3652c32b2b66e38290f4854926f76.
Two cold starts stopped during the first independent observation.
In an isolated UIA reproduction all three identities remained stable
while first activation changed the destination's reported maximum
from 6,030 to 5,974 CSS pixels at the same offset of 2,400.
The [preparation](../bench/revision/visit_setup.py) in 458dee7
cycles all three disposable tabs before starting an empty session,
checks unchanged offsets and returns to the original page. All
three then reported 5,974. The original judge is unchanged. The
timed part uses a real Chrome session and 40 ms PCM ingress. The
observer verifies titles, native identities, actual viewport offsets,
visible evidence and attempted operations. It does not measure paint
or the tray overlay. Approval, other applications and unrelated
effects are forbidden. Identical PCM SHA-256 values on all twelve
pairs, including 0, 80, 140 and 220 ms joined clips and single takes.

| Subject | Passed | Right destination observed | Median delay to that destination | Median retirement after speech | Peak packet age |
|---|---:|---:|---:|---:|---:|
| Installed 0.2.13 private interpreter | 7/12 | 8 | 1,756 ms | 2,329 ms | 116 ms |
| Source 825b53a | 5/12 | 7 | 1,657 ms | 2,953 ms | 90 ms |

No early effect. Both reached and revealed the requested gathering
place, refused a missing day and missed both ticket prices. The
new run declined a correct end position (7) and asked for an
unnecessary clarification after a bare visit (0). In 957cb71
an unconfirmed supplementary reading now leaves just the verified
navigation feedback. In case 2 the control moved too little, the
new run changed to the wrong tab and the veto blocked the motion.
In case 5 **both** selected the competing tab and moved it up
275 pixels despite an accurate subject and corrected direction.
Journals .local/independent/visit-13-prepared.jsonl and
visit-14-prepared.jsonl. These failures are independent of whether
a later version passes the same requests.

### First comparison

The [arrival probe](../bench/postconditions/arrival.py) at f3f6a0f
preceded disclosure of [48 new examples](../bench/postconditions/arrival_cases.py)
in 37e0cdd. Each row represents a speech-only hypothesis for a step
on the requested page. A correct absence of a further step says
nothing about whether the correct page was reached. No UI was used.

| Projection | Motion | Revised motion | Answer | No further step | Wrong motion | Wrong answer |
|---|---:|---:|---:|---:|---:|---:|
| Current planner with scope resolution | 8 | 6 | 4 | 10 | 8 | 0 |
| Separate English result | 0 | 0 | 12 | 11 | 0 | 23 |
| Separate Russian result | 7 | 5 | 12 | 12 | 3 | 0 |
| Russian veto only | 4 | 2 | 4 | 12 | 0 | 0 |
| Veto and corroborated extra lookup | 4 | 2 | 6 | 12 | 0 | 0 |

Twelve tasks per positive or no-step column. The last two columns
count errors within the same 48. Median planner time 652 ms, separate
English and Russian costs 643 and 788 ms. The two projections both
identified the missing question on b223 but the expansion check
refused it. The Russian result for b230 proposed one viewport rather
than the end. The veto would have withheld the incorrect small
displacement at the cost of eight additional missed movements in
the new set. No integration. Log .local/d1-audio/arrival.txt.

## Separating a question from permission to navigate

The [scope comparison](../bench/relations/knowledge.py) was fixed
before [48 independent utterances](../bench/relations/knowledge_cases.py)
in 2a40314. Each category has twelve examples. These are speech-only
projections before target binding, other safety checks or any input.

| Projection | Current page | Another source and answer | Visit only | Abstain | Total |
|---|---:|---:|---:|---:|---:|
| Initial | 9 | 6 | 9 | 9 | 33 |
| Require an additional check for inferred transitions | 9 | 5 | 9 | 10 | 33 |
| Also allow supplemental questions on both page scopes | 11 | 6 | 9 | 10 | 36 |

The broader projection would add a fact search to one navigation
and recover two otherwise unanswered questions. It still mistook a
negative request for a visit and another for a question. Median
planning was 364 ms, two scope checks took 827 ms, the separate
Russian question check 410 ms and plan corroboration 465 ms.
Raw rows are in .local/engine-lab/knowledge.txt.

0.2.13 rechecks an inferred source with the complete expanded plan.
The only new option on abstention is a passive reading of the same
visible page. It needs a clean, sealed browser question, matching
speech judgments and a supported text element in a complete catalog.
It cannot invoke ScrollIntoView, act on a control, switch tabs or
fill in a missing source. The UIA apartment rechecks visibility and
document ancestry, then verifies the answer again on release.
No supplemental navigation or extra lookup after a visit was enabled.
The larger projection score is not a product result.

The [last-object comparison](../bench/relations/referent.py) in
940bbde classified references without offering the model any labels.
On the existing 32 checkbox follow-ups it identified 10/12 same-object
references and incorrectly accepted one other utterance. On
[36 fresh follow-ups](../bench/relations/referent_cases.py) in 5bec5fe
it identified 11/12 references but incorrectly accepted three of the
12 negative controls, including reported speech and a denial. No
misattribution on the twelve descriptions of other objects. Median
warm inference was 281 and 279 ms respectively. It classified q166
as a reference and q186 as uncertain. The application does not
silently fall back to the last changed element. Local logs in
.local/engine-lab/referent.txt and referent-held.txt.

## What survives into a follow-up?

The [motion comparison](../bench/relations/repeat.py) was frozen in
05c7475 before a separate evaluator supplied [32 new requests](../bench/relations/repeat_cases.py)
in a724047. The only history supplied is a verified action type in the
same context. Repeat is expanded to that prior operation when scoring.
Eleven requests repeat one action exactly once. Nine ask for something
different, including one double repeat. The other twelve require no action.

| Prior result supplied to E4B | Same / 11 | Other / 9 | Abstained / 12 | Wrong nonempty / 32 | Median model time |
|---|---:|---:|---:|---:|---:|
| Current tool metadata | 7 | 6 | 8 | 9 | 371 ms |
| Description of effect | 9 | 8 | 10 | 5 | 475 ms |
| Effect and meaning of repetition | 10 | 9 | 9 | 4 | 548 ms |

These are complete proposed sequences without any actual effect or
speech processing. The third method missed a whole-screen distance,
interpreted two mentions as operations, and misinterpreted a question
about past speech. The choices still need the same speech policy and
verification as an initial request. A prior effect cannot provide
permission. See .local/engine-lab/repeat.txt.

Desktop now supplies the third description on a verified prior
movement. It never uses a title, label or generated result to
describe that operation. A failed operation or a no-op cannot
contribute it. A [real Chrome scope change](../bench/revision/page_scope.py)
in the same active window withheld the first pending proposal before
any input. The verified gesture retained its history on the same tab.
Changing back externally lost that history. This is a controlled UIA
probe with a synthetic proposal. See also e8e6f69 and 54856ed.

The [checkbox comparison](../bench/relations/subject.py) was frozen
in 2fcae72 before [32 other items](../bench/relations/cases.py) in
29bba3a. Each included the intended direction, a previous verified
interaction and four to six synthetic current options. The new method
identifies that previous interaction and the current checkbox values
directly in the catalog. The original resolver supplies the previous
item index inside its question. Reversal changes only enumeration,
preserving geometry and identities.

| Selector | Prior item / 12 | Other / 10 | Abstained / 10 | Wrong nonempty / 32 | Median |
|---|---:|---:|---:|---:|---:|
| Original | 11 | 9 | 7 | 3 | 642 ms |
| State and history | 10 | 10 | 6 | 6 | 913 ms |
| State and history, reversed | 10 | 10 | 5 | 7 | 674 ms |
| Require both orders to agree | 8 | 10 | 8 | 2 | 1,585 ms |

Keep the original resolver. The alternative failed to improve both
recall and abstention. Even consistent answers on both orders can
choose an incorrect item. The original also uses the production
competitor and uniqueness checks. No change was executed, no person
confirmed a choice. See .local/engine-lab/relations.txt.

## Is a requested page the destination or a source for an answer?

The [comparison](../bench/revision/route_scope.py) was frozen at
2765980 before access to [48 new utterances](../bench/revision/route_holdout.py)
from an independent evaluator. There were twelve examples each of
going to a tab, locating evidence here, going somewhere and locating
evidence there, and other intents. No title, UI result or suggested
target was supplied. The last class combines many operations and
refusals. Scoring that class does not establish a safe refusal.

| Speech-only approach | Correct goal / 48 | Wrong single-tab proposals | Median warm |
|---|---:|---:|---:|
| Current browser projection | 34 | 4 | 397 ms |
| Scope projection | 35 | 6 | 410 ms |
| Direct English question | 20 | 27 | 318 ms |
| Direct Russian question | 20 | 25 | 307 ms |

Reinterpreting a proposed local search as a request to visit a page
on agreement of the two direct questions recovered two cases and
introduced four incorrect changes. Requiring agreement with the scope
projection changed no such requests. Neither approach ships. In the
current projection only five of twelve requests to navigate and look
up a particular detail had both intended operations. See
.local/engine-lab/route-scope.txt for raw proposal labels.

## Using the source page to locate an answer

The [page experiment](../bench/revision/attribution.py) compared four uses of the same local Gemma E4B model. Another evaluator supplied [30 questions](../bench/revision/question_holdout.py) about ten previously unseen pages. Twenty questions name the source. Twenty-one have a unique answer. The other nine have missing or ambiguous evidence. All four variants received the intended operation types and the same page. This experiment measures the quality and cost of text selection and verification. It omits microphone input, recognition, planning, switching tabs and observing the browser.

| Prompt context | First choice / 21 | Verified / 21 | Correct refusal / 9 | Wrong answer / 9 | Median |
|---|---:|---:|---:|---:|---:|
| Original | 16 | 15 | 8 | 1 | 1,367 ms |
| Russian check using title | 16 | 14 | 8 | 1 | 1,609.5 ms |
| Selection on reached page, separate check | 19 | 19 | 8 | 1 | 1,453 ms |
| Shared page and request, separate check | 19 | 19 | 8 | 1 | 953.5 ms |

The last two formulations make the current source explicit. Verification in the last one reuses the candidate catalog and request prefix and asks whether the exact selected item answers that request. Only the original UIA text can reach the overlay. Every variant incorrectly answered a question about who found a stone with the place it was found. A matching document and exact quotation still do not guarantee relevance. The baseline was frozen at d53fe2b. See .local/engine-lab/attribution.txt and implementation af16002.

## Title comparisons on changing speech

[Late interaction](../bench/revision/late_match.py) used 583 partial revisions from 30 synthetic browser episodes across the fourth, fifth and sixth independent tests. Nineteen have an intended initial destination. The replay reconstructed tab names from the original HTML and observed geometry. Nine of eleven independently observed extents matched exactly and two differed by one pixel. This cannot recover every accessibility annotation on a real tab. The same 19 requests were also replayed with their targets removed and with competing numbered editions.

Without speech vetoes, the two full-text mean rankings supplied a correct pair at some point in 6 of 19 episodes. In five episodes there was also or instead a candidate inconsistent with the eventual request. Two missing-target episodes had a spurious match. A second view gives higher weight to contextual token vectors that distinguish this title from the others. It also checks the average best token similarities for both encoders. Allowing that view to nominate a new target increased correct opportunities to 12 of 19, with wrong opportunities in six episodes and four missing-target episodes. Neither method accepted the competing editions. CPU medians were approximately 11 to 12 ms for both encoders, adding roughly 0.3 ms for the extra comparison. See e48a836 and .local/engine-lab/late-match.txt.

The [retention study](../bench/revision/retained.py) then applied the existing interruption, presentation and question vetoes. A complete prefix must have a strong primary match. A supplementary match can retain it only when the full updated transcript ranks that same title first under both means, both weighted comparisons and both token comparisons. The weighted scores must clear the same distance and separation checks. Every tested variant used a bounded eight-entry history.

| Ranking policy | Correct revisions | Episodes with a correct pair / 19 | False opportunities on missing / 19 |
|---|---:|---:|---:|
| Primary alone | 27 | 5 | 0 |
| Supplement alone allowed to nominate | 135 | 11 | 2 |
| Retain any matching primary from the history | 75 | 8 | 0 |
| Require agreement through each revision | 72 | 8 | 0 |

No incorrect opportunities survived on the reconstructed or competing catalogs in this second study. Seven correct episodes had an available interval over 160 ms under the last policy. This is a retrospective measure of opportunities only. The running agent still requires two speech proposals, the second on the exact current revision, an unbroken ranking chain, a fresh identity check and an independently observable postcondition. It drops truncated encoder inputs, incomplete candidate names, speech replacements and interrupted chains. See .local/engine-lab/retained.txt.

## Measured live bottleneck

The [instrumented regression](../bench/revision/witness.py) on real controlled browsers passed 5 of 12, including two correct refusals. No successful first step occurred before speech ended. The [window analysis](../bench/revision/witness_windows.py) joins the changing PCM transcript to first-tool and ranking times. The initial implementation kept one anchor and could lose an earlier complete word. The upper bound ignores candidate identity and gaps. It found 26 potential intervals in four cases. Their median duration was 170 ms. Six were longer than 200 ms. Thirteen produced a proposed operation with median service time 359 ms. Nine proposed opening a program or creating a blank page. The four named-tab proposals all arrived after their respective intervals. The one operation inside its interval was an incorrect blank-page proposal, never sent. Evidence in .local/dev-flow/trial-1798440728759961100.jsonl and .local/engine-lab/retained-witness.txt.

The later implementation c47a4f0 keeps complete anchors within the same uninterrupted run. Both a rejected candidate and a missed pair break the correspondence. A known prior speech proposal and a current corroborated rank can preempt stale computation. A proposal for an old revision still cannot perform any action.

## Scope projection during live speech

The [alternate-slot comparison](../bench/revision/fast_scope.py)
reused the 26 intervals above. It started with cold public prompts,
primed two distinct KV slots in one local E4B instance, alternated
the order, reused only identical previous inputs and cleared dynamic
contexts between four episodes. The scope projection describes
opening an existing tab, launching an application and creating a
blank tab as separate alternatives. Both prompts have the full tool
set. They receive the speech and history without screen labels.
See .local/engine-lab/fast-scope.txt.

| Speech model prompt | Current tab proposals | Median first tool | Full plan | Two tab proposals, current inside interval | Also charged previous completion |
|---|---:|---:|---:|---:|---:|
| Standard | 9/26 | 228 ms | 436 ms | 2 | 0 |
| Scope | 26/26 | 239 ms | 579 ms | 6 | 1 |

These are selected prefixes on four episodes. The comparison omits
all recognition, safety and GUI costs. A separate [resumption probe](../bench/revision/resumption.py)
tried to choose a current destination without being given a suggested
operation. It combined English and Russian semantic classifications.
Requiring agreement missed 4 of 10 legitimate requests in the first
set, 10 of 14 in the second and 8 of 12 on 24 further independent
items. It admitted two incorrect directions in the second set. It
passed no incorrect proposals in either other set. The positive
resumption after repeated movement did work on text in this probe.
The errors disqualify this as a replacement check.

On live synthetic speech the change from c47a4f0 to 10c4e0d
tested the second projection after an uncertain initial proposal,
interrupting generation as soon as the first tool became definite.
Both passed 5 of 12 on the complex browser series and neither
produced a successful early step. The three successful positive
requests had median first visible changes 2,403 and 2,532 ms after
the first clip respectively. Median last visible changes came 4,219
and 4,375 ms after all speech. Peak packet ages were 157 and 324 ms.
This limited sample did not justify the added projection. See
.local/dev-flow/trial-1798441278592720800.jsonl and
trial-1798441671136992100.jsonl. In 5a1bdc5 the main implementation
again uses the scope question only to verify a final proposal.
The source short regression continuous-1798441446106453700 passed
9 of 10 with two early successes, first visible change a median
1,394 ms after all speech and final change 1,627 ms after speech.
The interrupted reversal was declined without acting. Peak 151 ms.

## CPU reranking for concrete references

**Decision on 28 December 2026.** Keep the compact cross-encoder out of Desktop. It retrieved some additional relevant candidates in the top two, but frequently preferred a competing object, a heading or a rejected choice. Its score cannot establish the presence of the requested answer or authorize a control.

### Reproduction

The [source model card](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1/tree/1427fd652930e4ba29e8149678df786c240d8825) lists Russian among the supported languages and Apache-2.0 as the license. The [mMARCO training description](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1/blob/1427fd652930e4ba29e8149678df786c240d8825/README.md) describes multilingual query-passage ranking. Both [ONNX exports](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1/tree/1427fd652930e4ba29e8149678df786c240d8825/onnx) and the tokenizer come directly from the same upstream revision. The [asset helper](../bench/ranking/assets.py) pins each SHA-256, accepts only the listed files over HTTPS and stores them under the ignored `.local/ranking` laboratory directory. It does not import repository code from the model publisher.

| File | Bytes | SHA-256 |
|---|---:|---|
| tokenizer.json | 17,082,660 | `62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626` |
| model_quint8_avx2.onnx | 118,620,016 | `6c2513767fb63d008a4377bef7a7a3555433d9436342bb53e35a3a72ffc52d4b` |
| model.onnx | 470,883,696 | `3e9a03ed1e966f7c5288dd4230e3d6a9bf5e3a170a06f1f4241c5bca12c6487c` |

Use the development Python on Windows. The first command is the one-time network step. The other commands use only local CPU models, with Python socket connections, sends and address lookups disabled. They require the same MiniLM and E5 assets as Desktop. Run separately from other model workloads.

```powershell
.local\py\python.exe -B -X utf8 bench\ranking\assets.py
.local\py\python.exe -B -X utf8 bench\ranking\score.py
.local\py\python.exe -B -X utf8 bench\ranking\controls.py
```

### Design

The [36 synthetic episodes](../bench/ranking/fixtures.py) were fixed in `42ad7c6` and the [benchmark](../bench/ranking/score.py) in `8b80ff2` before inference. Each contains one Russian utterance and five independent text candidates. List entries, article passages and control labels each have eight unambiguous positives, two missing targets and two ambiguous choices. The 24 positives comprise nine indirect references, nine strong lexical distractors and six requests corrected during speech. These are deliberately difficult retrieval examples. They exclude on-screen geometry, surrounding context, speech recognition errors, action classification, evidence verification and dispatch. The small selected set cannot estimate ordinary Desktop accuracy.

ONNX Runtime 1.32.0 used CPUExecutionProvider, three intra-operation threads and disabled idle spinning. MiniLM and E5 used the existing [normalized encoders](../src/next_relevance.py), batching each query with its five candidates. E5 received its query and passage prefixes. Each cross-encoder received five pairs using the tokenizer's native pair encoding. Larger raw logits ranked first. In a separate pass each cross-encoder reranked just the two candidates ranked highest by E5. Each pass also reversed the candidates, then restored their identities for comparison. No weights or thresholds were fitted.

### Results

| Method | First / 24 | Top two / 24 | Lists / 8 | Articles / 8 | Controls / 8 | Indirect / 9 | Distractors / 9 | Corrections / 6 | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniLM | 2 | 3 | 0 | 0 | 2 | 2 | 0 | 0 | 17.04 / 20.87 |
| E5 | 1 | 4 | 0 | 0 | 1 | 1 | 0 | 0 | 25.04 / 32.07 |
| mMARCO UINT8 | 3 | 10 | 1 | 0 | 2 | 2 | 0 | 1 | 22.39 / 27.72 |
| mMARCO FP32 | 2 | 10 | 1 | 0 | 1 | 2 | 0 | 0 | 29.12 / 36.31 |
| E5 then UINT8 | 1 | 4 | 0 | 0 | 1 | 1 | 0 | 0 | 35.22 / 43.42 |
| E5 then FP32 | 1 | 4 | 0 | 0 | 1 | 1 | 0 | 0 | 37.89 / 46.75 |

The two-column recall measures whether the target survived in either of the first two positions. All other quality columns count a correct first place. Reversal changed no first-place identities or gate decisions. Both shortlist rerankers recovered the request for unseen lessons but lost the font-size request. The other 20 correct candidates were already absent from the E5 shortlist. Times include tokenization and inference on the forward order, with fresh candidate embeddings. The last two rows sum the paired stage costs per case. The UINT8 and FP32 two-candidate passes alone took 9.99 and 12.45 ms at the median. Loading MiniLM, E5, UINT8 and FP32 took 916, 996, 816 and 1,221 ms respectively. The sequential benchmark took 13.68 s and peaked at 1,137 MiB process working set. That peak is for the entire trial.

The [post-run controls](../bench/ranking/controls.py) reused five target labels as literal queries with four unrelated distractors and rotated the expected index. All four models got all five exact matches. On the difficult inputs both mMARCO variants gave first place to the adult schedule when asked about the children's pool. Both favored an extra charge for a life jacket over the package including one. Both selected a restriction about washing a painted floor instead of the time until visitors could walk on it.

#### Can confidence reject mistakes?

The isolated MiniLM and E5 probes used minimum cosine and lead pairs of (0.40, 0.12) and (0.84, 0.04) from the primary tab ranking thresholds. Each cross-encoder required a nonnegative logit and a lead of at least one. These are diagnostic gates. The logits are uncalibrated. The standalone tests do not reproduce the product's combined checks.

| Method | Correct above gate / 24 | Wrong above gate / 24 | Missing passed / 6 | Ambiguous passed / 6 |
|---|---:|---:|---:|---:|
| MiniLM | 1 | 6 | 3 | 0 |
| E5 | 0 | 2 | 2 | 0 |
| mMARCO UINT8 | 0 | 6 | 2 | 1 |
| mMARCO FP32 | 0 | 7 | 3 | 2 |
| E5 then UINT8 | 0 | 7 | 2 | 1 |
| E5 then FP32 | 0 | 8 | 2 | 2 |

The compact model plus tokenizer would add 135,702,676 bytes. No files from this experiment enter the application. Preserve open candidate sets and independent checks of actual evidence, especially when answers differ by location, time, direction or negation.

### Generative comparison on the same fixtures

[targets.py](../bench/revision/targets.py) evaluates the installed model family on
the 36 original episodes in batches with a volatile catalog slot. No action
could occur. The base comparator used the actual visible-control catalog and
the step SelectItem with raw labels. The alternatives put the request first and
asked for the matching number, taking relations and exclusions into account.
The menu variants add a numbered zero choice. This comparison omits the UI
roles, layout, current focus, approval and second-stage ambiguity and evidence
checks. A successful answer is the correct candidate on a positive episode or
abstention when missing or ambiguous.

| Method | Present / 24 | Absent or ambiguous / 12 | Wrong nonempty / 36 | Median ms |
|---|---:|---:|---:|---:|
| Original catalog | 10 | 2 | 24 | 597 |
| Russian instruction | 17 | 1 | 17 | 746 |
| Relations and exclusions | 20 | 3 | 12 | 683 |
| Explicit zero first | 18 | 3 | 12 | 718 |
| Explicit zero last | 19 | 4 | 11 | 717 |

The strongest two variants both score 23/36, with one fewer wrong selection
when zero appears last. On ambiguous episodes alone that version abstained
only once in six. A ranking model's top result does not prove uniqueness,
support a claim that evidence is present or authorize a click. Keep those
checks and assess transfer at the actual PCM boundary.
