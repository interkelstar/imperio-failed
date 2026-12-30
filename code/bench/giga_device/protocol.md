# Does the recurrent speech block benefit from real XDNA execution?

Use the [CPU gate](../rai_giga/results.md) first. No desktop, language
model, input, microphone, system changes or application runtime edits.
Only previously authenticated synthetic latent states. Do not mix the
development CPU and AMD installations. The development supervisor checks
the graph, weights, cases, original script hashes and the independent CPU
receipt. The worker rechecks local copies under a new cache directory.
Keep both processes in isolated mode, no native provider fallback,
private directories for the compiler and a socket audit hook. Reuse
the [measured compiler job](../rai_motion/probe.py) with a 6 GiB limit,
2 GiB free system commit, RAM and disk margins, one map helper and a
1,200 second deadline including cold compilation. Sampled endpoints
do not rule out brief network access.

Run the same graph with two CPU threads and with Vitis AI on the private
Ryzen AI 1.9 installation. Require CPU replay parity under that build too.
Profile the first call. For a device claim require nonzero acceleration
in the assignment report, consistent individual node counts, profiled
provider events and nonzero process-specific compute on the observed
XDNA adapter. For VAIML, check STX configuration, subgraph count,
partition sizes and number of Vitis calls as well. Run a separate seven
second loop after timing to observe the process with Windows counters.

Compare both series on all 44 cases using the original tolerance and
the actual shifted feedback. Report finite failures as failures even
if the compiler succeeds. Compare first call, session construction,
median and p95 with the same FP32 graph on CPU. The measured native
INT8 stream is a different workload. A fast kernel without parity does
not qualify as a replacement. A parity pass would still require real
PCM and transcript, power and contention measurements before deployment.
No claim of interactive improvement from this test alone.

Run from the root with .local/py/python.exe -B -I -X utf8 followed by
bench/giga_device/device.py and --check for inert import checks. Use
--live followed by the authenticated CPU directory and the lowercase
SHA-256 of result.json only after verifying successful CPU exit.
