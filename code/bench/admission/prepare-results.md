# Measured first segment · 29 December 2026

**A concurrent shadow measurement is warranted. No dispatch.**
[Design](prepare.md) at 3ba9d3a, installed 0.2.29 service and
interpreter, E4B Vulkan. All 114 preparation windows across the
80 recorded listener clocks. Median elapsed time for the 26
matching jobs was 778.80 ms, maximum 940.26. The 82 interrupted
jobs returned a median 9.44 ms after the end of their window,
maximum 29.92. Of the 52 plans with a nonempty result, 33 passed
speaker attribution and 26 also passed withdrawal. These counts
do not establish correctness of any plan individually.

|Recognition clock|Windows|Matches|Both fresh /24|Median lead ms|Last fresh /24|Median lead ms|
|---|---:|---:|---:|---:|---:|---:|
|Whole|70|17|5|1,019|6|1,334|
|Split|44|9|3|2,139|4|1,762|

Every surviving vote matched the expected operation and first
segment. No wrong controls or measured premature votes. Only
two of the stronger hits overlapped across renditions (29 and 36).
The 150 ms reserve comes from the earlier recorded maturity check.
The split recordings exclude non-repair controls. No timing
for onset of a whole-utterance correction can be inferred.

This estimates isolated service on a replayed clock. Inert test
processes and ordinary local editing also ran on the machine,
without a competing model host. There was no decoder load, UIA,
real suffix check or input. The original course gate remains
failed. In particular a wrong decision can disappear solely
because its clock expired. Do not treat this as a validation of
safety, a production path or visible latency.

Local journal .local/prepare-1798516140818491500.jsonl, SHA-256
63e552f5fe28406b09717ce817e99407cf200d33fe813a37fdf4f4883310b202.
Console .local/independent/live32x/iprep.txt.
