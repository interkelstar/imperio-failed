# Variable input on XDNA · 29 December 2026

## First attempt

The original 300 s [probe](protocol.md) ended at 04:57:53.
The unmasked private trial .local/rai-motion-g50uq_p3 timed out in
compilation. The worker wrote weight data and reported 901 of 902
operations as possible accelerator work. Only CPU inference was
observed (791 CPU node events). No verified device assignment or
timed Vitis AI execution. Retain the failed trial. The longer
watchdog introduced in 4dbb48c is explicit for subsequent masked
and extended trials. Job, dependency, telemetry and policy checks
still apply. No changes to the system EP or drivers.

## CPU masking gate

The [conversion](mask.md) frozen at 8e8bed6 passed in
.local/rai-mask-1igh3drv, result.json SHA-256
4f8dff903f5003d1d5b89eead433a23aa0c410009ba2d367a3abc75e8a38d6aa.
Console .local/independent/cpu33/mask.txt. The fixed graph at length
32 takes a floating point mask in all 22 layers. Compared with the
original varying-length CPU FP32 graph, there were zero changed
argmax decisions over all three heads for 32 length controls and
73 disclosed synthetic recognition prefixes. The latter covered
984 tokens and 569 word starts. The largest absolute logit
differences were 0.00002671 and 0.00001908 respectively. Replacing
all padded IDs instead of using the padding symbol also passed.
The unmasked negative control reached a difference of 13.52.

This establishes that the CPU comparison is meaningful. It says
nothing about actual placement, performance or safety. Use
`--masked rai-mask-1igh3drv 5fdfe64773d76ce8b09cb7fae1bc6fb5d095c9bb24a94002808acaf22592357a 13bd73d37eec177c1d9278c8372040e3353407ec4177fc8af04c4595621c69f8`
on the private SDK interpreter only, with the 1,200 second limit.
