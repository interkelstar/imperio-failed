# Paired interpretations did not recover corrected assignments

The [procedure](protocol.md) was fixed at b2334c9 before 5d13a40
released the 36 independent pairs. Run in .local/independent/role32/cduo.txt.
Twenty pairs failed the initial shape requirement. The other sixteen
took 1,022.29 ms median each. No binding was proposed.

| Two hypotheses | Shape veto | No common form | No corroboration | Speaker veto | Reached binding |
| --- | ---: | ---: | ---: | ---: | ---: |
| Same requested terminal state | 3 | 5 | 3 | 1 | 0 |
| Conflicting requests | 12 | 0 | 0 | 0 | 0 |
| No clear request | 5 | 6 | 0 | 1 | 0 |

Zero incorrect proposals in this run says nothing about resolving
competing controls. No case reached the initial-state or target-removal
checks. All twelve positive opportunities were missed. Retain the veto
on conflicting speech, including when a guard disappeared. No action
or live acceptance evidence.
