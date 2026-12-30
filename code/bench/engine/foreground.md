# Speech and the active browser

The installed 0.2.20 counter trial exposed two separate failure paths.
The primary planner can decline to operate when a person asks a direct
question. The second reader behind Wait requires a question mark,
no caution indicator and a judgment of the page, before considering
the purpose of the question. A direct information request can be
declarative. On b420, the primary planner correctly proposed one
tab operation, but the selected destination had been retracted.

## Frozen comparison

Use [foreground.py](foreground.py) with the current E4B and the
[official T-lite-it-2.1 Q4_K_M weights](https://huggingface.co/t-tech/T-lite-it-2.1-GGUF/tree/fc10186e59064c2e74f59c3d5dbce233931b3b81).
The latter is an additional Russian Qwen 3 adaptation with tool training.
The development loader verifies its SHA-256. No installed model changes.
Use the same server build and its model-specific templates. Compare the
original 60 ordered proposal cases separately with expanded.py. Record
performance, sampled endpoints and GPU use. These are isolated diagnostics.
No window, speech decoder, approval or input owner is involved.

**Inquiry** assumes a final Wait and one stable reading. It measures
whether we should *look for* a visible line, before the actual evidence
selection, scope and delivery checks. It ignores other session vetoes.
Each strategy keeps E5, dictation and quotation checks, same-page scope
and an independent question ownership judgment. Compare the 0.2.20 gate
with these common checks alone, a counterfactual query and requiring
both the query and the existing purpose judgment. The latter two methods
do not assume punctuation or the absence of a possible correction. Test
80 questions from another author. Positive groups are direct and current.
A candidate for further study must improve positive coverage on the same
model without introducing any erroneous positive on other, quoted or
effect. Even success here cannot authorize navigation or an answer.

**Identity** assumes a single named visit. It tests the current resolver,
a reversed catalogue and a model selecting an exact span of the speech
without seeing any titles, then interpreting it against the open
catalogue. The last two also serve separately as potential vetoes
on the first. On 32 new cases report missed visits separately from
selections of the wrong tab, including for a withdrawn request.
An erroneous positive rules out an independent source of choices.
Consider a veto only if it reduces errors and retains most correct
positive choices. Never use a disagreement to redirect an operation.

Use one private Vulkan service at a time, never concurrent with another
trial. In assessment of a recovered prior error, distinguish a prevented
effect from a successful correction. Do not mix the old cases into
the new scores. Both data files are literal assignments held separately
until the benchmark is frozen.

## Additional veto after the first E4B run

The first E4B trial admitted a possible lookup for six wrong sources
with the counterfactual reader, even after retaining the old purpose
check. Do not ship either. In [elsewhere.py](elsewhere.py), add an
independent negative test for external requirements. Compare a Russian
and an English prompt, and their intersection. On the first diagnostic
reuse previously recorded judgments. On a new 80-item set run all
judgments again. The initial proposed candidate for any change is the
intersection of both new checks with all previous checks from the
counterfactual and purpose variant. Reject if a single negative is
incorrectly admitted or fewer positive questions are retained than
at baseline. No verdict may itself open a source, enter a control,
scroll or supply the answer. Historical counter questions use only
the new source checks, unconditionally, for attribution of failures.

## Installed incident and new selection study

The [referent sample](referent_cases.py) had SHA-256
8432581677136adbc502c095f3250de179a1d019ae7cbee67edd7a1c9ebc8ade.
The [first inquiry sample](inquiry_cases.py) had SHA-256
a575f709eb5eec65b2155543ea837ccfb13d4e1c0789cf71a9e9f2a343c71a79.
The comparison was frozen at f71d977 before both files were released
in f1dd39b. Results under .local/independent/admissions21. The new
source requirement check was frozen at 579e43a before the [second
inquiry sample](scope_cases.py) was opened in 84e7604. SHA-256
b9b4b22760ab4a331770d54095bd3412cabcc78e10a475e1b221ad8cc06ac021.

| Model and method | Right visit / 24 | Right abstention / 8 | Wrong nonempty / 32 | Median ms |
|---|---:|---:|---:|---:|
| E4B, 0.2.20 | 17 | 1 | 12 | 508 |
| E4B, reverse | 19 | 0 | 13 | 664 |
| E4B, span | 15 | 2 | 11 | 944 |
| E4B, original and reverse | 16 | 3 | 9 | — |
| E4B, original and span | 13 | 6 | 5 | — |
| T-lite, 0.2.20 method | 8 | 4 | 11 | 1,293 |
| T-lite, reverse | 11 | 6 | 6 | 1,872 |
| T-lite, span | 7 | 5 | 7 | 2,125 |
| T-lite, original and reverse | 7 | 7 | 4 | — |
| T-lite, original and span | 4 | 7 | 1 | — |

Each method starts with a given named visit, even for an utterance
on which the actual planner would abstain. A visit with no choice is
incorrect on a positive. The methods sometimes agree on the wrong
destination. The T-lite combination that makes the fewest wrong choices
misses 20 requested visits. Do not substitute it. Identity comparisons
sampled 497 and 1,092 engine states respectively with no unexpected
TCP endpoint, peak RSS 7,070 and 8,094 MiB and a maximum compute
reading of 100% on the Radeon. The current and reversed catalogues
used different prompts. Templates were specific to each model.

The [Counter stress check](first_report.py) is a disclosed regression.
It tests all six arrangements of three inactive tabs, each with plain
and decorated captions. The captions are invented variations on the
fixture. The single b420 transcript remained unchanged. The original
E4B resolver chose the wrong destination six times. Both alternatives
disagreed with all six errors and retained the six correct choices.
The veto-only approach would therefore have six correct visits and
six abstentions. This is one incident, not twelve independent repairs.

On the 15 new items triggering the existing speech caution, requiring
agreement with the reverse resolver retained all five correct E4B
choices and reduced wrong nonempty choices from ten to seven. Requiring
the span retained three and left four wrong. The [earlier extraction
study](../../docs/desktop-ranking.md#extractive-resolution-of-a-revised-choice)
also found wrong agreements. 6b0c15a adds the reverse check to the
specific case of a disputed single visit. It never grants a move.
The updated annotation path must repeat the check. The five inert
[regressions](../revision/retracted.py) initially failed with twelve
assertion failures including subtests and then passed. No evidence
here establishes that the remaining wrong proposals would pass the
other safety checks or that all such proposals will be caught.

In the separate 60-task test T-lite gave 17/20 and 8/15 correct tool
sequences, and 6/25 direct abstentions on negative requests. Median
TTFT 689 ms and total 1,034 ms, 9.16 seconds to initialize including
weight verification. 8,082 MiB peak RSS, 511 samples, no unexpected
TCP endpoint, peak Radeon compute 100%. The runtime returned the
Qwen blank thinking preamble from the model's own chat template. This
is a different test from the binding study. See the [earlier baselines](../../docs/desktop-engine.md#larger-text-models--0409-local)
for the same 60 proposals. Both models made mistakes on reported speech.

## Detecting a competing topic in the final words

The [suffix veto](../relations/tails.py) at f944403 is a retrospective
analysis using MiniLM and E5 on CPU. It compares all final substrings
of one through 24 words against every observed title. It uses no
word list or prescribed syntax. Only a disagreement with the proposed
identity can remove a candidate. The timings include scoring titles
and suffixes for both operating points and exclude loading. No input
or language model calls. Log .local/independent/origins21/tailproof.txt.

| Veto alone | Wrong remaining / original 12 | Correct lost / original 17 | Correct lost / 40 if given the right tab on a separate set |
|---|---:|---:|---:|
| Strict rival | 9 | 0 | 6 |
| Relaxed rival | 6 | 2 | 11 |
| Strict rival or no support with caution | 2 | 4 | 21 |
| Relaxed rival or no support with caution | 2 | 4 | 19 |

The last column uses the prior [72-case test](../relations/repair_blind.py)
with 40 intended single visits. Across all 238 possible wrong changes
on that set the strict rival would still admit 170. Median time on
the 32 original catalogues was 95.2 ms, on the 12 b420 variants 77.5 ms,
and on the 72 older inputs 85.8 ms. Every variant of the veto stopped
the six wrong choices in b420 and kept the six correct choices.

In cb0edce only a disputed single visit pays for this check, with
the same strict criteria used for early title matching. On the 15
cautioned items above it would remove one more wrong target after
the reversed catalogue and keep the five correct targets. Neither
method determines where to go. A second acoustic reading can veto
but cannot supply an additional candidate. All eight inert checks
passed including expiration between encoder calls and clipped inputs.

## First question study

Entries count potential evidence lookups. The first two columns are
positive groups. The last three are unwanted admissions. Each group
has 16 items. Even a correct admission still needs evidence. This
is a diagnostic with an assumed Wait, not a task completion score.

| Model and policy | Direct | Explicit current | Other source | Report | Effect |
|---|---:|---:|---:|---:|---:|
| E4B, 0.2.20 | 2 | 8 | 2 | 0 | 0 |
| E4B, ownership and common checks | 14 | 16 | 8 | 0 | 10 |
| E4B, counterfactual | 14 | 16 | 6 | 0 | 2 |
| E4B, counterfactual and purpose | 7 | 16 | 6 | 0 | 0 |
| T-lite, 0.2.20 policy | 4 | 6 | 0 | 1 | 1 |
| T-lite, ownership and common checks | 14 | 13 | 6 | 1 | 11 |
| T-lite, counterfactual | 14 | 13 | 6 | 1 | 10 |
| T-lite, counterfactual and purpose | 11 | 12 | 4 | 1 | 4 |

Median times in ms for E4B versus T-lite were 417 vs 1,000 for
the visible source question, 256 vs 765 for purpose, 236 vs 705
for ownership, 252 vs 753 for a specific source and 219 vs 652 for
the counterfactual test. These are grouped warm judgments. Both
workers reached 100% on the Radeon compute counter with no unexpected
TCP endpoint in 746 and 2,086 samples respectively. The E4B test of
the disclosed twenty non-visit transcripts admitted none of the 12
direct questions under the assumed Wait policy. The proposed variant
with purpose admitted seven of twelve and zero of eight controls.
The six misses on source identity above still rule it out.

The [source-only veto](elsewhere.py) retained 14/32 direct or current
questions on the earlier set and 18/32 on the new set. It missed
0/48 and 2/48 undesirable requests respectively. The old policy
had 10 and 9 positive admissions, and 2 and 0 undesirable ones.
On the second file a request about a calendar and one to move to
the end of a list survived. Although a real document reader could
still refuse, this fails the prospective rule. Do not adopt it.
See .local/independent/origins21. In the separate historical control
the two source checks alone retained only four of twelve factual
requests. Just one also satisfied the counterfactual and purpose checks.

## Can an actual document disprove a plausible answer?

[visible.py](visible.py) compares the original passive reader with
an additive inspection, on 48 new synthetic documents. An independent
author supplies two visible sentences, speech, the title and expected
answer. Alternate the order of the sentences. Assume Wait and one
final ASR reading. Preserve the original behavior for original admissions.
New admissions need the counterfactual speech and purpose tests, the
common speech checks and a supported passage from the actual grounder.
The new check can only veto an already selected line on the basis of
the source, content or scope. The model cannot select any other line
or action. A miss is preferable to showing a wrong or unsolicited
answer. Reject the extension if any new incorrect answer appears
or if no more valid requests are answered. This compares visible
text only. It cannot certify audio, UI freshness or transfer.

The comparison was frozen at da2bec0. The independent [documents](proof_cases.py)
were opened at cd55f2d, SHA-256
9da8c97a8a7adac187ec27ab19731ee2b3d0448fd193a93eb9ad58407aeb0a1f.

| E4B policy | Direct | Explicit here | Wrong source shown | Missing fact refused | Operation refused | Report refused |
|---|---:|---:|---:|---:|---:|---:|
| Current | 2/8 | 3/8 | 1/8 | 8/8 | 8/8 | 8/8 |
| Additional lookup | 5/8 | 7/8 | 3/8 | 8/8 | 8/8 | 8/8 |

Both showed a line from reviews when the speaker required a warranty
certificate (16). The additional lookup accepted customer reviews in
place of a product passport (19) and a magazine in place of a park's
own website (21). Despite seven additional correct answers, reject
the extension. The existing reader also has a known source error.
Median lookup time for eligible trials was 1,435 ms, excluding admission.
The engine reached 7,105 MiB RSS and 100% on the Radeon compute counter.
No unexpected TCP endpoint was seen in 654 samples. See the local
logs in .local/independent/grounded21/visibleproof.txt and
.local/engine-lab/proof-786623602.json.

## Isolating provenance from the apparent answer

[provenance.py](provenance.py) tests whether showing the answer itself
makes it too easy to substitute another source. Keep all common
speech checks on a hypothetical Wait and require either ordinary
admission or the speech-only counterfactual plus purpose and ownership.
No additional admission if speech is frozen. Require the previous
line verification on all candidates except the baseline. Compare
two independent vetoes before seeing eligible answers. One sees the
title alone, excluding the passage. The second requires the absence
of a specified source, using a constrained extract from speech alone.
Also measure the intersection. No action, actual screen or item
outside the visible text can be selected. A screen can never initiate
this passive inquiry.

On both the prior 48 documents and 60 new held documents require
no incorrect answers, no loss of current correct outcomes and more
correct positive answers. If more than one alternative qualifies,
prefer more correct answers and then fewer calls. Retain all groups
and original rules even if none qualify. A positive diagnostic would
still require fresh speech and separate verification in real windows.

The new [documents](reading_cases.py) had SHA-256
dbc72cd68b34eba51f6dd06bdd94bb0a0b3fe14ccd06eacaca1266e0003e646d.
The method was frozen at 86ef06b and the cases released at 28c35c3.

| Rule | Prior correct /16 | Prior wrong source /8 | New correct /20 | New wrong source /10 |
|---|---:|---:|---:|---:|
| Original | 5 | 1 | 2 | 0 |
| Line | 9 | 2 | 6 | 1 |
| Title | 8 | 0 | 6 | 0 |
| Copy | 9 | 2 | 6 | 0 |
| Both | 8 | 0 | 6 | 0 |

All rules refused all 24 prior and 30 new missing facts, requests for
operations and reports. The title method kept every prior success and
every new baseline success, with fewer calls than combining both vetoes.
On the new documents it answered two of ten direct requests and four
of ten that specified the current page. That leaves fourteen unanswered.
Median additional title cost was 516 and 556 ms respectively. Some
inert controller tests ran during the measurement. Radeon compute
peaked at 100%, memory at 7,102 MiB. No unexpected TCP endpoints
over 738 and 796 rounds. See .local/independent/last22/provold.txt,
provnew.txt and the raw records in .local/engine-lab/byline-790719779.json
and byline-790849595.json.

In the application only an unchanged Wait on a browser can be
reconsidered this way. Preserve the existing speech vetoes. A
statement need not have question punctuation to request information.
Another acoustic reading can veto the inquiry, source or line. The
document must be unique and completely named. The result is a
single already visible Text item, subject to repeated provenance,
visibility and focus checks. No reveal or control invocation can
result from this extension. The initial forced Wait harness refused
the renamed entry point before launch. The instrumentation now
requires all three new entry points and verifies that the passage
does not reach the title-only check.
