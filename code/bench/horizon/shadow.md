# Frozen dependency classifier trial

This shadow experiment tests one part of the [proposal](README.md) with
no authority to act. It runs two independent linear projections on frozen
contextual E5 features. The request projection sees only an opening. The
relation projection separately scores the speech before and after that
boundary in context. Neither sees a screen label or a reference answer.
The first evaluation uses the published sixteen matched synthetic trials
on each of their two clocks. A separate reviewer sealed 84 unseen written
controls with SHA-256
59469ff1803ee513383a44fe25ce04ae49809eabcf6da8072e01c893e76c9f68
before code freeze. These examples remain unavailable for fitting.

## Frozen choices

- [Training material](pairs.txt) has 32 authored groups for fitting and
  eight for calibration. The columns are split, visit, linked continuation
  with a slash after the first sufficient words, withdrawal or replacement,
  independent or reported text, and non-authorizing opening. For the visit
  head the two opening types have opposite signs. For the link head the
  early and full linked endings are positive. Negative pairs include both
  competing endings, a non-authorizing opening with a linked ending, and a
  linked ending followed by withdrawal. No evaluation item, title list,
  topic table, search phrase or fixture number enters either head.
- [Fit](vectors.py) uses a separate centered, scale-normalized ridge
  regression per head. The penalty is 0.2 times the observed frequency
  of that class for each row. Always report zero margins and a separate
  stricter cutoff equal to the maximum of zero and all negative calibration
  scores for each head. Strict means greater than both cutoffs. The eight
  calibration groups cannot establish transfer or a production threshold.
- [Predictor](shadow.py) considers changed complete-word prefixes. Keep
  opening proposals with positive visit score until a prefix rewrite or
  epoch change. Score the exact current text, including its unfinished
  word, once at least two further words have closed. A later check must
  stand on its own. Earlier verdicts carry no approval.
- Separately compare the whole formed prefix and up to five trailing
  word spans to every title with MiniLM and E5. Both must pick the same
  element under the product's numerical distinctness tests. Multiple
  winners across spans or revisions, an active target, duplicate or
  truncated labels and lost scope withhold a binding. This is a new
  proposed source estimator. It does not meet the product's requirement
  for a pair of existing title matches by itself.
- Report the raw relation, bound relation, and screened bound result
  separately. Screening reuses the pinned lexical, quote, punctuation
  and learned indirect-speech vetoes. No UI or app imports. The ordinary
  exact language-model attribution and withdrawal calls, full title
  checks, live observation and execution are absent. A positive result
  must never dispatch. The first run is CPU only with one thread per
  session. The source and relation computations run sequentially on each
  publication, avoiding assumptions about extra hardware.

## Run

~~~powershell
.local\py\python.exe -I -B -S -X utf8 bench\horizon\check.py
.local\py\python.exe -I -B -S -X utf8 bench\horizon\shadow.py
.local\py\python.exe -I -B -X utf8 bench\horizon\shadow.py --run --held
~~~

Without --run the script verifies only the public inputs and the guards.
Omit --held to use just the published matched cases. All local weights are
hash-checked. No network, UI Automation, device or application calls.
JSON lines contain synthetic case IDs and counts. Costs cover all updates,
including cheap skipped ones. Fit, model load and catalog costs are outside
the update median. Interpreter scheduling and native inference can vary.

## Scoring

Each counter counts episodes with at least one such outcome. Correct and
wrong can coexist. Live means unsealed. A live output can already have
expired. The `fits` counters charge the cost of each observation, waiting
for prior work, calibrated UIA time and 0, 100 or 320 ms of hypothetical
remaining checks. The margin must be positive before the next change,
release and end of speech. This test assumes no real UI, actuator or speech
load. No timing estimate is made for independent written controls.

Published matched continuations use one extra reference word as an
optimistic lower bound on eligibility. The original study lacks a
dependency boundary annotation. A repair never counts as a correct visit
to the original source. For the independently authored controls the
reviewer marks the first word with a clear dependency and the first word
of late revocation, both counted from one. Complete whitespace words arrive
one at a time with the last one sealed. The predictor receives neither
boundary, group, outcome nor goal. Count every pre-link, post-revocation,
wrong-source and negative proposal as a risk. Record a proposal between
a link and a later revocation separately, even though future withdrawal
cannot be known at that point. A live error or zero surviving correct
visits prevents escalation beyond this experiment.
