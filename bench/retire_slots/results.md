# Cleanup and next request

The [Vulkan ABBA screen](protocol.md) on the signed E4B worker
completed 56 episodes including the interrupted-reader checks.
B used the in-memory patch 857625dd2bdb3bb386c72a28d98e47195c851c60734ea2aa539e54a6d067ec8a.
All request and completed response digests matched in both directions.
No interrupted answer escaped. Every touched slot had to be restored
and the reader drained before reuse. This verifies logical retirement
on this worker, without claiming physical erasure of device memory.

| Order | Gap ms | Reset | Fence | First next token | Through attribution |
|---|---:|---:|---:|---:|---:|
| AB | 0 | -81 | -81 | -91 | -84 |
| BA | 0 | -119 | -119 | -93 | -90 |
| AB | 500 | -96 | 0 | -12 | -12 |
| BA | 500 | -103 | 0 | -0.5 | -16 |

Medians in ms of B minus A for the four interrupted requests.
At zero delay the complete control through attribution varied by
+21 and -104 ms. At 500 ms it varied by +79 and -19 ms. The latter
spread prevents claiming a uniform improvement after completed
gestures. Empty cancellation saved 270 and 437 ms through the next
attribution with no gap. Preparing only the menu saved 168 and
163 ms there. No UI, audio or visible latency measured.

Local .local/engine-lab/retire-slots-0pfkq9ts/summary.json SHA-256
525d893f3338880a6662ef0c5ad382e396ac63d861af4b91735ca89c70c9eb41.

## CPU repetition

The same ABBA protocol with the CPU backend completed all 56 episodes,
including all cancellation checks and exact request and response
agreement. The in-flight medians changed by the following amounts in ms.

| Order | Gap ms | Reset | Fence | First next token | Through attribution |
|---|---:|---:|---:|---:|---:|
| AB | 0 | -73 | -73 | -72 | -65 |
| BA | 0 | -76 | -76 | -51 | +63 |
| AB | 500 | -62 | 0 | +12 | +43 |
| BA | 500 | -85 | 0 | +29 | +46 |

The end of the sequence got slower in three of four cells. Keep full
public retirement on CPU. For Vulkan restrict reuse to the known live
process, unchanged public instructions and proven untouched public
slots. Reprobe even on an empty gesture and restore all on uncertainty.
These extra safeguards also remove the empty-case benchmark advantage.

Local .local/engine-lab/retire-slots-k46kctli/summary.json SHA-256
732a227aa605b687baa4f37bfa37194e7272fe990efa335a2ca202ae8a8a33c5.
