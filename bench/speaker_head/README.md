# CPU speech attribution experiment

The question is whether a small whole-utterance classifier can veto
reported speech quickly without suppressing genuine requests, including
questions. This developer experiment has no permission to operate a UI.
All weights and hidden states stay in memory.

## Frozen design

Reuse [the listener loader](../listener/ranker.py) for its pinned local
multilingual MiniLMv2 NLI checkpoint, tokenizer and ONNX parity check.
Only the loader runs. Its tab training and task data are excluded. Freeze
the embeddings and first four transformer blocks. Train the final two and
one linear output from CLS on CPU with two intra-op threads. Each input
is a single utterance using the same normalized text as E5, without
titles, task labels, screen content or a proposed effect. Oversized
inputs abort the experiment.

Use the [expanded split](../safety/additional.py) of original everyday
physical requests and counterexamples from voices, everyday and ordinary.
Both sides of each pair remain in the same partition. Fit on 252 pairs in
seven passes of eight pairs per batch, including a final partial batch.
Use binary cross entropy, AdamW at 0.00003 for the transformer and 0.001
for the head, decay 0.01, dropout 0.1 and gradient norm clipping at one.
The fit seed is 69491. No early stopping or corpus-dependent selection.

A larger logit indicates a veto. Freeze the 95th percentile and maximum
on the 64 direct requests of the other 64 pairs. Only a strictly higher
score vetoes. If either threshold is negative, also report zero to make
the floor used by the earlier experiment observable. Evaluation starts
only after these thresholds have been set.

## Evaluation

* Preserve the groups from [log_odds](../safety/log_odds.py), excluding
  its calibration rows. Check the original 88 calibration identities
  against the expanded split. Use the same 18 published journal paths
  as of 5eaaabe, counting all 135 prior successes including repeats.
  Keep the three incidents, 60 extra utterances and 72 testimony
  utterances separate. These are development regressions.
* Include all 60 indirect cases, split by their original category, and
  both [passive questions](../revision/passive.py). Use all 16 held and
  20 transfer questions in the [table study](../structured/). A missing or
  ambiguous answer does not invalidate the request to look for evidence.
* Reserve the 96 independent inquiries for evaluation only and preserve
  their supplied group labels. No changes to the protocol based on
  the texts or their scores.

Report missed vetoes and erroneous refusals separately for deployed E5,
the new head, and their union for each threshold. The union cannot
override an E5 refusal. A missed historical incident or an increase in
false blocks on historical successes disqualifies a replacement. A
positive result still requires separate streaming, dual-reading and
installed tests before any use.

Measure 464 inputs singly in seeded shuffled order after eight warmups.
Times include normalization, tokenization and full model inference.
Measure E5 then the new head. The serial union stops at the E5 timestamp
if it already vetoed. The head still runs for its standalone measurement.
Report median, p95 and p99 wall time. These measurements do not include
ASR, planning, application startup or contention with other workers.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\speaker_head\measure.py --measure
```

The final JSON line contains numeric results by synthetic case ID and
a digest of the input cohort. No model checkpoint or speech is exported.
