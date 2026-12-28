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
