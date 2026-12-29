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

## Recognition results

Both the development and installed 893f02e loaders matched all 123
packed layers, 494 module entries, 125 parameter entries and two
buffers. Each matched the stock record exactly on 3,526 packet
outputs with markers, 48 final outputs with markers and 48 rescored
strings over the two orders.

| Metric | First stock run | Development | Installed 0.2.26 |
|---|---:|---:|---:|
| Job peak MiB | 2,577 | 1,262 | 1,266 |
| Peak working set MiB | 1,702 | 1,079 | 1,080 |
| Ready private MiB | 1,923 | 645 | 644 |
| Private after both orders MiB | 2,039 | 791 | 787 |
| Ready ms | 8,706 | 5,650 | 12,009 |
| Median / maximum feed ms | 0.510 / 115.803 | 0.525 / 169.942 | 0.529 / 121.133 |
| Median finish with rescore ms | 149.807 | 154.664 | 146.333 |

The development run had 7,754 MiB minimum free commit and 10,120 MiB
minimum free RAM across 774 recognizer polls. The installed run had
7,558 and 10,474 MiB respectively across 877 polls. Neither showed
a sampled child endpoint. Installed Job peak was 1,311 MiB below
stock and private memory at readiness was 1,279 MiB lower.

The installed child took 12,009 ms to reach readiness, 3,303 ms
longer than the first stock process. It had already spent 11,832 ms
at the return from the loader, before warm-up. These times exclude
the controller's package hash checks and synthesis. One unpaced pass
per implementation under different cache and scheduling conditions
cannot establish a latency improvement or isolate the slowdown.
The test covers the installed speech runtime in isolation. Whole
application startup and packet-age behavior require separate tests.

The development record is local.

~~~text
.local/giga-load-of3yjd95/current.json
e4e573ec9a3695fd91fa96322cf20f522fe7115f8b4db0d6c20224b5d42dfb5a
~~~

The installed run checked 9,403 files for product
{D700DE7C-1A1E-420D-80B3-3BAE3C2B6DFC}. An independent offline
comparison of the stored arrays against both stock traversals
confirmed the reported equality. Local evidence and SHA-256 values
follow in inventory, report and controller output order.

~~~text
installed.json
e83d1c4685fc233046b55cda02b5b2cd80ae626fe9818000718f5e9551ccda9c
.local/giga-load-mqo94c7f/current.json
bfe22ebb4238cdd42bb5acf55dff5898ecd83d34c08094283f634977f9e74453
.local/independent/gate29/ivoiceverify.txt
f7fe14bc3b86a4cf1bdb593cc2b21014d9f1050f2e448e9435d3ef3ac33066e5
~~~
