# Follow-up after a cold compile timeout

On 29 December 2026 the [original run](protocol.md) at 18d59f8
timed out at 300 seconds. The private CPU session loaded in 467.53 ms
and produced 791 profiled CPU node events in 47.86 ms. AMD's
preliminary-vaiml-pass-summary.txt reported 901/902 operators
supported and one candidate subgraph at 7.188 GOPs. The backend
was still generating weights in the final second (wts32.bin was
82,083,840 bytes). This is progress in compilation. **No measured
NPU execution** in .local/rai-motion-g50uq_p3. The shell's last
Get-Date returned success after Python had failed.

Use the same job, limits, on-disk development dependencies, private
cache, provider and driver for further runs. The follow-up allows
up to 1,200 seconds for the cold compiler, with the original 300 s
unchanged for --live. Use --extended for the identical fixed graph
or --masked DIRECTORY ONNX_SHA256 NPZ_SHA256 for the distinct,
masked input experiment. Do not mix workers or reuse the partial
cache. Keep a failure with its own diagnostic path.

For the masked graph, first run the CPU check in mask.py. Require
the two digests it supplies. Stage only that graph and the numerical
cases next to a fresh copy of the exact original checked weights.
Exclude all right padding positions from p comparisons. Inspect a
and t on every row. The original 24 pairs on the all-valid row still
run, followed by alternating CPU and Vitis AI order for the variable
lengths. Report separate timing and argmax comparisons on all data
and just the synthetic recognizer inputs against unpadded FP32.
cases.json is a local numeric log. Even if every digest, execution
profile and winner agrees, this would not demonstrate safe dispatch
or support for arbitrary lengths.
