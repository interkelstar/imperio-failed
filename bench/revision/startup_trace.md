# Cold startup and first public prefill

The [Estuary trial](../estuary_holdout/results.md) observed an automatic
CPU selection on 0.2.24. It did not capture the failed Vulkan process
or the point of fallback. The [trace](startup_trace.py) is a separate
diagnostic for that gap. No user interaction or acceptance score.

Run one command at a time from the repository root in PowerShell.
Use the installed interpreter for the installed modules. Use the
development interpreter for the source checkout. `check` tests imports,
the in-process instrumentation and one memory and network sample.
It does not load models, take the input mutex or start a child.

~~~powershell
$python = "$env:LOCALAPPDATA/Programs/Imperio/.local/py/python.exe"
& $python -I -B -X utf8 bench/revision/startup_trace.py check
& $python -I -B -X utf8 bench/revision/startup_trace.py both 2
& .local/py/python.exe -I -B -X utf8 bench/revision/startup_trace.py direct 1
& .local/py/python.exe -I -B -X utf8 bench/revision/startup_trace.py resident 1
~~~

The count applies per route. `both 2` starts four fresh interpreters in
Direct, Resident, Resident, Direct order. System file caches may persist.
Each live attempt acquires the product mutex and refuses competing hosts
or servers. Attempts stop on a missing ready state or an incomplete audit.
A successful CPU fallback is a ready state. Each attempt prints the name
of a new ignored journal in `.local/startup-trace-*.jsonl`.

* Direct recreates the model construction and cleanup order of
  [Direct](../acceptance/controller.py). Load the speech worker, start
  the automatic engine, construct both encoders and prime the engine.
* Resident calls the unmodified model owner's `request(True)`. Its cold
  path overlaps language initialization and static prefill with the two
  encoders and speech initialization. Neither route starts the desktop
  shell, synthesizer, microphone, input listeners or an observation.
* Both use the product's launch arguments and child lifetime jobs. The
  hooks record intervals, backend, errors by type and initial public
  slot numbers. No prompt, response, process environment, exception text,
  address or credentials enter the journal. Source hashes identify the
  loaded owner, engine, prompt, speech and encoder modules.

## Reading the journal

Times are milliseconds from the start of instrumentation after imports.
For each `launch`, inspect `health`, `template` and the matching
`launch_end`. A polling failure can precede a successful launch. Only
after a successful launch do `prime` and `prime_end` show which slots
were in flight or completed. A launch on CPU after Vulkan is a fallback.

At `reap`, a non-null `before` is the eight-digit Windows exit status
already observed before cleanup. If it is null, a later nonzero `after`
can be an ordinary shutdown. Do not equate that with a crash. Check
`closed` for all child exits, zero unexpected endpoint observations and
no sampling error. The socket sample covers the host and registered
workers roughly every 120 ms plus query time. Short connections may
escape sampling.

Memory units are MiB. `available` is available physical memory and
`headroom` is system commit limit minus committed pages at that instant.
`limit` may change during an attempt. Sampled `rss`, `peak_rss` and
`private` are per-process working set, peak working set and private
bytes. These numbers can include shared mappings or omit GPU allocations.
Use repeated measurements and exit evidence to evaluate resource pressure.
One low point cannot establish an allocation failure.
