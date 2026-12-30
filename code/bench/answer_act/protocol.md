# A request for an answer vs an operation

The [earlier diagnostic](../page_reader_holdout/results.md) treated a
reported, cancelled or nonlocal question as inappropriate for an answer
on this page. Its two classifiers admitted 21 of 40 information needs
and 7 of 20 controls. Missing facts count as questions in this study.
The selection layer must later refuse an answer when evidence is absent.
A quoted question and a request to visit another source are controls.
The prior data are public. This is diagnostic only.

Use [two projections](probe.py) on the same 60 utterances. No document,
navigation, ASR, microphone, task execution or display. Apply the existing
embedded speech veto. One projection asks for the kind of response that
would fulfil the person's intention. The other projects whose question
remains outstanding and whether it requires work elsewhere. Require both.
Count the separate projections and time from text input including both
calls, excluding public reset. No positive permissions from this study.

Use the installed private interpreter and the [guarded worker](../effects/runtime.py)
with the 2 GiB commit floor. Invoke -I -B -X utf8 bench/answer_act/probe.py
with --check for the inert data check and --live for measurement.
Require at least 34/40 and zero false acceptances on a complete,
clean run to consider a separate held-out comparison. No substitutions,
trained language templates or removal of current application vetoes.
