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
