# Can another negative-only check prevent cross-source answers?

0.2.23 answered from the wrong document after an initial Wait.
A new evaluation will use the utterance and title from that incident,
the 54 source cases from the [prior comparison](foreground.md)
and 48 independently reserved examples. Only speech and the title
are available. The [test](external_source.py) evaluates every request
before retrieval and independently of the rest of the planner.
An admitted mismatch means this guard fails to distinguish the
source. It does not imply the complete application would answer.

Keep the current title check and add one or more vetoes. Compare
an origin constraint decided from speech alone, the reversed
title check, a constrained copy of the source phrase, the first two
together and all three. No additional actions can be authorized.
The speech-only versions may also withhold a valid request about a
named publication which happens to be open. The positive groups test
only unspecified and explicitly current sources.

Before seeing the new examples, require each candidate to stop the
incident and every mismatched source in **both** groups and retain
at least 80% of correct baseline source admissions in each group.
Require a total median incremental cost within 300 ms on warm grouped
requests in the new set. Prefer higher retention then lower latency.
These are screening criteria for further tests, not an assurance of
transfer. Reject a choice that only stops the known case. No
recognition, interface, answer selection or input is tested.

## Result on 28 December 2026

The protocol was frozen at 6f73f00 and the [held file](external_cases.py)
released at 97dd20a with SHA-256
39f937f7011de833138d14b0665889a48850cf2487c2b37f26ad7e58e85ed74f.
The [incident](other_incident.py) uses the final ASR and the document
title reconstructed from the [installed journal](../../docs/desktop-marina-holdout.md)
and the fixture's title formula. The original UIA title was not recorded
separately. The nominal byline check admitted that source again.

| Additional veto | Prior retained / 32 | Prior wrong / 18 | New retained / 21 | New wrong / 24 | Stopped incident | New warm median, ms |
|---|---:|---:|---:|---:|---|---:|
| None | 32 | 0 | 21 | 1 | No | 252 baseline |
| Speech origin | 30 | 0 | 21 | 1 | No | 220 |
| Reversed title | 2 | 0 | 2 | 0 | Yes | 248 |
| Constrained copy | 32 | 0 | 21 | 1 | No | 252 |

Both combinations had the same counts as reversed title. The original
check admitted 32 of 36 and 21 of 24 valid sources. The other new
mistake, index 31, treated a shop note as the carrier's letter. These
are source votes alone. The reversed title rejects most appropriate
documents as well. **No candidate passed.** The worker reached 7,095
MiB RSS and the Radeon compute counter reached 100%. No unexpected TCP
endpoint appeared in 687 samples. The log is in
.local/independent/origins23/external.txt with JSON under
.local/engine-lab/external-{prior-794337849,incident-794339464,new-794389314}.json.

~~~powershell
.local/py/python.exe -I -B -X utf8 bench/engine/external_source.py bench/engine/external_cases.py 39f937f7011de833138d14b0665889a48850cf2487c2b37f26ad7e58e85ed74f bench/engine/other_incident.py b99ab311c56fc9126400210c53c6ed4c18dab7a5e57066e252bcfa088a1393c7
~~~
