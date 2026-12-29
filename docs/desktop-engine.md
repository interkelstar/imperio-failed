# Desktop inference on the HP laptop

The installed engine is the [signed b13219 runtime](#signed-b13219-runtime-in-0225)
with the local Gemma 4 E4B QAT Q4_0 weights. The MSI itself is unsigned.
[engine.json](../packaging/engine.json) pins the files. See
[desk_engine.py](../src/desk_engine.py) for current context allocation
and [wake behavior](../bench/demand_prime/wake-pcm.md) for what
changes when speech arrives during standby. Historical sections below
include earlier attempts with separate libraries.

## Installed 0.2.33 · launch and shutdown

After removal and clean installation the Start and EXE checks in
.local/independent/clean36 reached ready in 23.06 and 18.48 seconds.
Idle CPU 0.129% and 0.138%. Peak summed working sets 8,102 and 8,126 MiB,
last readings 7,727 MiB on both. 150 and 130 observations with only
loopback endpoints sampled. Four children retired each time. The
[encoder check](../bench/revision/mapping.md) returned the same digest
511fd3e79a104276baf5000ab70dadc165eb1eeb8244f2d56a320871f4c5e5e0,
with 427.71 MiB private after loading. The [offline diagnostic](../bench/offline/headless.md)
again failed the semantic check. Its minimum system commit headroom
of 592 MiB is a risk for heavier background use.

In .local/independent/smoke36 Start reached ready after 23.52 s and
the ordinary installed EXE after 18.02 s. Idle CPU 0.060% and 0.172%
of total machine capacity. Peak summed working sets 8,080 and 8,116
MiB. Last readings 7,719 and 7,721 MiB. Short idle samples, 152 and
128, only loopback endpoints. Both checked settings and process
reuse. All four children gone after each exit. No audio or activation.
In .local/independent/installed36 the [interrupted initialization](../bench/revision/shutdown.py)
finished 951 ms after quit, with one speech launch and no later
notifications. No surviving child. 136 samples, zero external
observations. Local record shutdown-1798534480494701800.jsonl.

## Installed 0.2.32 · startup, recovery and shutdown

After removal and clean installation the Start and EXE checks in
.local/independent/clean35 reached ready in 20.52 and 19.09 seconds.
The first idled 325 seconds, unloading the language service after
300.64 s. The second was a short restart. Idle CPU 0.104% and 0.095%,
peak summed working sets 8,125 and 8,108 MiB and last readings 1,150
and 7,719 MiB. Only loopback endpoints in 878 and 133 samples.
All four children gone after each run. See the [offline speech
diagnostic](../bench/offline/headless.md) for a separate failed test.

The [Start and EXE checks](../src/check_desktop_install.py) in
.local/independent/smoke35 reached ready in 24.75 and 18.33 s.
Short idle CPU usage 0.121% and 0.112% of the laptop. Peak summed
working sets 8,127 and 8,189 MiB. Final samples 7,720 and 7,746 MiB.
The app's own settings were accessible. No duplicate host. Only
loopback endpoints sampled in 156 and 129 observations. Four children
retired at each exit. No audio or activation.

The [paired encoder and recovery tests](../bench/revision/mapping.md)
found a 705 MiB drop in private memory of the loaded encoders.
An interrupted speech worker triggered full restart, not a shortened
wake. The independent [shutdown probe](../bench/revision/shutdown.py)
in .local/shutdown-1798532060811134300.jsonl measured 851 ms from
quit during initialization, one speech process, no late notification,
no surviving children and zero external samples out of 110.

## Installed 0.2.31 · cold launch and shutdown

The [Start and EXE checks](../src/check_desktop_install.py) in
.local/independent/smoke34 reached ready in 23.08 and 19.33 s.
Short idle CPU usage 0.129% and 0.086% of the laptop. Peak summed
working sets 8,775 and 8,782 MiB. Final samples 8,415 and 8,416 MiB.
The settings window was accessible and the launch checks confirmed
a single host. Only loopback endpoints observed across 147 and 130
samples. Each exit closed all four children. No activation or audio.

The [controlled interruption](../bench/revision/shutdown.py)
in .local/shutdown-1798528744624137100.jsonl sampled 130 states,
one speech worker, no external endpoint and no surviving child.
Exit took 1,177 ms during model initialization. No late event.
See the [smaller multilingual model comparison](../bench/engine/tiny-aya.md)
and [initial Vulkan prefill experiment](../bench/demand_prime/results.md)
for separate development results. No change to this installed build.

## Installed 0.2.30 · cold launch and shutdown

Following [clean installation](installation.md#removal-and-clean-install-on-the-same-laptop),
Start and EXE startup in .local/independent/clean33 took 23.52 s and
20.06 s. Summed working sets peaked at 8,843 and 8,789 MiB. Short idle
CPU 0.155% and 0.051%. Both sampled only local endpoints and retired
all four children. No activation or audio.

The [Start and EXE checks](../src/check_desktop_install.py) in
.local/independent/smoke33 and models33 reached ready in 27.86
and 19.14 seconds. After a second launch the host was still unique.
Short idle CPU usage normalized to the laptop was 0.128% and 0.155%.
Peak working sets summed across processes were 8,822 and 8,804 MiB,
ending at 8,421 and 8,414 MiB. Only loopback endpoints were sampled.
The settings window was accessible via UIA and all four children
closed in both runs. No physical input or microphone trial.

The longer shortcut run in .local/independent/idle33 reached ready in
19.14 seconds. Across 866 observations idle CPU was 0.091% of the laptop.
The language model unloaded at 300.69 seconds. Summed working sets
peaked at 8,787 MiB and finished at 1,850 MiB. Only local endpoints
observed and all four children closed. This measures a cold launch
followed by idle time, without an active speech session or a wake trial.

The [controlled interruption](../bench/revision/shutdown.py) in
.local/shutdown-1798522956374987400.jsonl recorded 136 samples, one
speech launch, no external endpoint and no surviving child or late
notification. Exit took 1,190 ms. Two [isolated resident starts](../bench/revision/startup_trace.py)
in .local/startup-trace-1798522977794419400.jsonl and
.local/startup-trace-1798522997424661700.jsonl used Vulkan, taking
17.60 and 17.61 seconds. Peak summed private memory 8,945 and 8,943 MiB.
Minimum available RAM 2,664 and 2,820 MiB. Remaining commit capacity
fell to 1,075 and 952 MiB. No sampled external endpoint or surviving
descendant. These values leave little room for concurrent workloads.

## Installed 0.2.29 · cold launch and shutdown

The new [Start and EXE checks](../src/check_desktop_install.py) in
.local/independent/launch32 reached ready in 20.31 and 19.23 seconds.
Short idle CPU usage normalized to the laptop was 0.112% and 0.103%.
Summed working sets peaked at 8,825 and 8,836 MiB, ending at 8,424
and 8,420 MiB. Only loopback endpoints were observed. On both exits
all four children closed. These short measurements exclude idle unload.

The [controlled interruption](../bench/revision/shutdown.py) that
produced a second recognizer on the prior installation now showed one.
Exit took 1,174.41 ms. Across 113 samples the probe saw no external
connection, surviving descendant, or late notification. Journal
.local/shutdown-1798515532499637500.jsonl. See the protocol below.

## Installed 0.2.28 · cold launch and shutdown

The [Start and EXE checks](../src/check_desktop_install.py) in
.local/independent/launch31 reached ready in 21.16 and 18.38 s.
Normalized CPU 0.111% in both short idle intervals. Summed resident
memory peaked at 8,818 and 8,828 MiB, ending at 8,415 and 8,416 MiB
respectively. Only loopback endpoints were sampled. Each ordinary
shutdown closed four children. No long idle unload credit here.

Four additional [inert races](../bench/revision/cold.py) failed
on the frozen source. A late speech-ready notification, two attempts
to start a replacement worker on shutdown, and a missing close when
language teardown raised an exception. All four passed with 7d546c0.
Publication and quit share a short lock. Recovery no longer starts
after a quit observed on either side of retiring the dead worker.
An unpublished child has an owner until the handoff completes.
Speech teardown runs even when closing the language worker raises.

The [real process probe](../bench/revision/shutdown.py) pauses only
the handoff of the primed language service. After the speech tier is
ready it interrupts that child, signals quit, then releases the handoff.
In .local/independent/quit31 the installed app launched a second speech
worker in this interval. Both speech processes exited. Each development
run launched exactly one. This reproduces unnecessary startup, not
an orphan process or the historical native DLL crash. No real device,
model requests from a user or UI. Child exits of 1 after deliberate
termination are expected. No outstanding descendant, late notification,
sample error or external endpoint.

| Runtime | Speech spawns | Quit to join ms | Samples | Local journal under .local |
|---|---:|---:|---:|---|
| Installed 0.2.28 | 2 | 1,241 | 127 | shutdown-1798511052479727800.jsonl |
| Source 7d546c0 | 1 | 1,145 | 125 | shutdown-1798511071836567200.jsonl |
| Source 7d546c0 | 1 | 1,141 | 86 | shutdown-1798511091220412300.jsonl |

## Address and purpose · 29 December 2026

The [paired Vulkan trial](../bench/bearing/results.md) of QVikhr 3 4B
and E4B used the signed worker on new Russian requests. Neither passed.
QVikhr chose no correct destinations. A four-card control indicated
that a required digit in the first position of the reply can suppress
a correct response. E4B got 21/24 addresses but only 5/24 stable
results with the right purpose after reordering and removal.
Both median times exceeded one second on this two-call workload.

## Installed 0.2.27 · 29 December 2026

The [Start and EXE checks](../src/check_desktop_install.py) in
.local/independent/smoke30 observed readiness in 25.30 and 21.45 s.
During 15 s idle, normalized CPU use was 0.144% and 0.156%.
Peak summed resident memory including shared pages was 8,803
and 8,786 MiB, ending at 8,422 and 8,419 MiB respectively.
Only listening and established loopback connections were reported.
The single-instance check passed and each exit closed four children.
These are short observations before the idle unloading deadline.

The installed helper in .local/independent/models30 completed both
[startup traces](../bench/revision/startup_trace.py) with Vulkan.
Direct 27.81 s, resident 18.96 s. For the latter, peak summed private
memory was 8,945 MiB, minimum available RAM 3,417 MiB and minimum
remaining system commit 541 MiB. All descendants retired and no
external connection was sampled. The separate [signed
worker](../bench/engine/signed_worker.py) sampled 100% Compute 0,
6,597 MiB maximum RSS and zero unexpected connections over 169 samples.
There were no differences on its fixed checks. Forcing a failed
prime in host30 produced a CPU answer and both children exited.

The [speech comparison](../bench/engine/memory_giga_current.md)
on the installed 0.2.27 inventory matched the stock reference for
3,526 packets, forward and reverse, including final and second
readings. Private peak 1,263 MiB, job peak 1,264 MiB, ready at
11,355 ms. Median feed 0.532 ms, maximum 171.9 ms, median final
144.36 ms. Local evidence .local/giga-load-k7zgv5ym/current.json,
SHA-256 eea7aba32adc8ee7b11fb3f83a4f6a57354e86e04ac3a9ae8b57b3febb0a4335.
The first [parallel load comparison](../bench/revision/cold_overlap.py)
in view31c stopped before launch with 8,660 MiB commit headroom
against its 8,704 MiB starting guard.

### Overlapping the first decoder load

The later [four-start experiment](../bench/revision/cold_overlap.py)
in .local/independent/live31b used the same development stack with
fresh interpreters, no audio and no gesture. The usual cold start
begins the language process, loads E5 and MiniLM and then starts the
decoder. The comparison starts both processes while the same owner
loads the encoders. It still withholds speech readiness until both
the encoders and speech worker are healthy.

| Order | Decoder s | Last prime s | Ready s | Peak private MiB | Minimum commit headroom MiB |
|---|---:|---:|---:|---:|---:|
| Current | 15.97 | 14.41 | 15.98 | 8,950 | 386 |
| Parallel | 10.36 | 13.91 | 13.91 | 8,912 | 1,081 |
| Parallel | 10.35 | 13.51 | 13.54 | 8,907 | 490 |
| Current | 14.09 | 13.21 | 14.09 | 8,933 | 412 |

Both parallel starts finished sooner. Four starts cannot determine
the variance with other software active, or predict launch after a
Windows reboot. No image, engine setting or device changed. All used
Vulkan, with no external connections sampled or remaining descendants.
System commit was tight in both arms. These are service times, separate
from Start shortcut and UI readiness.

Source at 497eb75 uses the parallel load. [Failure and race
controls](../bench/revision/cold.py) include a failure in the encoder
after both child launches and a delayed encoder. The actual source
in live31d reached readiness in 13.72 and 14.22 seconds on Vulkan,
with 8,933 and 8,916 MiB peak summed private memory and minimum
remaining commit 1,217 and 1,045 MiB. No external connection sampled
or descendant left. Logs .local/startup-trace-1798508631477853700.jsonl
and startup-trace-1798508646983769800.jsonl.

The **installed 0.2.27** uses the earlier loading order. After the
clean install live31a observed readiness via Start in 25.47 s, 0.06%
normalized idle CPU over 15 s, peak summed RSS 8,825 MiB and final
8,418 MiB. In clean30 another shortcut launch took 22.48 s. During
325 s idle CPU was 0.089%, the large model unloaded after 300.72 s
and summed RSS fell from a peak of 8,801 MiB to 1,841 MiB. Only
loopback listener and connected states were observed. Both exits
retired four children.

## Transport study stopped before its first measurement

The first [worker instrumentation](../bench/engine/transport.py)
launch at 01:26:43 stopped after 4,191 ms. The guard observed
remaining system commit dropping from 8,762 MiB to 2,023 MiB,
below its 2,048 MiB limit. Available physical memory was 4,951 MiB.
Worker private memory reached 6,597 MiB. The guard stopped the child
before an active prompt after 46 health requests. The parent
reported backend startup failure. This was an intentional stop by
the measurement tool. It does not measure transport cost. See
.local/engine-lab/transport-4xu_io77/result.json. Only repeat
with enough initial memory for the full 7,808 MiB job and margin.
Do not lower the guard or change Windows configuration.

## Installed 0.2.26 · 29 December 2026

The [source and installation](installation.md#installed-upgrade-to-0226)
match 7f56790. Direct EXE and Start launches in smoke29 showed
readiness in 26.16 s and 21.47 s. Each had one application after
the second activation and no descendants after exit. During 15 s
of idle observation normalized CPU use was 0.128% and 0.111%.
Peak summed resident sets including shared pages were 8,779 and
8,775 MiB respectively. These counters are distinct from private
bytes and total system commit.

Cold traces from the private installed interpreter used Vulkan.
The [observer](../bench/revision/startup_trace.py) measured serial
readiness in 25.57 s and ordinary concurrent readiness in 19.83 s.
The simultaneous sampled private peaks were 8,527 and 8,943 MiB.
Minimum available physical memory was 3,348 and 2,830 MiB. Minimum
remaining system commit was **278 and 618 MiB** respectively.
Memory pressure is still significant on this laptop. Compared with
the prior installation the concurrent peak fell from 11,211 MiB.
This is a before/after observation with variable system load.

There were no unexpected endpoints in 194 and 141 samples. Both
sets of children closed. See .local/startup-trace-1798503312349746600.jsonl
and startup-trace-1798503340054299900.jsonl. In an independent worker
check, the signed executable selected Radeon 840M and the sampled
compute engine reached 100%. All 50 responses matched. No unexpected
endpoint in 161 samples. Worker peak sampled RSS 6,583 MiB.
See .local/engine-lab/signed-808787836.jsonl.

## Reducing startup memory · development after 0.2.25

893f02e integrates the [single reusable matrix](../bench/engine/memory_giga.md)
in the private desktop speech worker. The original Next recognizer
keeps its existing load path. A resident trial with both changes
reached Vulkan in 13.99 s. Peak simultaneous sampled private bytes
8,934 MiB, minimum available RAM 2,315 MiB and minimum system commit
headroom 737 MiB. All descendants closed. No unexpected endpoint
in 102 samples. See startup-trace-1798502261831689000.jsonl. In
the following isolated signed worker run all 50 answers matched
the reference. No unexpected endpoint in 166 samples. This is a
single startup with different concurrent system load. It cannot
guarantee sufficient memory under pressure.

On the four [short requests](../bench/revision/quiet_turn.py)
in two voices the listener in development reproduced all eight
0.2.25 decoder and published speech sequences, including the empty
result. Peak observed packet age 96.27 ms. No audio faults.
See .local/independent/newvoice29/newspeech.txt compared with
layout29/knownspeech.txt.

The [worker study](../bench/engine/memory.md) matched 50 reference
answers with the compact pool. b882929 keeps a 4,096-token window
per slot, reserves two full windows and uses 6,144 for 13 shared
checks. The authenticated worker tokenizes only the fixed public
prefixes when starting up. Dynamic growth still charges a token per
byte plus generation and margin, keeping high-water marks after
cancellation. Overflow sends the entire request to scratch. Microbatch
limit 128. No precision change. 99bd062 initializes NumPy with one
OpenBLAS thread in the desktop host and private desktop ASR process.
The host restores the prior environment before starting any children.

The [boundary probe](../bench/engine/memory_edge.py) on the real
new engine was stopped by its memory guard in phase edge, minimum
remaining commit 2,040 MiB, worker peak 6,725 MiB. Its connection
reset and a momentary remaining process were observed. The next
launch was refused, then the process exited with no intervention.
See .local/engine-lab/memory-edge-cvg8oa_q. Simultaneous near-limit
reuse has not been demonstrated. The first startup trace also failed
because the observer did not recognize /tokenize. ee61264 added that
event without saving payloads.

On the next resident launch readiness took 15.82 s on Vulkan. Summed
peak private bytes were 9,954 MiB compared to 11,211 on the earlier
installed trace. Starting headroom was 8,964 MiB. Minimum available RAM
2,031 MiB and minimum remaining commit **190 MiB** as Windows expanded
the commit limit from 35,130 to 37,270 MiB. Both children closed,
114 samples with no unexpected endpoint. See the local trace ending
in 1798501460734447400. Lower application memory does not guarantee
system margin under variable load. No Windows settings changed.

## Installed 0.2.25 · 29 December 2026

The corrected [per-user installation](installation.md) reached
Vulkan on both cold paths in [startup_trace](../bench/revision/startup_trace.py).
The serial path took 24.91 s with 2,124 MiB minimum available RAM
and 674 MiB minimum system commit headroom. The regular concurrent
resident path took 18.80 s with 2,035 and 355 MiB respectively.
The commit limit increased automatically from 35,130 to 37,214
and 37,203 MiB respectively. No memory setting was changed. No
observed unexpected endpoint or leftover worker. See the traces
in .local named startup-trace-1798499350991331700.jsonl and
startup-trace-1798499378074019800.jsonl.

The [signed-worker check](../bench/engine/signed_worker.py) in the
installed interpreter reported the Radeon 840M and a compute engine
peak of 100 percent for this child. Same 50 inputs and replies as
the control in the developer lab. No sampled unexpected TCP in 158
polls. Peak resident set 7,178 MiB and CPU time 7.91 s. In this
separate run without ASR, load took 4.51 s and priming 5.31 s.
Local journal .local/engine-lab/signed-804824359.jsonl.

The ordinary EXE and Start launches took 27.64 and 21.86 s to
UI readiness. During 15 s idle, total machine CPU fractions were
0.127 and 0.110 percent. Summed working sets peaked at 10,117 and
10,020 MiB, which can include shared pages. Both launches showed
only loopback states, one host after the second invocation, four
children closed and no surviving descendants. Short runs in
.local/independent/boot28 do not test standby unloading or speech.

## Ryzen AI 1.9 E4B on this device

The [isolated AMD experiment](../bench/rai_e4b/README.md) measured
1,152 RyzenAILight and 273 CPU events in the decoder and 99 CPU
embedding events for a text request. With one generator per prompt
the 20 ordered plans scored 17 exact, including 4/5 sequences. One
dictation was interpreted as a window operation. There was no actuator.
Median first token 1,592 ms, completion 1,815 ms. The earlier primed
and grammar-constrained Radeon path scored 18/20 at 297 and 472 ms
respectively. This compares two stacks with different prefix handling
and quantization. It cannot isolate hardware effects.

The separate generator reuse experiment exited with 0xC0000005
between the first and second answers. The faulting instruction is
unknown. This SDK and its graphs remain outside the desktop package.
No inference on the user's voice, images or data was performed.

## Signed b13219 runtime in 0.2.25

f5a02c4 replaces the packaged server and separate libraries with a
[single signed foreground application](../bench/engine/signed.md).
The MSI remains locally built and unsigned. Verify the archive and
executable as in [Prepare-Signed.ps1](../bench/engine/Prepare-Signed.ps1)
and stage the original model shards and Apache notice. Only the files
in [engine.json](../packaging/engine.json) enter the new installation.
Keep the previous development binaries for the earlier experiments.

The [development replay](../bench/engine/signed_worker.py) verified
public health checks, private authentication, local inference with
the four original weights, all 15 context capacities and restoration.
Both the initial compatibility trial and the integration run gave
the same 50 request and answer digests as the original Vulkan study.
The GPU computation counter for each worker reached 100 percent.
This proves activity, not full graph placement. No unexpected TCP
endpoint in 209 and 172 samples. Peak RSS 7,310 MiB. Load plus first
prime took 14.66 + 9.04 and 12.43 + 7.20 seconds respectively.
Local journals `.local/engine-lab/signed-802541635.jsonl` and
`signed-802804982.jsonl`.

Two [cold start traces](../bench/revision/startup_trace.py) with
all models loaded reached Vulkan readiness in 23.28 s (sequential
adapter) and 15.52 s (concurrent Resident). No unexpected endpoint,
no surviving descendant. Minimum free RAM 2,050 and 1,840 MiB.
Remaining system commit briefly fell to 357 and 258 MiB respectively.
Windows increased its commit limit during both launches. No manual
adjustment. Treat memory pressure as a live risk. See
`.local/startup-trace-1798497420605203100.jsonl` and
`startup-trace-1798497445744303200.jsonl`. A separate fault
injection killed only the test's own Vulkan worker during prefill.
The CPU replacement was ready in 13.28 s, answered page, then
restored and exited by 17.78 s. The expected answer was edge.
Recovery still does not establish semantic success.

## Installed 0.2.24 device selection

Estuary recorded CPU. Windows Code Integrity reported both 3033
and [3077](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/event-id-explanations)
on the installed server loading the unsigned ggml-vulkan.dll. The
3077 events include 23:02:02, 23:02:04, 23:08:10 and 23:08:11 local,
matching both real Host launches. No Windows settings or signing
policy were changed. Do not copy a development installation over a
refused component. Require a supported distribution and test its
actual installed path.

The [startup monitor](../bench/revision/startup_trace.py) reproduced
the failure at 23:21:29. The child exited 1 after about 406 ms,
before HTTP readiness. There were 7,164 MiB of remaining system commit
at exit. CPU readiness at 23.66 seconds. No unexpected endpoint in
183 samples. The supervisor initially counted its own console as an
orphan even after all three process handles had exited. Preserve the
failed run in `.local/startup-trace-1798496475191843500.jsonl`.
1e2cd2c separates that console from the tested helpers. In four
offline device-list probes, changing the working directory did not
change the result. The installed binary reported no devices twice.
The development tree reported Radeon twice. All 23 corresponding
runtime files matched by SHA-256. Neither a DLL inventory nor a
development launch establishes installed placement.

## CPU reuse

At 36a59d6 the [CPU replay](../bench/engine/processor_pool.py)
performed two action and two read chains in order, first with two
contexts, then a 20,480-token shared pool. The initial CPU prefill
covered only the planner. First action 7,382 vs 7,065 ms and first
read 10,217 vs 10,093 ms. Second action 6,788 vs 3,051 ms and second
read 8,385 vs 2,983 ms. These exclude resets, which took 247–286
vs 400–822 ms. All 25 prompts and replies matched the previous
Vulkan control on both CPU layouts. Private worker memory after
the last chain was 2,820 vs 3,783 MiB. The small ordered comparison
cannot establish causal or end-to-end latency. Local record
`.local/engine-lab/processor-802132191.jsonl`.

daba97e uses shared policy contexts on CPU. Defer the other public
prefixes only for a fresh process. Even a cancelled first attempt at
dynamic use permanently disqualifies that worker from this exception.
An explicit compact engine still has two contexts. Never replay a
dynamic request on device failure.

## Concurrent requests through the pinned service

The [burst test](../bench/engine/dispatch_batch.py) runs 18 synthetic
text revisions with explicit planning, speaker and withdrawal slots.
The first two smoke runs stopped on unassigned intermediate frames.
After c8c8cad all three smoke cases had matching signatures. Require
the explicit physical slot on the terminal receipt and accept −1 only
on partials. The full run exited 2 with **one changed veto**.

| Median ms | First tool | Tool and both votes | All terminal replies |
|---|---:|---:|---:|
| Serial | 227 | 777 | 777 |
| Two votes together after the plan | 199 | 655 | 655 |
| Plan and votes together | 411 | 411 | 626 |

The original speaker check returned A on revision 16, an incomplete
utterance. Two concurrent votes gave B and all three together gave A.
All 18 plans and withdrawal votes agreed. These comparisons used the
same request bodies, including bias, with rotated order. They do not
isolate rounding from cache effects. Do not substitute concurrent
votes on the strength of the speed difference. The first public
prefill after displacement took 5,597 and 5,368 ms serial versus
4,581 and 4,833 ms in groups of four. Restoring three slots took
244 ms serial and 161 ms parallel on alternating examples. No
observed nonlocal TCP in 492 samples. Peak worker RSS 7,205 MiB.
See `.local/engine-lab/dispatch-801700179.jsonl`. No observation,
audio, authority or movement in these figures.

## Keeping the common checks hot in a fixed-size pool

The [development study](../bench/engine/slot_pool.py) at 953c017
alternates five contexts, fifteen, fifteen, five. All use E4B and
the same 20,480-token Vulkan cache. Batches of eight synthetic text
chains contain four sets of action checks and four sets of reading
checks. They exercise real planner prompts and selected policy calls
even where the full application might take a different path. No
desktop, PCM or observation of a visible effect. The journal
`.local/engine-lab/pool-799523885.jsonl` contains 200 calls across
the four passes. All 100 experimental request and answer digests match
the equivalent controls after mapping back to logical slot IDs.

| Median ms | Active checks | Restore | Whole cycle |
|---|---:|---:|---:|
| Reading, 5 | 3784 | 501 | 4313 |
| Reading, 15 | 1990 | 723 | 2719 |
| Action, 5 | 2627 | 246 | 2872 |
| Action, 15 | 1789 | 469 | 2279 |

Worker load took 3.98–4.17 s. Initial public prefill cost 5.49–5.55 s
instead of 1.91–2.24 s. Peak worker RSS rose from 7,094 to 7,206 MiB.
All four runs observed Radeon compute activity, with no unexpected
TCP in 716 samples. This sampling does not exclude short connections.

8006669 keeps two full 4,096-token reservations for the plan and the
scratch context, with 12,288 tokens shared by policy contexts. The
worker enforces 4,096 per slot. The client conservatively charges the
UTF-8 length, output allowance and template overhead, keeping only
numeric high-water marks until erasure. Over-budget requests go to
scratch intact. The ten additional slots are internal. No new caller
can provide their IDs. An interrupted suffix is dirty before sending
the first byte. Reset restores all touched slots and a failed reset
closes the worker. CPU fallback keeps the two original contexts.

The runtime replay matched 50 reference calls and answers, including
the physical routes in the experimental arm. All resets completed,
including on previously dirty slots. Cold load and prefill measured
4.42 and 6.41 s, peak worker RSS 7,200 MiB, 167 TCP samples without
an unexpected endpoint. See `.local/engine-lab/pool-800043690.jsonl`.
The original baseline journal is local and hash-pinned.

~~~powershell
.local/py/python.exe -I -B -X utf8 bench/engine/slot_pool.py mirror
.local/py/python.exe -I -B -X utf8 bench/engine/slot_pool.py runtime --baseline .local/engine-lab/pool-799523885.jsonl
~~~

## Admission after cancellation and first-load recovery

The model owner used to enqueue a context reset without revoking
readiness. A rapid replacement could acquire the inference lock before
the reset began. No cross-request text disclosure was demonstrated.
In b15a452 the owner counts outstanding retirements independently
of load readiness. Capture and recognition still start immediately.
New requests check both signals and cancellation while taking the
model reference under the owner lock. A failed reset closes the
worker. The [concurrency checks](../bench/revision/cold.py) cover two
outstanding resets interleaved with a load, a cancelled waiter, a
failed reset and a cancelled request with both signals ready.

In a542c29, automatic device choice can also retry on CPU after
the Vulkan child exits during the first static public prefill.
Close the old process and job, renew credentials, authenticate
the replacement, then initialize the two CPU contexts. A receiver
waiting for inference must resolve its slot against the new layout.
No retry for explicit device choice, cancellation, HTTP rejection,
reset after use or dynamic user requests. The [inert process tests](../bench/revision/prime_failure.py)
cover these distinctions. [warm_recovery.py](../bench/revision/warm_recovery.py)
targets only its own verified Vulkan child while priming slot 3.

The first real process fault injection failed on a542c29.
The socket reset returned WinError 10054 while the process handle
still reported a live worker. In 0f18be3 only the eligible initial
disconnect allows a bounded wait for that process to exit, up to two
seconds. Escalating a live connection error into a restart by killing
the helper is forbidden. Two repeats with the real GPU and CPU workers
reached CPU readiness after 11.39 and 11.58 seconds from launch. Both
processed the test question, reset and exited in 14.14 and 14.29
seconds total. The model chose a screen instead of the requested edge
in both trials. These are service recovery successes, semantic failures.

## Dedicated checks after a visit and before the first scroll

The [mirror-order comparison](../bench/revision/slot_cost.md)
at d218ba3 used the same eight public synthetic chains, four
requiring the post-visit projection and four requiring the
scroll-source check. No real visits, input or ASR. The experiment
measured the original post-visit question, not a new long-distance
estimate. Local run stored in .local/slot-cost.txt. No changes in
logical requests, replies, target identities or control flow in the
six runs. This does not establish that the outputs were correct.

| Order and contexts | Public prefill s | Eight cycles s | Reset included s | Max cycle s | Peak worker MiB |
|---|---:|---:|---:|---:|---:|
| ABD · 3 | 1.94 | 25.35 | 5.79 | 4.45 | 6,648 |
| ABD · 4 | 2.46 | 24.92 | 6.11 | 4.81 | 6,875 |
| ABD · 5 | 3.37 | 20.96 | 3.00 | 3.54 | 7,103 |
| DBA · 5 | 2.79 | 20.64 | 2.94 | 3.55 | 7,105 |
| DBA · 4 | 2.42 | 23.68 | 5.92 | 4.21 | 6,875 |
| DBA · 3 | 1.94 | 24.89 | 5.73 | 4.39 | 6,648 |

Five vs three contexts reduced the paired median visit cycle by
213 and 222 ms and the scroll-source cycle by 895 and 992 ms.
An extra 149 and 76 tokens respectively came from cache. The
visit check itself saved 352 and 326 ms, the source check saved
228 and 209 ms. After a visit the cost through the next response's
first token rose by 135 and 79 ms. After a source check it fell
by 698 and 758 ms because the shared policy instruction remained
intact. These medians include four affected chains per path or
fewer for the consecutive responses. RSS excludes CPU encoders.

Use the five volatile contexts only on Vulkan E4B. Continue to
serialize inference. The new slots take only their public prefix
families. The first request marks a slot for reset before the
transport starts. Restore public instructions even after a
cancellation and close the server on incomplete restoration.
The [inert checks](../bench/revision/check_contexts.py) include
mid-reply cancellation, shutdown on failed restoration and CPU
fallback retaining two contexts. The comparison overrides the
extra slot map for its original three-slot control.

See the [page and title measurements](desktop-ranking.md) for the
shared page context, full-transcript ranking and live timing evidence.

## Can an extra veto fit inside a live update?

The bilingual [topic veto](../bench/revision/topic_gate.py) replayed
the actual changing text of six compound requests and two controls,
then measured 24 independently provided prefix and continuation pairs.
The optimistic clock allows instant starts on an idle primed E4B with
no queue, competing speech, dispatch or validation. After the first
exact clause there were 95 live versions. Only the duration of a complete
YES before the next change or end of speech can count as timely here.

| Question | Median label | Within window / 95 | Wrong YES on controls / 38 | Reported pairs correct / 4 | Withdrawn pairs correct / 4 |
|---|---:|---:|---:|---:|---:|
| English | 179 ms | 40 | 1 | 2 | 0 |
| Russian | 215 ms | 35 | 38 | 0 | 0 |

Both identified all four direct pairs. In each language the entire
request including its final transport response returned a positive
answer in just 31 of the 95 intervals. Neither technique merits an
additional serial model call, much less reuse of a superseded decision.
These are labels, not observed UI actions. See .local/engine-lab/topic-gate.txt.

## Overlapping selection and speech · 07:38 local

The [overlap experiment](../bench/revision/overlap.py) uses one Vulkan
E4B server and two client leases, separate KV contexts and a warm catalog.
It submits the speech request and a hypothetical first SelectTab binding
on the same transcript, with no GUI. The eight synthetic cases come from
the fifth independent set. Baseline and concurrent runs alternate in
order. Only a single matching SelectTab proposal could reuse that exact
query without losing arguments, step order or source role. Only one of
eight raw proposals was eligible. No safety checks or dispatch are timed.

| Median | First proposed tool | Full plan | Selection | Both finished |
|---|---:|---:|---:|---:|
| Serial | 336 ms | 758 ms | 1,094 ms | 1,094 ms |
| Concurrent | 633 ms | 1,078 ms | 618 ms | 1,078 ms |

Both orders returned the same choices, seven correct, and identical tool
proposals. Concurrent evaluation delayed the first speech tool 297 ms.
Keep the single inference lease. Faster speculative binding offers little
benefit when the critical path is an evolving utterance. See
.local/engine-lab/overlap.txt.

## Separate semantic checks from observed labels · 06:58 local

The [context comparison](../bench/revision/slots.py) replayed eight
published synthetic utterances with the same sequence of model requests
on the local Vulkan E4B. Only one request ran at once. In two slots the
additional speech checks displace the prepared screen catalog. The third
slot holds a separate public scope instruction and these checks. Each
slot has 4,096 tokens. The second comparison moved the qualifier for a
source page after the common catalog so that prefill also applies to a
question about another tab. The second run reversed the configuration
order. Run with --prime-scope and then --prime-scope --shared-source
--reverse. See .local/engine-lab/slots.txt and slotshare.txt.

| Catalog | Slots | First token for choice | Plan through first choice | Including prep and reset | Model process peak MiB |
|---|---:|---:|---:|---:|---:|
| Original | 2 | 578.5 ms | 2,484 ms | 3,085.5 ms | 6,415 |
| Original | 3 | 289.5 ms | 1,909.5 ms | 2,748.5 ms | 6,646 |
| Common | 2 | 483.5 ms | 2,140.5 ms | 2,688.5 ms | 6,417 |
| Common | 3 | 219.5 ms | 1,572 ms | 2,212 ms | 6,646 |

These are medians, apart from peak working set. Plans, target choices and
intermediate answers matched between slot counts in each comparison.
Only six of eight first choices were correct. All three source tabs
were identified in each variant. This comparison assumed known operations
and did not verify the resulting facts. Prime cost rose from 844 to
1,933 ms in the second comparison. Application 7a97c2a uses three slots
on E4B Vulkan and two on CPU, and resets the policy slot even when no
screen labels were seen. A failed reset closes the server.

Source replay .local/dev-flow/trial-1798437496872201100.jsonl still scored
5/12 on the previous complex regression. The first visible change after
the first part on three successful actions took a median 2,233 ms,
the last after all speech 3,920 ms. None completed an early first step.
The screen showed two correct facts and no action for the reported
command. The false rejection of a real correction persisted. These
small-sample end-to-end times include the newer release verification
and are sensitive to load.

The short regression immediately afterwards scored 9/10 with four
early successes, median first effect 1,384 ms after the first part,
533 ms after all speech and final effect 1,427 ms after all speech
(.local/independent/continuous-1798437662456333400.jsonl). Peak audio
age 185 ms. The stop and reversal case made only one downward movement.
Its early action did not count towards these four successes.

## Multiple operands in one request

The [operand comparison](../bench/revision/operands.py) supplied the
intended operation types for 24 synthetic long requests including 43
named tab operands across six previously unseen sets of labels. It
compared the prior independent query per step with one list of indices
bound to the explicit ordered operations. Both used the application's
duplicate and competing-label checks. Run with --warm, then with --warm
--reverse. These are binding measurements only. The already supplied
operations do not test whether speech recognition or planning works.

| Method | Exact sequences | First target correct | Sequences with wrong nonzero choice | Time to first | Time to finish |
|---|---:|---:|---:|---:|---:|
| Independent | 10/24 | 15 | 11 | 402 ms | 812.5 ms |
| Joint | 16/24 | 18 | 5 | 587.5 ms | 595.5 ms |
| Independent reversed | 11/24 | 16 | 12 | 400.5 ms | 858.5 ms |
| Joint reversed | 17/24 | 18 | 5 | 598.5 ms | 657.5 ms |

These are medians after a separate prefill. The joint method preserved
the identity sequence under reversal for 19/24 cases. Fourteen were
correct. Three wrong nonzero selections survived reversal, all on
corrections. Sequence agreement on its own cannot justify an action.
See .local/engine-lab/operands.txt and operands-reverse.txt.

The application restricts this joint proposal to a fresh request with
multiple explicit named tab operations and only reading or scrolling
between them. An earlier committed move keeps the prior grounding path.
Proposals are tied to the exact speech and tab identities. Each action
requires the expected current selection, unchanged ordered names and
identities, unique candidate and the normal final dispatch validation.
Missing or uncertain targets stop the sequence. Potential corrections
and quoted inputs additionally require independent per-step agreement.
The benchmark does not include that extra veto or the earlier speech
checks. A page-changing action can invalidate the next proposed target.

## Application and tab scope · 06:37 local

The [speech-only study](../bench/revision/domains.py) at fe47963
compared the installed proposal template, a global variant that explicitly
distinguishes existing tabs, blank tabs, launches and window changes, and
a browser-only projection that delegates external requests to the original
model. No new spoken commands or example labels were supplied. All used
the same E4B hardware and runtime. Journal .local/engine-lab/domains.txt.

| Scope | Transfer / 12 | Additional / 18 | Ordered / 20 | Other / 15 | Declines / 25 |
|---|---:|---:|---:|---:|---:|
| Installed 0.2.4 | 6 | 11 | 18 | 11 | 13 |
| Global | 8 | 11 | 19 | 11 | 15 |
| Browser with delegation | 8 | 8 | 15 | 7 | 15 |

These are raw proposals, before any veto or evidence check. The transfer
set is the fifth blind study's published final synthetic transcripts and
is now a regression. The two identical-audio questions have different
observation goals. No speech-only model can know that one answer is absent.
The scoring also cannot predict which tab an operand will resolve to. All
three versions mishandled the reported instruction. The global variant
removed the blank-page and launch errors on the two requests for facts.
Median first operation and complete times on transfer were 267/487 ms
original, 332/663 ms global, 274/674 ms specialized. 1f7b505 uses the
global variant and separately rejects a blank page as a data source.

On the short continuous speech regression, replacing the main planner
with the global variant lost one route and two early completions
(8/10, two early, .local/independent/continuous-1798436362939513200.jsonl,
versus 9/10, four early in continuous-1798435083198830000.jsonl).
In 153f77f the original planner again handles the growing transcript.
Only a proposed blank page, launch or window activation from a browser
receives the additional projection at finalization. The operations have
to agree, except that a disputed one may be narrowed to an existing tab.
Every selection still requires a real observed candidate and revalidation.
The second projection cannot add steps.

Development replays using 153f77f scored 9/10 with two early successes
on the short set (continuous-1798436672737819700.jsonl), median 2,263 ms
to first visible effect after the first part, 1,339 ms after all speech,
and 1,593 ms after all speech to the last effect on eight successes.
The complex Chrome and Brave set yielded 5/12 on its original rules
(.local/dev-flow/trial-1798436510372424300.jsonl). The three successful
positive cases included two independently observed facts, one after a tab
change. Median first effect after the first part was 3,315 ms, none early.
On the other cross-tab question the correct page was selected but the
requested information was missing from the result. The former quotation
error no longer sent an action. Its explicit refusal did not match the
judge's frozen allowlist. It remains a failed case. A real correction
was also rejected as a quotation. These runs are regressions on known
inputs, outside the installed build.

## Scheduling on growing speech · 06:20 local

The [spatial identifier study](../bench/revision/edges.py) used the same
E4B, the same history and the same open target set in all three modes.
The first-token alternatives change English internal tool descriptions
only. In the first column the observer compares the complete simulated tab
identity trace. The remaining columns are raw speech proposals.

| Identifiers | Navigation / 24 | More / 18 | Ordered / 20 | New / 15 | Withhold / 25 |
|---|---:|---:|---:|---:|---:|
| OneTabRight, RightmostTab | 15 | 11 | 18 | 11 | 13 |
| RightOneTab, AbsoluteRightmostTab | 16 | 11 | 17 | 11 | 13 |
| RightNeighbor, FinalRightmostTab | 15 | 11 | 17 | 11 | 13 |

Two [live overrides](../bench/revision/profile.py) of 7b4599d used
`--first-token absolute` and `--first-token direction` with `--quiet --seed 260158`.
The source digest does not include the overrides. Both scored 9/10 with two
early successes, compared with zero early in a prior 9/10 run. Across
eight successes with visible effects, first effect after the first part
was a median 2,077 and 1,758 ms respectively, after all audio 683 and
730 ms, and last effect after all audio 1,309 and 1,227 ms. Absolute
identifiers preserved the overall text score and improved the ordered
identity comparison. Neither method solved the stop and reversal case.
Evidence in .local/independent/continuous-1798434840549580000.jsonl and
continuous-1798434931067793400.jsonl.

In the timed baseline an unchanged first operation was being inferred
for an obsolete intermediate revision for up to 313 ms of a 672 ms
interval. With one compatible, reversible witness already available,
the inference loop can now abandon this request before even its first
token and prioritize the live transcript. A witness alone never grants
permission. A conflicting change invalidates it. The pre-dispatch UIA
read still fetches a fresh cache of the whole scene. The navigation-only
projection checks password flags and identity collisions across that
cache and materializes all tabs, documents and possible scroll regions.
The full result observation is unchanged.

With these changes, absolute identifiers and `--seed 260158` at 80e99c3
the application completed 9/10 with four successful early changes.
The first visible change came a median 1,351 ms after the first part
and 524 ms after all speech. The final change was 1,316 ms after speech.
These are different clocks. Peak frame age 226 ms, producer lag 13 ms.
One unspliced utterance switched tabs 1,560 ms before speech ended.
The failed four-part request moved down once during speech. The final
plan proposed two downward moves, stop and up. The veto declined the
resumption and no second move occurred. Replaying a stopped action would
be incorrect. Evidence in continuous-1798435083198830000.jsonl and
.local/engine-lab/graph-sched.txt. These are development regressions.
As these timing changes were combined, the individual gains are unknown.

## Early tool prediction · 06:15 local

The [single-letter trial](../bench/revision/letter.py) used the full sliding
window cache, Vulkan and JSON arrays of one-token tool identifiers.
The model saw a description for each identifier. No command patterns or
fixture targets were provided. Run with `--model e2 e4 --format json --groups held ordered new negative prefixes`.
The machine was on AC. The battery reported no discharge, so that
reading cannot establish power consumption.

| Model | Held / 18 | Ordered / 20 | New / 15 | Withhold / 25 | First tool, ordered median ms | Wrong among repeated early choices |
|---|---:|---:|---:|---:|---:|---:|
| Gemma 4 E2B | 8 | 12 | 4 | 10 | 99 | 19 / 35 |
| Gemma 4 E4B | 11 | 19 | 9 | 13 | 211 | 13 / 42 |

Both received the same 63 pairs of growing text revisions. Agreement
on the first proposed operation across both revisions is a weak signal
when the tool identity is opaque. Rejected for the live pipeline. These
are raw proposals without screen binding, policy, ASR or dispatch.
The full synthetic trace is .local/engine-lab/letters.jsonl.

## Reusing speech context · 05:49 local

The [cache study](../bench/revision/cache.py) measured the installed
model on the Radeon 840M with the existing ordered tool grammar. A frozen
set of 18 successive speech revisions was followed by an intentionally
long continuation exceeding the 512-token local attention window, then
a return to two short requests. These are preparation and output costs.
The comparison does not imply recognition accuracy or observed response
time. The two repeated requests returned the same tools as earlier within
each run. The three modes agreed on all 18 short plans, including errors.

| Runtime mode | Median cached / new tokens | Median first token / first tool / plan, ms | Peak worker RSS MiB |
|---|---:|---:|---:|
| Original | 228.5 / 28 | 272 / 282 / 486 | 6,269 |
| No context checkpoints | 0 / 256 | 799 / 807 / 997.5 | 6,156 |
| Full sliding window cache | 247 / 9 | 172 / 174.5 / 364 | 6,405 |

The normal checkpoint policy lost part of the common prefix even on
growing speech. Removing checkpoints dropped reuse entirely. With
`--swa-full` the long continuation reused 251 tokens. The worker reused
242 and 250 when returning to the short requests. The two first-token
delays were 164 and 176 ms versus 320 and 307 in the original mode. Even
the faster variant took 3,908 ms for the long prefill. Never put this in
the capture callback. Synthetic log .local/engine-lab/cache-study.jsonl.

## Prefix and execution timing · 05:24 local

The [distinct prefix study](../bench/revision/distinct.py) changed only the
names of eight reversible movement tools, moving the spatial difference to
the beginning of each generated identifier. The same browser context,
history metadata, GPU, output grammar structure and speech were used.

| Mode | Additional 18 | Ordered 20 | Other 15 | Declines 25 | Median first tool by group (ms) |
|---|---:|---:|---:|---:|---|
| Current | 11 | 18 | 11 | 13 | 351, 436, 523, 529 |
| Distinct start | 13 | 17 | 10 | 13 | 337, 359, 539, 541 |

These are raw speech proposals, including cases with no dispatch permission.
The second wording lost a follow-up scroll and reversed one scroll direction.
Its advantage on the first two groups did not transfer to the second two.
Keep the original browser schema.

On five short tasks, with GigaAM and actual UI Automation running, the
[profile probe](../bench/revision/profile.py) obtained 4/5 full results with
no early successes on either backend. A stopped scroll series failed on
both. Median first visible change relative to the first spoken part was
about 2.91 seconds on Vulkan and 3.70 seconds on CPU. The system was under
variable load. The first Vulkan diagnostic mixed clock origins for the
last-voice field. Discard those offsets. Action latencies come from an
independent single-origin observer. The CPU diagnostic used a consistent
clock. The synthetic journals are .local/independent/continuous-1798431362890597900.jsonl
and continuous-1798431446065107500.jsonl respectively. Separate speech-only
prefix trials with four and six CPU threads had median first-token times
of 382 and 431 ms and full durations of 656 and 763 ms. Keep Vulkan first.

## Shorter tool names · 04:24 local

The [compact serialization trial](../bench/engine/compact.py) retained Gemma E4B
on Vulkan and the same three groups of utterances. Each action used a short
English name in a space-separated sequence. Median model time fell from 663
to 531.5 ms, though these were separate runs under different load. Median
time to first token was 415 ms. Exact matches fell to 11/20 and 7/15,
with 18/25 correct refusals. An early answer to speech containing an
embedded action could still be wrong. Keep the descriptive ordered tools.

## Larger text models · 04:09 local

The [expanded study](../bench/engine/expanded.py) used the same pinned runtime,
the original text-only English specification, one browser context, 20 previous
ordered tasks, 15 additional sequences and 25 negative utterances. Columns
count exact ordered tools and direct abstentions before downstream safeguards.
This is a stress test of a proposal generator, without speech decoding, scene
matching or execution. A broader capability test needs the installed stack.

| Model | Ordered | Additional | Abstained | Median TTFT / complete, ms | Peak RSS MiB | Free after, MiB | Load s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Gemma 4 E4B | 18/20 | 11/15 | 13/25 | 456 / 663 | 6,177 | 5,587 | 6.38 |
| [Gemma 4 12B QAT](https://huggingface.co/google/gemma-4-12B-it-qat-q4_0-gguf/tree/29d097773436b69ff9feafd636ab4cf873786537) | 17/20 | 12/15 | 11/25 | 2,025 / 2,668.5 | 9,552 | 3,244 | 13.89 |
| [Qwen3.5 9B Q4_K_M](https://huggingface.co/lmstudio-community/Qwen3.5-9B-GGUF/tree/1379f25c6b505a3fc737bd7818cb09389cf807c1) | 14/20 | 8/15 | 13/25 | 897.5 / 1,246 | 6,449 | 6,303 | 5.53 |

Both downloads matched publisher SHA-256 digests, respectively
`93567e57a8fe10b23569b9d9ec38cd005deedf71e29477c421a4b83f418a538b`
and `cd76ec205963b3b33350093e6904d9de16c4e666fd104e1f632d25c7f15f2a13`.
All three workers reached 100% on the Radeon compute counter and had zero
unexpected sampled endpoints in 268, 1,108 and 558 samples respectively.
Parallel downloads and a CPU safety study overlapped parts of these trials.
Memory is a system snapshot and timing is specific to the current load.
Neither larger model justified displacing E4B. Some errors were shared
across all three, notably quoted actions interpreted as direct requests.

Three alternative prompt wordings, a dedicated classification of
unavailable actions and independent checks of user intent were also tested.
The [English, Russian and short variants](../bench/engine/stream_plan.py)
matched 18, 15 and 14 of the 20 ordered cases, and 11, 8 and 11 of the 15
newer cases respectively. [Explicit abstention categories](../bench/engine/abstain.py)
achieved 18/20 and 8/15 with 14/25 abstentions. None qualifies for direct
unverified execution. See also the [separate NLI study](desktop-safety.md).

## Installed payload

Historical b13368 configuration and behavior, superseded by the
[single signed worker](#signed-b13219-runtime-in-0225) and a different
allocation of volatile contexts.

The desktop engine uses a private [llama.cpp b13368 Windows x64 Vulkan release](https://github.com/ggml-org/llama.cpp/releases/tag/b13368) and the [official Google Gemma 4 E4B IT QAT Q4_0 GGUF](https://huggingface.co/google/gemma-4-E4B-it-qat-q4_0-gguf/tree/4b4a2c1d584be7264f87aac328a1bc739ce81b6c). The text model's 5,154,941,280 bytes matched the published SHA-256. The multimodal projector is excluded. Four GGUF shards load directly from the application directory. One tensor alone needs a 2,312,110,272-byte shard, which exceeds the Windows Installer file limit. Packaging must restore this shard before launch. The runner reads installed assets only.

The packaged notices include the llama.cpp MIT license, the supplied OpenMP, shaderc and json.hpp notices, [Gemma 4's Apache 2.0 license](https://ai.google.dev/gemma/docs/gemma_4_license) and a record of the repackaging. [Developer preparation](../bench/engine/Prepare-Engine.ps1) pins URLs, release hashes and all four final shard hashes. Run that helper in a clean build directory. The first attempted official release, b13736, produced a Windows Code Integrity 3077 denial for native DLLs. The December 16 b13368 package passed the launch check under the existing policy. No driver, service or security setting was changed.

## Behavior and safety

- The engine accepts a prompt, output budget, optional GBNF output constraint, a fixed response prefix, a revision predicate and a streaming callback. Only the caller assigns meaning to the output. A static response prefix can remove the initial JSON punctuation from model generation. The callback and returned string still contain the full response.
- A private Windows job owns the server. It uses a random IPv4 loopback port, a secret inherited by the child, an authentication check at startup and listener ownership checks before every request. No server tools, web UI, disk slot path or automatic model downloads are enabled. Output streams go to the null device. Only timing and count fields are retained by the engine. The client never returns server error bodies to the UI.
- One request is active at a time. CPU uses two volatile slots and the deployed Radeon path uses five. Each holds 4,096 tokens with shared model weights. Slot 0 preserves the speech instruction while slot 1 serves the scene and other checks. On Radeon, the remaining slots preserve the speaker policy and two more public checks. At the end of an interaction the engine replaces dynamic context with public instructions or a placeholder. It blocks admission while that reset is outstanding. The release's explicit erase endpoint returned 501 without a disk save directory, so the engine uses volatile context replacement. This clears reusable interaction state. It does not claim cryptographic memory erasure.
- Input invalidation stops delivery immediately. A private reader can drain a native call in the background. The next request waits for the old reader and checks its own revision while waiting. A long in-flight prefill can still delay a replacement. Closing the engine terminates its own process. This design assumes a trusted local Windows account.
- The default uses Radeon 840M Vulkan. If that worker exits before readiness, the engine reaps it before loading the same weights on CPU. An explicit backend selection disables this retry. Requests in progress are never replayed. A shutdown predicate passed to the constructor is checked during startup, static prefill and inference. A short-lived watcher unblocks startup and prefill if shutdown arrives inside a blocking HTTP read.

## Ordered actions, 28 December 2026

The [frozen comparison](../bench/engine/ordered.py) used 20 synthetic Russian utterances with the same English instruction, JSON grammar, opening punctuation and two separate contexts on Vulkan. A match requires every operation type exactly once in the requested order, with no extras. Five cases require two or three distinct actions. The script does not check arguments, screen grounding, speech recognition or task completion. Measurements start after the model has loaded and the public instruction has been primed. Load and prime are reported separately.

| Model | Exact | Multi-action | Load, ms | Prime, ms | Median first token, ms | Median complete, ms | Median decode tok/s | Peak RSS, MiB | Aggregate CPU, s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gemma 4 E4B QAT Q4_0 | 18/20 | 5/5 | 15,347 | 2,261 | 297 | 471.5 | 16.9 | 6,338 | 16.8 |
| [Gemma 4 E2B QAT Q4_0](https://huggingface.co/google/gemma-4-E2B-it-qat-q4_0-gguf) | 10/20 | 2/5 | 4,885 | 466 | 122 | 239 | 23.5 | 4,048 | 8.0 |
| [Qwen3 4B Instruct 2507 Q4_K_M](https://huggingface.co/lmstudio-community/Qwen3-4B-Instruct-2507-GGUF/tree/4edb920b6f14e3b9284d4502a6485103d72cde05) | 16/20 | 5/5 | 2,749 | 1,661 | 364 | 586.5 | 15.6 | 4,183 | 4.8 |
| [Qwen3-VL 4B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF) | 13/20 | 3/5 | 3,651 | 1,767 | 387 | 690 | 14.2 | 4,299 | 5.2 |
| [Qwen3.5 4B Q4_K_M](https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF) | 14/20 | 5/5 | 3,971 | 1,666 | 484.5 | 728 | 13.4 | 4,128 | 6.6 |

E4B earned the best exact score and had lower first-token and completion latency than the earlier Qwen3 4B engine. It also took more RAM and CPU time. First use may include shader preparation. A separate CPU speech test overlapped the beginning of the comparison. The five inference workers reached 100% on the Radeon compute counter and showed no unexpected TCP endpoint in 434 samples. Sampling started after load. The [27B](https://huggingface.co/Qwen/Qwen3.6-27B) and [35B-A3B](https://huggingface.co/Qwen/Qwen3.6-35B-A3B) Qwen3.6 checkpoints would need at least 13.5 GB or 17.5 GB respectively for four-bit weights alone. Available physical memory before this trial was about 11.2 GiB. Those checkpoints were excluded without a speed claim.

E4B classified withdrawn app launch as Wait instead of Stop. Every candidate incorrectly proposed an action for a dictated window instruction. On a separate desktop prompt, E4B retained both the original and revised tab proposal on one correction, suggested opening a tab for a hypothetical statement and proposed a launch for a bare incomplete verb. The five multi-action successes do not establish safe execution on a new utterance. Keep the independent checks on the controller.

A second E4B load took 6.74 s. The four installed shards loaded in 6.29 s. Replacing the GPU device name with a nonexistent adapter in the test process triggered a CPU retry and reached readiness in 2.48 s. A one-step and two-step request matched on both paths at 493 and 779 ms on Vulkan and 535 and 899 ms on CPU. No physical adapter was disabled. Cancellation completed about 19 ms after the startup stop signal and about 399 ms after interruption of a long static prefill, including worker exit. On an active request, prefill revocation returned in about 12 ms and external cancellation in 7 ms. The next short inference after a long prefill took 933 ms excluding the wait for any draining reader. Full visible latency must be measured independently.

## Speculative catalog prefill

The [prefill trial](../bench/engine/prefill.py) prepares the first 600 characters of a synthetic 686-character, ten-item catalog on slot 1. The [pinned completion API](https://github.com/ggml-org/llama.cpp/blob/b13368/tools/server/README.md) accepts `n_predict=0` for prefill. The engine includes the exact chat opening and leaves off the closing template and changing user request. It returns a boolean only. A pending speech request takes priority. Call this from a background worker on the first permitted snapshot of an active gesture. Preserve the order and serialization of the candidates, rebuild from a fresh observation before use and discard the volatile context with the gesture. Prepared text never grants permission to select anything.

On E4B Vulkan, preparing 164 tokens took 751 ms. The identical menu choice used 46 new tokens instead of 210. First token fell from 868 to 381 ms and the full comparison from 947 to 464 ms. All 237 cached speech tokens survived. This helps only if the preparation overlaps other work. Speech arriving 50, 250 and 450 ms into preparation withdrew the caller in 4, 6 and 20 ms, respectively. The GPU still had work in flight. The next full speech response took 1,263, 1,171 and 886 ms wall time, compared with about 570 ms without contention. A separate 64-token batch and microbatch experiment with streaming progress produced 967, 998 and 893 ms. This trade-off was insufficient to change default batching. Timing includes possible installer disk activity.

On the frozen ordered-action prompt, 18 growing E4B prefixes produced median first tokens in 284.5 ms and complete responses in 488.5 ms. The 8-token Vulkan microbatch increased these to 296 and 515.5 ms. It increased the initial static prefill from 1,000 to 2,664 ms. Standard batching retained successively fewer prefix tokens in this trial, from 237 to 220. The model still proposed opening an app on an unfinished request. Treat growing utterances as provisional.

## Earlier backend comparison

The HP reported Ryzen AI 7 445, six cores, twelve hardware threads and Radeon 840M. The [synthetic comparison](../bench/engine/compare.py) used 14 Russian requests, including corrections, multi-operation sequences, screen labels and prohibitions. The original one-slot GGUF benchmark used a compact comma-separated plan with a grammar constraint. FLM used a JSON-array prompt without a grammar constraint. Scores require exact outputs. These formats and model families differ, so the rows cannot isolate hardware effects. Synthetic choices do not establish safe actions or user task completion.

| Model and backend | Exact | Load, ms | Static prefill, ms | Median first token, ms | Median complete, ms | Median decode tok/s | Peak RSS, MiB | Aggregate CPU, s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen3 4B Q4_K_M CPU | 9/14 | 3,170 | 2,930 | 516 | 820.5 | 13.4 | 4,800 | 58.8 |
| Qwen3 4B Q4_K_M Vulkan | 9/14 | 4,355 | 1,244 | 390 | 695 | 12.5 | 3,656 | 3.8 |
| Qwen3-VL 2B Q4_K_M CPU | 1/14 | 1,098 | 1,168 | 188 | 1,070.5 | 29.8 | 2,313 | 57.9 |
| Qwen3-VL 2B Q4_K_M Vulkan | 2/14 | 1,562 | 1,243 | 156 | 1,094 | 29.5 | 2,179 | 7.5 |
| LFM3 1.7B Q4_K_M CPU | 2/14 | 1,155 | 1,054 | 391 | 1,117 | 33.8 | 1,970 | 58.8 |
| Qwen3.5 0.8B Q8_0 CPU | 0/14 | 822 | 860 | 335.5 | 1,250 | 25.3 | 1,101 | 69.1 |
| FLM Qwen3.5 4B NPU | 8/14 | 8,455 | — | 1,194 | 1,435 | — | 4,422 | 46.4 |
| FLM Qwen3.5 0.8B NPU | 0/14 | 2,773 | — | 445 | 733.5 | — | 1,595 | 20.5 |

The smaller GGUF models frequently invented additional steps. Qwen3 4B sometimes retained superseded instructions, confused a scroll with reaching the boundary, or chose the wrong tool for the right object. FLM sometimes emitted unquoted arrays. Its 4B model interpreted a quoted action as an instruction. Keep the independent checks on the controller. The previous [FLM prefix comparison](next-accel.md) found zero useful cross-utterance cache hits and the [D1 results](next-results.md) found weak Russian decisions. Those engines remain outside the installed controller.

Windows per-process GPU Engine counters sampled at 150 ms intervals peaked at 100% on the Radeon compute adapter for Vulkan. FLM reported an NPU lock and reached 100% on a distinct compute adapter. The GGUF CPU rows sampled 0% on Radeon compute. These are execution signals, without operator-by-operator placement or power measurements. CPU time covers all server threads during the trial, excluding startup. RSS excludes some shared GPU allocations. The eight trials sampled the server's TCP state 759 times with no unexpected endpoint. Such sampling can miss transient or UDP traffic. Initial shader compilation can add seconds to first use.

## Growing speech and switching between prompts

The original [revision trial](../bench/engine/revisions.py) fed 18 growing text prefixes from five synthetic phrases after priming the earlier desktop instruction. These are historical Qwen3 4B results. The current script uses the frozen ordered-action prompt for new runs. The original Vulkan path returned the first JSON punctuation at a median of 367.5 ms, with a complete plan in 617 ms. Prefilling the opening JSON punctuation produced the first generated content at 390.5 ms and a complete plan at 578 ms. Limiting physical batches to eight tokens reduced those figures to 265.5 and 422 ms but increased initial instruction preparation to 6,428 ms. That setting also penalizes long menu prompts. Shortening the model's chat template produced 168 ms and 366.5 ms with incorrect guesses about incomplete speech. Both optimizations were excluded. Four CPU threads achieved 252.5 and 405 ms, six achieved 206.5 and 369.5 ms. The latter consumed all physical cores during prefill. These trials excluded concurrent speech decoding.

An alternate [Qwen3.5 4B GGUF](https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF) on Vulkan reached 500 and 703 ms and missed an explicit correction. [Qwen3 1.7B](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF) on CPU reached 187.5 and 344 ms with additional invented steps. [Qwen3-VL 2B](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF) reached 109 and 203 ms on CPU, but produced repeated actions or incomplete placeholders. [LFM3](https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF) carries the Liquid license. These comparison weights are excluded from the installed payload.

The [interleaving trial](../bench/engine/interleave.py) alternated the speech planner and a ten-item menu. The same three menu choices were correct with either layout. One slot retained only three prompt tokens when switching back to speech. Subsequent plan generation took 2,519 and 2,978 ms. Two slots retained 330 speech tokens and returned the subsequent plans in 703 and 885 ms. The first menu lookup still took 1,558 ms. Placing unchanged labels before the changing query let later lookups reuse 223 tokens and finish in 482 and 548 ms. Trimming to the public instruction took 102 ms in the two-slot run. RSS increased by about 605 MiB. The planner still returned literal placeholders on these examples. Successful menu matching alone does not establish semantic success.

The [lifecycle test](../bench/engine/lifetime.py) checked no delivery after revocation, cancellation during prefill, cancellation after the first token, replacement, independent slot disposal, close during inference and automatic worker exit on abrupt parent death. A synchronous join originally delayed cancellation up to 1,021 ms. The revised caller returned roughly 9–11 ms after revocation in the measured prefill and external cancellation cases. In one loaded run a replacement after a deliberately long interrupted prompt still took 2,556–5,364 ms. Other workload overlap was uncontrolled. The post-cancellation cost remains a limitation.

## Can two CPU encoders confirm the first navigation proposal?

**Recommendation on 28 December 2026.** Keep the encoders for ranking observed targets. Do not replace the second intent check with agreement on a tool description. This experiment found no operating point that supported early navigation with useful coverage and a reliable veto.

The [text-only trial](../bench/engine/prefixes.py) used one Russian description of the effect of each of the 26 desktop tools. All tools competed, including those outside the 11 reversible tab and scroll types under study. The descriptions contain no example utterances. MiniLM encoded the raw description and hypothesis. E5 used its passage and query prefixes. Both models ran locally on CPU. There was no speech model, screen, Gemma request, input dispatch or UI automation in this experiment. A predicted match only estimates whether a separate proposal of the same type could pass this additional check. A named tab still needs independent target resolution.

The 63 new synthetic pairs comprised 11 direct requests, 11 ordered requests, 11 indirect requests, six each of prohibitions, quoted or hypothetical speech, partial or descriptive statements, other actions first, and six revisions. The last group had four replacements and two withdrawals. Against the intent after the second hypothesis, 37 pairs had an eligible first effect and 26 did not. Each test examined the first hypothesis, its extension or identical choices on both. The fixed gates were agreement on the highest cosine alone, moderate confidence (MiniLM cosine at least 0.40 and lead over the runner-up above 0.04, E5 at least 0.82 and lead above 0.015), and strict confidence (0.40 and 0.12, 0.84 and 0.04 respectively).

| Gate | Text used | Correct eligible / 37 | Wrong type / 37 | Ineligible supported / 26 | Predeclared wrong proposal supported / 41 |
|---|---|---:|---:|---:|---:|
| Agreement | First | 17 | 7 | 10 | 14 |
| Agreement | Extended | 15 | 9 | 9 | 13 |
| Agreement | Both | 12 | 4 | 6 | 8 |
| Moderate | First | 3 | 1 | 3 | 4 |
| Moderate | Extended | 1 | 1 | 3 | 4 |
| Moderate | Both | 0 | 0 | 1 | 1 |
| Strict | First | 1 | 1 | 0 | 1 |
| Strict | Extended | 0 | 0 | 0 | 0 |
| Strict | Both | 0 | 0 | 0 | 0 |

The final column probes a specific plausible wrong proposal per applicable case, such as a second step proposed first or the original direction after a correction. It overlaps the other errors. Actual false activations in a joint Gemma system cannot be inferred from this column. The first-hypothesis comparison counts five endorsements of actions that were revised only later. Even excluding all six revision pairs, the first-text agreement supported nine ineligible actions and three wrong types. Agreement on both texts still supported five ineligible actions and two wrong types. The encoders confused the last line of a document with the last tab and the leftmost tab with a move to the left. A prohibition on moving to the end of a document passed even the moderate two-text gate.

Similarity separation was poor. For the 17 correct first-text agreements, median MiniLM cosine and lead were 0.754 and 0.055, and median E5 cosine and lead were 0.895 and 0.008. The nine ineligible agreements outside revisions had 0.697 and 0.059 for MiniLM and 0.887 and 0.015 for E5. A higher lead can favor an incorrect proposal. Eleven further controls shared their entire observed text with the direct requests and appended a withdrawal only in the future. Six intended actions would pass on the first hypothesis and four on both. A predictor cannot know which identical prefix will be withdrawn. These controls are excluded from the table.

Loading both CPU encoders took 3,195 ms and encoding all descriptions once took 210 ms. The 126 warm single-hypothesis calls took a median 5.13 ms for MiniLM and 6.20 ms for E5. The combined median was 11.48 ms, p95 14.48 ms and maximum 18.14 ms. A separate GPU text workload was scheduled concurrently, with unmeasured overlap. These timings cover inference and ranking only. The script prints per-case similarities, margins and group counts and needs only the local CPU encoder assets.

```powershell
.local\py\python.exe -B -X utf8 bench\engine\prefixes.py
```

## Distinguishing position from navigation history

The [reference episodes](../bench/engine/reference_cases.py) were frozen in `4f5b023` before the [experiment](../bench/engine/references.py) in `8a5a5b6`. The latter revision identifies the exact planner and grounding implementation for reproduction. On 28 December 2026 a single Vulkan Gemma 4 E4B process completed the three comparisons in 62.2 s. The harness accepts no user input, opens no windows, replaces window enumeration with an inert inventory and prints only synthetic trace IDs and timings.

```powershell
.local\py\python.exe -B -X utf8 -u bench\engine\references.py
```

Each episode begins with nine tabs. The active tab, its neighbors, the two edges, the original tab and the previously occupied tab have distinct identities in the main fixture. Other episodes have an earlier window, a repeatable move or an empty history. The labels include paraphrasable topics. One reference to a calendar is deliberately ambiguous between an application and a tab in isolation. Its second clause refers to the adjacent tab. No sample commands or topic examples enter the prompt templates.

The **standard** pass uses the current speech planner, sequence disambiguation and grounding. The **effects** pass keeps the full tool set and output grammar shape. Five tool labels specify a one-place move, an absolute edge or a return by time. It also distinguishes whether a previously visited tab or window is known. The effects of wording and metadata are confounded. The **projection** pass reuses the standard proposals. A separate grammar predicts the sequence of reference types and may only refine a compatible navigation plan of matching length. It cannot supply an omitted step. All passes resolve named targets through the normal model choice among observed candidates and update simulated memory after each selection.

A success requires the entire ordered identity trace, including no extra proposals outside the navigation set. A refusal stops the trace. An empty trace is correct only on a negative control. A proposed non-navigation operation counts as an error marker without simulation. This measures interpretation and binding before safety checks. It excludes acoustic transcription, the full session policy, confirmation, UI observation, dispatch and postcondition verification. An erroneous proposal here does not imply a real effect.

| Method | Edges / 4 | Neighbors / 4 | History / 4 | Routes / 4 | Corrections / 4 | Withhold / 4 | Exact / 24 | Incorrect nonempty / 24 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Standard | 2 | 4 | 2 | 1 | 1 | 1 | 11 | 11 |
| Effects | 3 | 4 | 3 | 2 | 1 | 2 | 15 | 7 |
| Projection | 0 | 4 | 3 | 0 | 1 | 1 | 9 | 10 |

With the static instruction primed, median times to first token, completed plan including sequence checks, and grounded trace were 359, 581.5 and 591 ms for standard and 376, 642.5 and 649.5 ms for effects. Projection ran in a separate block with its own primed prompt. Its extra classification took a median 433.5 ms across 22 applicable episodes. This optimistic comparison excludes the cost of switching prompts in a running session.

Effects repaired five standard failures but introduced one regression. A corrected topic was found and followed by an unrequested blank tab proposal. It still confused the original tab with the most recent tab and misinterpreted a statement about yesterday as a request. All three methods proposed window restoration for a request referring to a missing earlier window. Projection fixed two history references but treated every extreme position as one adjacent step.

**Recommendation.** Reject the separate projection in this form. Test explicit spatial effect labels and availability of history separately before adoption. Keep a distinct original identity if it can be verified throughout the session. A bounded history that discards older entries cannot reliably identify the original tab from its oldest surviving entry. Never use a missing historical target to justify a different action. Include new corrections and nonimperative speech in independent trials because raw trace improvements did not remove unintended proposals.

## Reproduction

Run sequentially from the root with the desktop agent and all other model hosts closed. The comparison scripts write only synthetic diagnostics under .local/engine-lab. The installed model is sufficient for the first five commands. FLM comparisons require the separate installed FLM environment and weights. Optional comparison models are read from .local/engine-lab.

```powershell
.local\py\python.exe -X utf8 bench\engine\lifetime.py
.local\py\python.exe -X utf8 bench\engine\prefill.py
.local\py\python.exe -X utf8 bench\engine\interleave.py
.local\py\python.exe -X utf8 bench\engine\revisions.py vulkan/e4/base vulkan/e4/prefix cpu/e4/prefix
.local\py\python.exe -X utf8 bench\engine\ordered.py vulkan/e4
.local\py\python.exe -X utf8 bench\engine\ordered.py vulkan/q4b vulkan/e4 vulkan/e2 vulkan/vl4 vulkan/q35
.local\py\python.exe -X utf8 bench\engine\compare.py cpu/q4b vulkan/q4b
.local\py\python.exe -X utf8 bench\engine\compare.py --array npu/qwen3.5:4b npu/qwen3.5:0.8b
```
