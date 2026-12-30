# Speech first after a model unload

Measure the development Resident during Vulkan wake with real
speech already arriving. The released Cirrus b2101 recording is
a short independently authored navigation request. Include b2112
as a negative. Use the same hash-checked synthetic samples in both
orders. The workload and old results are public. No new blind
acceptance, no UI work or actual user input.

Keep a single real speech worker and both screen encoders loaded.
Ask for the speech-ready tier first, then alternate A B B A. Repeat the four-arm comparison per clip. For
each wake start from an unloaded language process. Ask the Resident
to load before feeding audio. Use waking=False for the original
public prime and waking=True for the first-use path. Supply the
real Resident.need callback to the production _infer loop. Deny
all input or observation paths, use a single fixed browser context
with no usable process or window identity. Exercise the actual
Session.feed interface on the 40 ms clock, release at waveform end.
Verify all wire responses, publications and packet ages in memory. Persist digests and metrics. Include
time waiting for model initialization. Reset the service after the
gesture before the next unload. No other model owners.

Require identical decoder readings, proposal on the sealed text,
no unexpected successful early handoff, no capture or model fault,
no live process after exit, no external endpoint sampled, verified
service and worker ownership and uninterrupted 850 ms packet-age
guard. Require a shorter interval from wake to a matching final
proposal in both mirrored comparisons for each self-contained
positive. Count failures and lost releases separately. Do not treat
a tool proposal as a completed action or a fresh foreground grant.

Use the development interpreter with -I -B -X utf8 and
[pcm.py](pcm.py) --check, then --live with all other owners stopped.
Use revision 401367e. Require the same language executable, results
on each reading and exact raw PCM digests. The positive must give
the expected next action. Reject active proposals on the control.
Check startup memory before rendering and before the service starts.
Abort below the normal 480 MiB reserve, including while priming.


## Outcome with recovery checks · 29 December 2026

The [recovery test](../revision/waking.py) detected a potential gap
between the wake request and creation of a replacement recognizer.
401367e binds the waking path to both original speech and retrieval
objects. Its ten inert tests and 62 other startup checks passed.
This does not prove a live mid-request recovery.

The [PCM comparison](pcm.py) at dcb1ccc passed. Each row starts
with the same recognizer, a new language process, and no existing
gesture. Only two distinct synthetic recordings, four exposures each.
The end clock includes a complete proposal corresponding to the exact
sealed speech. It excludes any actual observation, post-plan checks,
dispatch and display.

| Recording | A ms | B ms | B ms | A ms | Peak packet age ms |
|---|---:|---:|---:|---:|---:|
| b2101, positive | 12070 | 8220 | 8297 | 12093 | 61.46 |
| b2112, control | 12612 | 8448 | 8707 | 11723 | 68.00 |

All 660 frames arrived. The decoder messages and full speech states
matched for each recording. The correct adjacent proposal was 3,850
and 3,796 ms earlier on wake. The control had no active proposal.
Neither is a demonstration of responsiveness during speech.
Minimum available RAM 1,674 MiB, minimum commit headroom 581 MiB.
726 samples, no external endpoint observed. One speech and eight
language processes retired. No surviving descendants.

Local .local/wake-pcm-6thzj1ug/summary.json SHA-256
0757d688d0934d01600b9818e35e5efbf64c9ca8affce582c97a4823dba4ebaf.
See the [reading comparison](wake-results.md) for a separate first
request with a prepared visible line.


## Installed 0.2.32 · 29 December 2026

[Installed comparison](pcm.py) using the private interpreter, verified
inventory f7a7e5f4673a194921df0c5ca8cf06e3435b88ca32fe6af41acc37697e66d7ef
and frozen source dd25bf1. As above, A requests full preparation and B
is speech-triggered wake. The installed model, executable and speech
path stay fixed. Only listening and planning run. No foreground,
permission check, UI or dispatch. Two previously published recordings.

| Recording | A ms | B ms | B ms | A ms | Peak packet age ms |
|---|---:|---:|---:|---:|---:|
| b2101, positive | 11573 | 8130 | 6391 | 9728 | 37.28 |
| b2112, control | 9473 | 8323 | 7893 | 11828 | 60.64 |

660/660 frames, maximum delivery lag 8.12 ms. Matching PCM, decoder
messages and speech states for each recording. The correct adjacent
proposal arrived 3,443 and 3,337 ms earlier but still 6,150 and 4,411
ms after speech ended in B. No active proposal on the control.
These timings cannot measure visible effects. Minimum RAM available
2,700 MiB, minimum remaining commit **491 MiB**, only 11 MiB over the
abort threshold. Memory pressure remains a risk. No external endpoint
seen in 676 samples. All nine children closed.

Records in .local/wake-pcm-hpc0ko3j. Summary SHA-256
7a0d1fd4b5b84f7a189959ae5775820826e743a8fe7e75388558eaa2436c2ec4,
trace SHA-256
53e0bd21b7151a911c0da0d7a210029e63880fe2508d0e9100672e3f6b99d7fe.
