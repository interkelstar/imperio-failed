# Production speech loader parity

The [loader experiment](memory_giga.md) compared isolated conversion
strategies. This check calls the actual desktop loader from 893f02e
with its normal private CPU warm-up. Neither the loader nor its
conversion functions are replaced. The reference is the first
stock process from that study, archived locally at
~~~text
.local/giga-load-tlidrm59/0-stock.json
0a9e63febc576052c87d63cb316971b80327a592028f1db37a129455c1bc707a
~~~

The controller pins the original test helper, reference, production
source, model manifest and Estuary receipts. It regenerates the 24
disclosed synthetic clips under the original procedure. A fresh
recognizer receives only hash-verified PCM and processes the bank
in forward and reverse order. The test compares each intermediate
text digest and marker pair, each finish and rescore, and the full
model fingerprint defined in the loader experiment. A mismatch fails
the run. The report is saved before comparison to aid diagnosis.
The temporary report includes digests, counts, timing and memory
measurements, with no waveforms.

The installed mode checks every file against the specified local
inventory and requires the same loader and speech assets. It uses
the installed isolated Python and imports the recognizer from the
installed source tree. The development controller retains its own
two Piper jobs. All three jobs run sequentially with the original
3,072 MiB single-process Job limit and offline checks. The minimum
initial free RAM and free commit are each 7,168 MiB. The watchdog
stops on either value below 4,096 MiB. This isolates recognition
from the UI, host IPC and real-time packet scheduling.

## Reproduction

Use the development Python to launch the controller. Only the first
command is inert. The two live modes require separate exclusive CPU
windows. For the installed mode, supply the verified release inventory
and its previously recorded SHA-256 digest.

~~~powershell
$py = '.local/py/python.exe'
$test = 'bench/engine/memory_giga_current.py'
& $py -I -B -X utf8 $test --check
& $py -I -B -X utf8 $test --live
& $py -I -B -X utf8 $test --live --installed $inventory $sha256
~~~

## Development result

The 893f02e loader matched all 123 packed layers, 494 module entries,
125 parameter entries and two buffers. Across both orders the
3,526 packet outputs with markers, 48 final outputs with markers
and 48 rescored strings matched the stock record exactly.

| Metric | First stock run | Development |
|---|---:|---:|
| Job peak MiB | 2,577 | 1,262 |
| Peak working set MiB | 1,702 | 1,079 |
| Ready private MiB | 1,923 | 645 |
| Private after both orders MiB | 2,039 | 791 |
| Ready ms | 8,706 | 5,650 |
| Median / maximum feed ms | 0.510 / 115.803 | 0.525 / 169.942 |
| Median finish with rescore ms | 149.807 | 154.664 |

Minimum free commit and RAM in 774 recognizer polls were 7,754 and
10,120 MiB. No sampled child endpoint appeared. The 1,315 MiB
reduction in Job peak agrees with the isolated scratch experiment.
Packet maximum and median finish were higher than the first stock
run. One unpaced pass per implementation under different cache and
scheduling conditions cannot establish a latency improvement.

The development record is local.

~~~text
.local/giga-load-of3yjd95/current.json
e4e573ec9a3695fd91fa96322cf20f522fe7115f8b4db0d6c20224b5d42dfb5a
~~~
