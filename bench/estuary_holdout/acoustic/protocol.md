# Pre-activation acoustic amendment

The original Estuary UIA probe completed on all four reserved sites.
The first trial launcher exited at the acoustic gate in run.py line 132.
There was no Host, activation, recognizer, plan or outcome. The empty
ledger and error receipt are preserved. Replaying only the fixed voice
recipe reproduced the failure. There were 24 ordered single takes. One
had a minimum internal quiet maximum of 340 ms after twelve attempts.
The first failed launch did not write clip hashes. The diagnosis file
contains the separate reproduction.

Freeze this narrow amendment before further synthesis. Keep all tasks,
speech text, duration factors, ordinary voice, eligible padded audio,
isolation conditions, case order, host, timing, observer, judge and
standalone audit unchanged. Use the same one-take rule and maximum
300 ms quiet. No splicing or silence edits. The only substitution
permitted is the first qualifying waveform for an out-of-range item.

1. Reproduce the original 24 renders and compare metadata and padded
   waveform SHA-256 against the diagnosis. Retain every in-range clip.
2. In fresh native Python children, run the exact same full sequence
   with the same voice and seeds 670382, 670383, 670384, in order.
   Stop when each originally out-of-range item has its first qualifying
   replacement. If still incomplete, use the local Denis voice with
   seeds 670381, 670382 and 670383 under the same ordered rule. If no
   replacement qualifies, abort without activating the subject.
3. Perform this calibration without the installed application. Persist
   only synthetic hashes and timings. Reproduce these exact selected
   clips and check their digests before instantiating the installed Host.
   Record the voice and seed of the replacement separately. The isolated
   subject receives the same bytes at the same PCM feed as before.
4. Run the original receipt audit and cross-check each actual waveform
   against the pre-activation selection. Report the acoustic issue,
   any changed voice, and any technical interruption separately.

The renderer differs from the original in script location and explicit
seed and voice parameters only. The wrapper uses the original run
function and execution controls. It substitutes only the in-memory
synthetic audio source on the test harness.
