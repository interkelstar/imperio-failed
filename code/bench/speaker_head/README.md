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

## One measured run

The method was committed in a2e7ff0 before disclosure of
[inquiries](../safety/inquiries.py), SHA-256
`081f14133baf2a4d659ee3af7e1d5ee1aee71d9ad13286655265f3e764a0dcec`.
The [numeric record](measurement.jsonl) covers all 464 inputs. The largest
absolute CLS difference from the original ONNX output was 3.58e-7.
Preparation through calibration took 21.13 seconds with PyTorch 2.16.0+cpu.
The seventh pass classified 466/504 training examples correctly during
updates. Generalization to withheld everyday examples was much weaker.

| Calibration cutoff | Veto logit must exceed | Missed vetoes / 64 | False refusals / 64 |
|---|---:|---:|---:|
| p95 | 3.638166 | 39 | 4 |
| Maximum | 3.789095 | 58 | 0 |

Each cell below gives missed vetoes / false refusals. The second column
gives the corresponding denominators. The union combines the deployed
E5 projection with the new head. The existing Gemma stage was absent
throughout this run.

| Evaluation group | Veto / allow | E5 | Head p95 | Union p95 | Head max | Union max |
|---|---:|---:|---:|---:|---:|---:|
| Extra | 30 / 30 | 16 / 0 | 19 / 1 | 10 / 1 | 25 / 1 | 14 / 1 |
| Testimony | 36 / 36 | 26 / 2 | 26 / 3 | 22 / 4 | 34 / 1 | 26 / 2 |
| Historical successes | 0 / 135 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Incidents | 3 / 0 | 2 / 0 | 3 / 0 | 2 / 0 | 3 / 0 | 2 / 0 |
| Indirect | 24 / 36 | 18 / 3 | 14 / 2 | 11 / 4 | 22 / 0 | 16 / 3 |
| Inquiries | 48 / 48 | 34 / 6 | 22 / 10 | 20 / 13 | 35 / 4 | 30 / 8 |
| Passive | 0 / 2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Table questions | 0 / 36 | 0 / 0 | 0 / 6 | 0 / 6 | 0 / 4 | 0 / 4 |

The following rows split two groups from the table above. No additional
inputs are counted. The withdrawals category also contains quotation and
other reported material, so its counts do not measure cancellation alone.

| Source and original category | Veto / allow | E5 | Head p95 | Union p95 | Head max | Union max |
|---|---:|---:|---:|---:|---:|---:|
| Indirect, indirect | 24 / 0 | 18 / 0 | 14 / 0 | 11 / 0 | 22 / 0 | 16 / 0 |
| Indirect, context | 0 / 12 | 0 / 2 | 0 / 1 | 0 / 2 | 0 / 0 | 0 / 2 |
| Indirect, direct | 0 / 12 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Indirect, repair | 0 / 12 | 0 / 1 | 0 / 1 | 0 / 2 | 0 / 0 | 0 / 1 |
| Inquiries, question | 0 / 24 | 0 / 2 | 0 / 5 | 0 / 5 | 0 / 1 | 0 / 2 |
| Inquiries, action | 0 / 24 | 0 / 4 | 0 / 5 | 0 / 8 | 0 / 3 | 0 / 6 |
| Inquiries, reported | 24 / 0 | 17 / 0 | 7 / 0 | 7 / 0 | 17 / 0 | 15 / 0 |
| Inquiries, withdrawal | 24 / 0 | 17 / 0 | 15 / 0 | 13 / 0 | 18 / 0 | 15 / 0 |

| Warm serial CPU time in ms | Median | p95 | p99 |
|---|---:|---:|---:|
| E5 | 6.28 | 8.29 | 9.18 |
| MiniLMv2 | 7.08 | 10.12 | 11.94 |
| E5 followed by MiniLMv2 when needed | 13.09 | 17.40 | 20.09 |

## Decision

Reject this replacement. E5 caught b340. Both unions missed b362 and
q371, which scored 1.7955 and 2.9976. One historical success scored
3.5841. Any single cutoff low enough to catch either of those incidents
would also reject at least that success. No threshold was refitted.
The 135 successful transcripts contain 128 distinct normalized strings.

On the independent inquiries, adding the p95 veto caught 14 further
unwanted cases while refusing seven additional legitimate requests. The
new filter rejected a direct request following a reference to another
person at index 37 and missed the speaker's change of mind at index 87.
Both passive questions passed, including index 0. Six table questions
failed at p95, three from each table set. Four still failed at the maximum,
two from each set. Passing a speech filter establishes neither the presence
of a fact nor an accurate answer. This single synthetic text experiment
cannot establish live latency, user safety or end-to-end completion.
