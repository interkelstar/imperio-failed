# Memory reserve during standby and recovery

On 29 December 2026 two development recovery tests stopped on the
existing 480 MiB reserve before a complete run. The guard stops the
owned workers immediately. It samples both remaining system commit
and available physical RAM. It does not configure Windows. A low
sample is a risk on this machine even if Windows later raises the
commit limit. Do not equate private bytes, file-backed working set
and free system commit.

| Trial under .local/independent | Result |
| --- | --- |
| recover35a | Trace helper passed name twice on the first spawn. Stopped before testing. Fixed at eb1ae0f. |
| recover35b | First Vulkan wake succeeded. Guard stopped the recovery launch at minimum 380 MiB remaining commit. |
| recover35c | Stopped on the initial wake at 259 MiB remaining commit. |
| recover35d | Both paths finished with the repackaged graphs. Minimum 712 MiB remaining commit, 2,709 MiB free RAM. |

On both memory stops all tracked model processes had exited with
code 1, but the immediate descendant check was false. A subsequent
poll found no live test Python or language service. Keep both runs
as failures. No OS settings or reserve thresholds changed.

## Two changes at 547859d

* Both encoders use the same serialized Unigram model. Compare it
  once before publication. Share this immutable core only when
  equal. Keep two independently configured tokenizers. Their
  normalizers, added tokens, truncation and padding differ.
* Use [ONNX external data](../../packaging/vocabulary.py) for the
  single large vocabulary initializer in each graph. Development
  build dependency ONNX 1.22.0 under .local/rai/inspect. Isolated
  from the runtime. No file generated on first run. The original
  models in the development tree and the source pins stay intact.
  Both split files have independent hashes. Each graph must reload
  equal to every field of the original. The first comparison failed
  because ONNX explicitly set a previously absent DEFAULT location
  field. Restore that presence bit only after checking the value.
  Both reloads then passed, with 384,056,832 and 96,014,208 unchanged
  table bytes. The entire graph stays FP32 or quantized as before.

In the [paired isolated test](lexicon.py) the first attempt lex35a
blocked a local hostname lookup during platform import. No encoder
results. Allow local gethostname only. The baseline lex35b and
development lex35c with just shared Unigram matched SHA-256
511fd3e79a104276baf5000ab70dadc165eb1eeb8244f2d56a320871f4c5e5e0.
Each ran 108 batches, forward and reverse and four concurrent readers.
IDs, offsets, masks, truncation, pooled vectors and available individual
vectors matched. Loaded private memory fell from 1,138.66 to 885.56
MiB with no peak reduction (1,292.91 to 1,292.79 MiB). A separate
arena-off check had left private memory around 1,149 MiB.

[Development replay](mapped_recovery.py) selected just the two new
validated ONNX paths from .local/delivery/mapping-1cgtepw0 while
retaining the normal speech and language binaries. The [resident
test](waking_live.py) reached speech-ready in 10,272 ms, woke with
slots 0, 2 and 5 in 7,566 ms, then restored 0 and 2, unloaded and
interrupted only its own speech worker. The replacement reached
full readiness in 19,547 ms, priming 0 and 2 through 14. Both
unloads took under 590 ms. 296 samples, no external endpoint and
no surviving children in .local/wake-recovery-lrcrrfht. No capture,
speech, screen, action, settings or input. Verify the installed files
and replay separately. The remaining reserve is still tight.
