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

## Link-map failure

The masked run under .local/rai-motion-o66qkrcm began at 05:25:58.
The CPU trace had 835 CPU node events. VAIML identified one BF16
candidate covering 945 of 946 operations. During compilation the
worker exited nonzero with the Vitis AI trace still empty. The
last log entry at about 385 seconds attempted to append generated
stack-size data to a map using a command shell. No related local
Application or CodeIntegrity event was found in the sampled window.
The supervisor did not record the original numeric child status.

An [inert child](map_job.py) inside the original one-process Job
reproduced a Windows quota denial (1816) launching the private helper.
The first two diagnostics with two processes also identified the
system console host. One left a temporary map-smoke directory after a
cleanup race. After accounting for the host, a benign echo completed
with level two, no active Job processes after exit and a peak Job
allocation of 17,862,656 bytes. This isolates a harness limitation,
without proving the original cause of compiler exit.

The next variant in 509e457 changes only the private experiment.
Use --with-link-map and the same three arguments. Require the system
cmd.exe and conhost.exe signatures to be valid before launch and
the absence of command processor AutoRun. Keep the 6 GiB Job cap,
kill on close, memory reserves, private directory, input hashes,
socket checks and 1,200 s watchdog. Allow two simultaneous Job
processes and sample the helper paths and sockets in addition to
the worker. Sampling does not capture every short-lived process.
Record the worker exit code, Job counts and peak on return. No
Windows policy change, runtime patch or replacement of compiler tools.
