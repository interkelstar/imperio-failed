# Can a later request establish the source for an early visit?

**Try a dry run on long dependent requests. Keep execution disabled.** The
timing model leaves some room on uncut speech even with a relatively slow
exact check. It leaves no such room on the four matched continuations at
the same budget. It also exposes possible mistakes on withdrawn requests.
No accuracy, accelerator placement or real latency is measured here.

## Proposed experiment

The [earlier replay](../batched/retention.md) asks whether a perfect
verifier could save a tab tool emitted during speech. Three of the four
continuations on one native schedule had no such tool. In the
[desktop studies](../../docs/desktop-latency.md), two fast votes could
repeat an error. Reconsidering the same first action on slightly longer
text provides little protection against a speaker subsequently attributing
that action to somebody else.

Use a distinct positive observation. Does the speaker now request a second
operation whose **explicit source is the result of the first visit**?
The first request must independently specify the visit. A source implied
only by a question, a mere ordering of independent tasks, a repeated
mention and absence of an objection are insufficient. Under this rule a
standalone short request uses the normal final path. The studies reviewed
above do not test this dependency as a condition of early action.

1. **Prepare a hypothesis without waiting for a streamed tool.** While
   listening, use the existing complete-character boundary in
   [Session](../../src/desk_session.py) to propose a speech span for the
   first explicit visit. One running proposal and one replaceable pending
   input suffice. A continuing suffix leaves its computation useful as
   long as the original words, epoch, role, history and UI still agree.
   Start with a small local encoder that tags action and source spans in
   speech alone. Ground each proposed source against all visible tabs and
   an abstention alternative using a separately cached title encoding.
   Keep the source offsets, catalog signature and proposed runtime ID in
   the active gesture only. The first call grants no authority.
2. **Test a directed relation on fresh speech.** Score attachment of the
   subsequent request to the source span with a separate relation head.
   Inputs include the entire current utterance, its unfinished suffix and
   span offsets. Train on independently authored discourse relations.
   Include paired continuations, corrections, deferred and negated
   requests, reported speech before and after the imperative, independent
   second tasks and ambiguous references. Require a positive directed
   request and a dependency on that exact source. Unknown, contradictory
   or unfinished evidence fails closed. Preserve a separate speech-only
   path. Screen labels must never turn a negative into permission.
3. **Check the binding in both directions.** Given the source span, does
   the live catalog still select one destination? Given the subsequent
   request in context, could another destination or the current page fit
   just as well? Evaluate all alternatives including no visit, a missing
   target and a changed source. Use the latter comparison only to veto.
   Drop ties, truncated or duplicated identities and every discrepancy
   with the existing title checks. This may leave zero opportunities,
   especially given the earlier lack of CPU title agreement.
4. **Keep the safety boundary.** Replace only repeated speculative
   decoding of the complete tool sequence in the experiment. Keep the
   [speech-only checks](../../src/desk_intent.py) for attribution and
   withdrawal on the exact latest wording. Preserve the existing
   quotation, negation, indirect speech, dictation, cancellation and
   unfinished-speech vetoes. A changed revision invalidates every current
   verdict immediately. A rewritten span or changed scope also discards
   the hypothesis. Reject disagreement with any current plan. Yield to
   the decoder on backlog and preserve the 850 ms packet-age limit.
   Release, new onset, Esc, new gesture, physical input, loss of focus
   and power interruption keep their existing limits. Never wait for
   speculative work on the final path.
5. The first trial ends at the disabled pre-Select boundary. If a later
   independent evaluation supports activation, allow only a single
   reversible visit with a fresh provider, strip, departing document
   and focus check. A new transcript before dispatch cancels the visit.
   Verify the selected item and ownership of the arriving document.
   Replan from verified history for every further step. Keep navigation,
   visible change and the complete answer or movement separate. A later
   retraction stops further work and cannot undo a dispatched action.

The change in the learning task matters. A title classifier can match
the subject of a quotation, and a keep/replace verifier can preserve a
plan on a shared opening. Here a second request must actually rely on
the explicit first result. A future attribution can still reverse both
clauses. No causal speech policy can rule out an unseen suffix.

## Historical timing sensitivity

Run from the root with the development Python. The first command uses
only the two published, hash-pinned inputs of the retention study. The
second adds the two already disclosed local journals referenced in
[desktop latency](../../docs/desktop-latency.md) and shows margins in ms.

