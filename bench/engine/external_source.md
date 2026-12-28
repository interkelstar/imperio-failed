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
