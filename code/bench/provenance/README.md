# Fine-tuned title compatibility as an extra refusal

## Frozen protocol

This is a supervised alternative to the [frozen-feature study](../engine/external_source.md).
The question is whether updating the final four RuModernBERT-NLI layers
helps distinguish a named publication from a plausible alternative. The
model sees one utterance and one title. It never sees a passage, action,
answer, candidate index, alternative title or the historical admission.
The evaluation is exploratory because the 239 cases are already public.
No new holdout is part of this experiment.

The only supervision comes from the 60 topics in
[publication_fit.py](../engine/publication_fit.py), pinned at SHA-256
`0d652043a853b82fe5e97bc06a3b778009ed195ea2ece4049320997fe833ee9a`.
Use precisely the 420 pairs in [publication_probe.population](../engine/publication_probe.py).
For each topic, a direct request and a current-page request can use either
nearby title. A named request has one matching title, one close alternative
and one unrelated alternative. No generated examples or mined negatives.
Preserve the acoustic quote transformation used in the original comparison.

The input uses the pinned tokenizer's own two-sequence template, speech
then title. Reject malformed or overlong pairs, with no truncation. Pool
non-special tokens separately by their tokenizer sequence ID. Each batch
holds two complete topics. [roles.encoders](../actors/roles.py) verifies the
local Feudor2/rumodernbert-nli snapshot at revision
`2a56d4f23712d13945b4012bdc17dcf1c4aa63df`, loads only safetensors
and caches the inputs to the last four layers. The linear heads match the
existing [portable exporter](../actors/portable.py) in dimensions.

* **t** predicts direct, explicitly current, named match, named near miss or
  named unrelated from the classification token.
* **a** predicts unrestricted, named match or incompatible from the same
  token with a coarser target.
* **p** predicts the role of speech from pooled speech positions using
  channels 0 through 2, and compatibility from pooled title positions
  using channels 3 and 4. Title pooling includes all title tokens.

Take the mean of three signed margins. For t use log-sum-exp of the three
compatible logits minus log-sum-exp of the two incompatible logits. For a
use log-sum-exp of the two compatible logits minus the incompatible logit.
For p subtract pooled channel 4 from pooled channel 3. Treat this as a score,
without assuming independence or calibrated probabilities. During training
also penalize failure to rank the named match above both alternatives
by one unit using softplus. The cross-entropy weights and ranking weight are
fixed in [experiment.py](experiment.py). Seed 274691, nine epochs, AdamW,
head learning rate 0.0015, tail learning rate 0.00003. No checkpoint selection.

## Scoring and rejection rule

Only after both graph exports finish, load the pinned cases in the order
of [contrast_source.dev](../engine/contrast_source.py) and the original
239 decisions in `.local/engine-lab/contrast-799881474.jsonl`, SHA-256
`b39309af57f22a8263688438e0a440ea7b611cc25c19333d8619506e399c0916`.
Check ordinals, groups and original positive counts. The historical
`actual > 0` is the same proxy for the original source_permits admission
as in publication_probe. Do not rerun or rescore the local language model.
Keep an admission only when that original condition and the new signed
margin strictly above zero both hold. Neither head can overturn a refusal.

The original study reported the following retained decisions for its
full frozen features. In the last column fewer is better.

| Method | Direct / 46 | Current / 46 | Named / 36 | Wrong / 111 |
|---|---:|---:|---:|---:|
| Original | 43 | 39 | 32 | 13 |
| MiniLM | 28 | 20 | 14 | 5 |
| E5 | 33 | 26 | 16 | 2 |
| Frozen NLI | 19 | 7 | 5 | 2 |
| Required | ≥35 | ≥32 | ≥26 | 0 |

Require zero wrong admissions including the incident at index 0 and
at least 80% of original admissions in each valid subgroup. Require
median added cost at most 300 ms over originally admitted pairs. Both
FP32 and INT8 must pass separately. Report every changed admission under
quantization. No threshold or formula may be selected using these outputs.
Even success would require independent testing before considering a
product change. This does not measure final answers, ASR or UI effects.

Use the existing graph exporter with its numerical guard against eager
FP32 on numerical fixtures. The numerical fixtures supply no training
observations. Check the export receipt and model hashes before use.
Run one ONNX Runtime CPU session at a time with two intra-op threads,
one pair at a time, no padding. Warm up on seven training pairs. Include
tokenization, forward pass, pooling and margin in each timer. Report load
time separately. Report median and nearest-rank p95 over all 239 calls.
The older study's latencies included training feature extraction, so these
times do not constitute a paired speed comparison.

## Local reproduction

Use native PowerShell with the private development interpreter. The
lightweight check reads only source files and the disclosed data.

~~~powershell
.local/py/python.exe -I -B -X utf8 bench/provenance/experiment.py --check
~~~

Reserve an exclusive CPU window for the following command. The experiment
uses the local `.local/lab`, `.local/actors-graph` and `.local/nli-lab/russian`
paths. It does not fetch models or use an application, microphone or browser.

~~~powershell
.local/py/python.exe -I -B -X utf8 -X faulthandler bench/provenance/experiment.py --live
~~~

Each run uses its own `.local/provenance-<number>` folder. Keep the printed
SHA-256 of `evaluation.json` with the console capture. The report contains
only numerical judgments, groups, timings and provenance. The two graphs
each require their sibling weight file. Exit 2 is a measured rejection.
An exception or absent evaluation receipt is an incomplete run.