~~~powershell
.local\py\python.exe -I -B -S -X utf8 bench\horizon\replay.py
.local\py\python.exe -I -B -S -X utf8 bench\horizon\replay.py --local --detail
~~~

[Replay](replay.py) schedules two independently available workers. The
first takes the most recent changed closed prefix when free. It pays the
full proposal cost even on a miss. The second takes the latest exact
revision while a completed prefix remains continuously valid. It can wake
on the first available proposal. A superseded check occupies that worker
for its full duration. At most one check runs for any revision. There is
no future branch label, target or clause length in either scheduler.

Scoring asks only whether a prefix with at least the reference opening's
word count was available and the current closed text contained at least
three more words. The purpose is to allow some context for the speech
relation. These counts are retrospective annotation proxies, never a
runtime decision. They do not prove the words were correct or sufficient.
For split clips scoring also requires a publication after second onset.
The matched clocks include formed lengths, epochs and release. Charge
each fixture's recorded pair of UIA reads through the disabled boundary.
A window counts only before revision, release and speech end. Count each
episode once, using its first fitting interval.

The optional Flow and short journals lack formed lengths, epochs and
release. Approximate closure by text left of the last space, assume
continuous scope, stop at first seal or reference speech end, and charge
the matched median of 121.31 ms for UIA. For uncut compound requests the
opening lengths are manual annotations. The six linked Flow requests are
b51–55 and b58. The repair, withdrawal and reported request are b57,
b59 and b60. The remaining three have an independent subsequent visit
or no initial visit. The four short tab-to-scroll requests are c01, c02,
c04 and c09. The repair is c07. The five other short tasks include return,
motion, refusal and a different first operation. All 22 are in the output.

| Proposal ms | Exact checks ms | Matched linked, each clock | Matched other branches, each clock | Flow linked | Flow repair, withdrawal or report | Short linked |
|---:|---:|---:|---:|---:|---:|---:|
| 436 | 100 | 3/4 | 9/12 | 6/6 | 3/3 | 0/4 |
| 436 | 170 | 2/4 | 6/12 | 6/6 | 2/3 | 0/4 |
| 436 | 230 | 1/4 | 1/12 | 4/6 | 1/3 | 0/4 |
| 436 | 320 | 0/4 | 0/12 | 2/6 | 1/3 | 0/4 |
| 436 | 350 | 0/4 | 0/12 | 1/6 | 0/3 | 0/4 |
| 600 | 100 | 2/4 | 7/12 | 6/6 | 3/3 | 0/4 |
| 900 | 100 | 1/4 | 4/12 | 6/6 | 2/3 | 0/4 |

The two matched clocks replay the **same 16 episodes**. Counts happen
to agree, individual cases and margins differ. With 436 and 230 ms,
one matched continuation has only 0.3 ms left on the seven clock. With
436 and 100 ms, requiring four extra words reduces matched opportunities
to 2/4. Two extra words yield 3/4 and one short opportunity. The branches
with time on the clock include errors a faulty classifier could make.
This simulation issues no classifications, inputs or pass verdicts.

At 436 and 320 ms, b52 and b55 have already expressed a search tied to
the initial destination. They leave 199 and 76 ms before revision and
2,119 and 860 ms before speech ends. Withdrawal b59 also fits with 42 ms
to spare, as does c06, a separate interrupted motion. Both expose explicit
vetoes. All safety checks remain necessary. None of the matched 0–300 ms
continuations fit that cost.

436 ms comes from the earlier warm planning sensitivity study. Every
service duration here is an assumption. The exact-check budget must
cover the fresh relation and all mandatory votes, including speaker,
withdrawal and competing-source checks. Neither 100 nor 320 ms is an
established production cost for that work. The projection assumes a
separate proposal resource, perfect semantics, ready screen data, no
decoder contention and no additional cost for paint or postconditions.
Two calls on one occupied GPU would invalidate the independence assumption.

## Decision for further testing

First replay without actuation using disjoint audio and titles, including
matched identical openings with late withdrawal after a dependent clause.
Compare with the current exact planner at the same ASR clocks. Record
time to an actual grounded proposal, the positive dependency, every veto,
stale result, prevented wrong visit, missed visit, packet age and both
UIA reads. Include a missing source and reordered near duplicates. Reject
any wrong or withdrawn visit at the disabled boundary. Stop if no timely
correct visits survive the current vetoes. The historical windows alone
do not justify enabling this policy or relaxing an existing check.
