# Instruction-aware reranking · 29 December 2026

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
