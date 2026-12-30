# Demand reading of the Gemma per-layer table

The signed b13219 executable's isolated offline serve help lists
`--lazy-mode on` for row-level reads of selected tensors. Automatic
mode has a 4 GiB threshold. The 2,205 MiB per-layer table in this
model falls below it. The prior [table experiment](../engine/memory.md)
failed before readiness with a CPU tensor override. Do not retry
that override or infer a saving from configuration alone.

Use the same installed 0.2.33 as [finite](../finite/protocol.md),
same 60 scenes and strict output comparison. Change **only** the
worker's lazy loading argument. The new 5,120 MiB hard child
Job limit is below the earlier 6,740 MiB measured peak. Reserve
3,072 MiB available RAM and 2,048 MiB system commit continuously
with an extra 384 MiB of each at launch, and the same deadline,
endpoint, process and cleanup checks as the original test. Do not
change any original run or combine incomplete logs as a success.
If the new cap cannot be met, stop. The model uses the original
four installed read-only shards. No UI, PCM or action in this test.

Use a smoke pair before a complete trial. Compare the standard
decodes with the completed pairs from the interrupted run as a
limited additional check on changing the loading method. Check
physical slot, prompt, decision, full tokens, duration, cleanup
and memory. Any structural mismatch needs investigation before
adoption. A 60-pair success is not a full verification of loading
equivalence. Test additional independent tasks and exercise the
installed worker after integration. Check resource costs with
ASR and retrieval present before judging the total benefit.
