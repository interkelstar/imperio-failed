# Cross-control assignment · 29 December 2026

The [frozen study](protocol.md) at 742aaa0 failed. With known
directions, scoring all assignments jointly took 29.03 ms median
and 32.90 ms p95. That speed did not yield reliable operands.
Using the installed .29 interpreter and E5 model, fitting covered
96 groups. Training feature extraction took 3.93 s. No UI, speech
or actions. The prior E4B columns below are archived, not new
measurements.

|Method|All correct /16|Valid abstentions /16|Invalid withheld /8|Wrong nonempty /24|
|---|---:|---:|---:|---:|
|Joint E5|2|13|7|2|
|Strict E5|0|16|8|0|
|E4B single order|11|5|3|5|
|E4B both orders agree|8|8|7|1|
|E4B single and joint E5 agree|1|15|7|1|
|Either E4B check plus strict E5|0|16|8|0|

After removing a requested operand, the joint model still emitted
a list on 6/39 panels, including one of six deletions from originally
solved panels. Even strict emitted a list once. Removing a distractor
gave 11/41 exact and two wrong joint outputs. Strict retained only
1/41 and emitted no wrong lists. The head learned neither reliable
coverage nor reliable refusal. Do not connect it to execution.
No opening of a new holdout.

Local receipt .local/conjunction-1798515961685178200.json, SHA-256
023309d49fd007e2c5c928c3b191f2b93aa1b631932fb71c062d3670f5f203d5.
Exit 2 denotes the failed screen.
