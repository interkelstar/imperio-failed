# Is this specific request still intended?

After the [ordering experiment](../clause/results.md) a reviewer
suggested verifying each candidate against the entire utterance.
This is a test of a potential reason to **withhold** an operation.
No recognition, executable instructions, UI, action or authority.
The question concerns an identified part of speech. In particular
the correct decision can differ between two objects even when the
action would be the same.

For each of 960 old training texts pair the utterance with each
marked request in turn. Use a single additional independently marked
span on reported speech (absent in the original annotations).
Full speech and candidate are normalized separately. A cross-encoder
takes both, without a proposed action label, class of the utterance,
known boundaries in the full text or any other candidate. Use the
verified multilingual MiniLMv2 on CPU. Fit a shared binary head and
the last two layers for nine passes. Include a pairwise ranking loss
inside each replacement. Keep ordinary additions as two independent
positives. A wrong candidate pair cannot be repaired using knowledge
of the expected number of requests. The more expensive Russian model
is outside this comparison given the time for multiple serial checks.

Test once on a new independently reserved bank of 20 plain requests,
20 additions, 20 repairs, 20 cancellations and 20 reported or
hypothetical requests. Require 100 unique normalized items outside
the training, role, clause and Strata sets. Measure any overlap of
individual request text. Use only the independently designated
candidates to test the verifier in isolation. This is privileged
information unavailable in deployment. At 0.85 or higher the candidate
is judged current, at 0.15 or lower retired, otherwise unresolved.
Report raw decisions at 0.5 too. Require both sides of at least
15/20 repairs strong and correct, no strong reversal on any pair,
at least 36/40 strong correctly rejected controls and no more than
one turn with any mistaken strong rejection of a real request.
Require CPU median under 60 ms and p95 under 80 ms per pair.
An unresolved candidate cannot be counted as a rejection or an
endorsement. Retain all predictions and latencies.

As a secondary transfer test use each distinct actual prefix with
a current, exact, active proposal from [Strata](../strata/results.md).
Only allow unsealed proposals before release whose complete normalized
words remain a proper prefix of the final reading. The model sees
that prefix and the final words. Preserve missing opportunities.
Do not manufacture fragments from the expected actions. To interpret
the results count exact full first parts among actual candidates
after inference, separately from shorter and later fragments.
A first part of a compound request should survive, a replaced first
part should not. Do not infer the final action from abstention.
This cannot show early authorization on any revision.
