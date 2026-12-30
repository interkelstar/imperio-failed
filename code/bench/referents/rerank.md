# Instruction-aware reranking · 29 December 2026

## Result

**Reject for source selection and answer authorization.** The
comparison was frozen in 1344254 with an import path fix in 9291e76.
The [reservation](questions_seal.md) in f6a7d45 matches the
[48 fresh cases](questions.jsonl) released in 23936d1. These are
text results on a local CPU with no execution. A successful passage
match assumes the correct page was already available.

| Candidate | Right | Wrong | Missed | Unwanted | Clean | Median ms |
|---|---:|---:|---:|---:|---:|---:|
| Old titles, FP32 top | 23 | 1 | 0 | 24 | 0 | 919 |
| Old titles, FP32 one yes | 14 | 0 | 10 | 14 | 10 | 919 |
| Old titles, INT8 top | 20 | 3 | 1 | 22 | 2 | 318 |
| Old titles, INT8 one yes | 11 | 0 | 13 | 14 | 10 | 318 |
| New titles, FP32 top | 18 | 3 | 3 | 15 | 9 | 1,040 |
| New titles, FP32 one yes | 8 | 0 | 16 | 5 | 19 | 1,040 |
| New titles, INT8 top | 17 | 3 | 4 | 20 | 4 | 301 |
| New titles, INT8 one yes | 6 | 0 | 18 | 7 | 17 | 301 |
| New passages, FP32 top | 21 | 6 | 0 | 4 | 0 | 1,308 |
| New passages, FP32 one yes | 6 | 1 | 20 | 3 | 1 | 1,308 |
| New passages, INT8 top | 17 | 10 | 0 | 4 | 0 | 409 |
| New passages, INT8 one yes | 12 | 3 | 12 | 2 | 2 | 409 |

On the 19 requests requiring both a visit and an evidence decision
including abstention on missing facts, top ranked both correctly
on 11 FP32 and nine INT8 inputs. The strict gate got zero and one.
For 12 current-page cases the counts were 5/1 and 3/2 respectively.
The unbranched comparison matched all sampled FP32 decisions,
maximum absolute logit difference 0.000021. Dynamic INT8 differed
on three of six strict title decisions and four of four strict
passage decisions on new inputs. Maximum absolute difference 6.61.
An independent branch has different activation ranges from a
batched full sequence. Quantization also required full precision
weights at load, with process peak private memory around 4 GiB.
This implementation did not establish equivalent behavior.

Synthetic journals in .local with SHA-256, in run order

* scores-fp32-1798504312432042900.jsonl ·
  2da38bff6aebbef356b4ef3408612097e632808b8fe7622ccbc97b67e8c8eda0
* scores-int8-1798504387340151100.jsonl ·
  178267aa3e563d514b78da0d93c5a55cadab892fabe84693311ef53002472bd1
* scores-fp32-1798504574088130700.jsonl ·
  4266e6a5bb60b8ecb7ce4087114c0609890f0ccb6a31a2dfe1bc1d19cc7a6562
* scores-int8-1798504713751988400.jsonl ·
  003dcb8f98018d454a92888fa7b3ba4a63325d83cb8d3a0ac4c03a080c230c7f

## Protocol

This comparison is detached from the application. No execution,
approval, microphone or user data. It evaluates a different local
model and scoring method from the [prior comparison](protocol.md).
The [Qwen model card](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B)
describes multilingual instruction-aware reranking with a yes/no
output. [Data only](reranker_data.py) pins the Apache-2.0 weights,
tokenizer and configuration. No repository Python is imported.
The experiment uses the project's local CPU libraries. Neither
the model nor its runtime is added to the installer.

[Scorer](rerank.py) uses a short English system message, the
model's message delimiters and instruction, query and document
fields. Compute the difference between the yes and no logits
at the last input position. The result is a relative score, not
a calibrated probability. The loader uses the native Qwen3 decoder
and just two rows of its tied embedding matrix. The KV cache for
each fixed public instruction survives. Within one question,
branch at the longest exact shared token prefix. Causal right
padding occurs strictly after the scored position. Check a full
unbranched input on every tenth row starting at zero and the last
row. Require maximum absolute FP32 score change below 0.01.
INT8 has separate quantization across activations and can change
decisions. Its branch discrepancy is reported independently.

For each query rank **every** supplied title, including the current
one, in isolation. Keep the unique highest score as the recall
control. Separately require exactly one positive logit difference.
Ties, no winner and selecting the current page abstain from a visit.
The passage comparison gets the true list of candidate lines under
ideal upstream retrieval, independent of title success. The two
parts of an information request must both succeed to count together.
No threshold fitting, tailored wording for named tasks, parser,
label-specific vocabulary or expected answers enter the scoring.
A successful title ranking does not establish permission. A wrong
or unwanted positive precludes using this comparison to authorize
a change of source. No candidate can supply activation, specificity,
speaker, scope, UIA or postcondition checks.

Start with the 48 previously disclosed tasks. Then run the reserved
48 questions on the frozen code with no model or prompt changes.
Report correct, missing, wrong and extra decisions by task as well as
timing, memory, full versus shared discrepancies and joint retrieval.
The same closed inputs can be used once per frozen numeric variant.
All audio, desktop and deployment checks remain separate.

~~~powershell
$p = '.local\py\python.exe'
& $p -I -B -X utf8 bench/referents/reranker_data.py --fetch
$known = '9b0dc891bf013177ca245473b4c7368c67653a24b1c39334483746b004309260'
& $p -I -B -X utf8 bench/referents/rerank.py probe held.jsonl $known
& $p -I -B -X utf8 bench/referents/rerank.py fp32 held.jsonl $known
& $p -I -B -X utf8 bench/referents/rerank.py int8 held.jsonl $known
~~~
