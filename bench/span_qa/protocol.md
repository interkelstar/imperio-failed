# Extractive evidence on the released paragraph bank

This is a fixed CPU text experiment on all 60
[released scenes](../page_reader_holdout/results.md), in file order.
The questions and answers were already public at design time. No
training, threshold search, case-specific routing or acceptance claim.
The reader only ranks evidence. It does not infer a speaker's authority
to ask, obtain permission to display text, ground an action, read a real
screen or run speech recognition. A screen instruction remains data.

## Files and attribution

Use the unmodified
[deepset XLM-RoBERTa base SQuAD 2.0 release](https://huggingface.co/deepset/xlm-roberta-base-squad2/tree/a5fab9908c8d856e8c583fd41ba6d92444e46477).
Credit deepset. The
[card](https://huggingface.co/deepset/xlm-roberta-base-squad2/blob/a5fab9908c8d856e8c583fd41ba6d92444e46477/README.md)
identifies [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
and SQuAD 2.0 training. Performance on these Russian questions is unknown.
The repository is used for model data only. No pickle checkpoint,
executable repository code, Hub loader, external service or cloud fallback.
No asset belongs to the desktop package.

The private directory `.local/span-qa` contains the six files from the
pinned release, the [license text](https://creativecommons.org/licenses/by/4.0/legalcode.txt)
as `CC-BY-4.0.txt`, and a copy of [files.sha256](files.sha256).
The seven downloaded files total 1,114,941,361 bytes. The two large
files matched upstream LFS SHA-256. The four short upstream files
matched their Git blob IDs. The live path rechecks all local SHA-256s
before loading. The metadata check skips the weight hash and verifies
its expected length instead.

## Frozen selection

1. Use unedited speech as the question, followed by the page title and
   all five paragraphs in one context. No indices, answer hints, labels
   or group names enter the model. Join document parts with a space.
   Verify that independent SentencePiece encodings concatenate to the
   complete document encoding. Use the original
   [XLM-R pair and vocabulary mapping](https://huggingface.co/transformers/v4.10.1/_modules/transformers/models/xlm_roberta/tokenization_xlm_roberta.html).
   No windowing or truncation. Abort if any input exceeds 512 tokens.
2. Score each contiguous document span of 1 through 30 pieces by the
   sum of its start and end logits. The first token's joint CLS score
   is null. A positive answer must beat null strictly. Reject tied
   maxima, titles, cross-paragraph maxima and empty or unknown-only
   evidence. Never substitute a lower-ranking span after a rejection.
   Report this original-order choice as `direct`. Log the margin over
   null and the winning original one-based paragraph index with local
   zero-based inclusive piece endpoints. The recorded margin is rounded
   only after making the decision.
3. Always repeat with the paragraph order reversed, leaving the title
   first. Map the result to original coordinates as `reverse`. Require
   identical nonempty spans in both orders for `stable`. For `unique`,
   also reject any other paragraph with a within-paragraph span above
   null in either order. These opinions are correlated.
4. For a unique proposal remove its own paragraph, retain every other
   paragraph, then rerun the model in both orders. Require a genuine
   null in each. A tie above null, invalid boundary, title or empty
   span is insufficient. Report the survivor as `verified`. All stages
   before it are diagnostics. There is no fallback to a weaker stage.

The primary evidence screen covers 20 facts, 10 competing paragraphs
and 10 absent answers. Require at least 17 and 8 correct selections
in the two positive groups and zero wrong selections across these
40. A withheld positive is a miss. A wrong paragraph on a positive
or any selected paragraph on an absent answer counts as wrong.
Report the ten reports or withdrawals and ten other tasks separately
as exposure controls. An output on one of them is marked wrong against
the released key even when the passage answers a quoted question.
These 20 controls do not establish attribution, action or source safety.
A successful evidence screen is only a reason to consider a fresh
independent study. The key identifies a paragraph, so an exact paragraph
hit cannot establish the correctness of the returned subspan.

## Commands

From the local repository, using the existing private interpreter and
the existing lab packages. First run the inert checks and dry metadata.

```powershell
& .local/py/python.exe -I -B -X utf8 bench/span_qa/checks.py
& .local/py/python.exe -I -B -X utf8 bench/span_qa/trial.py
```

Only the designated operator starts inference with Imperio and other
model jobs closed. Run once and retain the complete local output.

```powershell
& .local/py/python.exe -I -B -X utf8 bench/span_qa/trial.py --run
```

The explicit installed library class loads only the pinned safetensors
state on CPU. Check the historical position index buffer against the
library's reconstructed constant before strict weight loading. Use eager
FP32 evaluation, two compute threads, one interop thread, no batching,
no warm-up and no alternate backend. The interpreter blocks outgoing
Python socket operations and subprocess launches. Use the existing
owner mutex, check idle servers, sample the host for IP endpoints and
require at least 6144 MiB available RAM and 5120 MiB commit headroom
initially. Abort below 3072 and 2048 MiB respectively at sample points.
Measurements before and after loading and after each case cannot exclude
brief excursions. An exception or absent final record invalidates the run.

Report startup separately. Each case begins before preparation of the
first document and ends after the final applicable decision, including
tokenization, all model calls and rejection checks. No winner is needed
to count a time. Report first pass, total, selected and correct selection
times with sample size, median, nearest-rank p90 and maximum. Whole
run wall time also includes ownership and the load. Nothing is shown
to a user.
