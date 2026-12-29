# Speech relations before a visit

CPU study only. No UI, device, model server, application store or
dispatch. The two authors of [A](train_a.jsonl) and [B](train_b.jsonl)
supplied 144 distinct utterances each. No generated substitutions,
tab names from an observation or benchmark cases in training.
Evaluate the two previously disclosed [source](../referents/held.jsonl)
and [evidence](../referents/questions.jsonl) sets and a separate
author's 64 requests after freezing this experiment.

[Annotations](material.py) distinguish current context, another source
and no clear request. Inside a request, mark the active source,
excluded referent, outstanding information and remaining action.
Only alphanumeric speech pieces reach the models. The E5 tokenizer
offsets map subwords to the original token labels. Fit [small heads](graph.py)
over frozen local token representations, with and without supervision
of directed relations from active source words to three other roles.
This tests requests with at most one new source. Marking two active
sources as one would lose their order. No history or attempt to infer
an authorization from model logits.

Use CPU, seed 14703, standardization by training features only,
two adjacent words for context, one role loss plus one speech scope
loss and a separate two-output loss for outstanding questions and
actions. Weight the additional arc loss by 0.55 where present. Use
24 passes and retain the last weights in RAM only. For each of the
two models, count predicted questions if token labels, linked words
or the question probability at least 0.5 indicate an outstanding
question. This is a conservative signal for incomplete work.

[Compare](compare.py) the same scope prediction with whole-speech
retrieval and with the extracted role plus a quarter contribution
from whole speech. Include the active source. Report top choices and
strict choices requiring at least 0.8 away probability for a visit,
agreement on the same row, similarity at least 0.80 and margin 0.025.
A strict role choice also excludes the top match for an excluded
source. Reverse the non-current bank and remove every requested
destination in a separate calculation. Only speech and live strings
enter the predictor. Labels determine scoring and removal only.

Score wanted, missing, wrong and unwanted visits, residual answers
and actions, questions invented on simple visits, identity changes,
and nonempty visits after removing the intended destination. On
cases with evidence, count correct source and scope, detected question
and correct passage jointly. Missing evidence counts only with a
question and a correct source. Report separately the fraction with
available evidence. A correct line alone assumes an oracle document.
The experiment does not observe an application, a change in a
document or acoustic revisions. A missing factual request prevents
reliance on these heads to declare completion. Any wrong or unwanted
destination excludes dispatch. Measure speech and additional query
encoding separately with a target of 40 ms p95 on this machine,
excluding cached content. No adaptation on the test data.

Run via the project interpreter with -I -B -X utf8 bench/arcs/compare.py
for corpus checks, adding --live for model inference and --fresh followed
by the reserved SHA-256 for the independent set. Keep the synthetic
journal under .local. The system audio and application stack must be idle.
