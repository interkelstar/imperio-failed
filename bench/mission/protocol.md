# Is there still a question after this visit?

Frozen before disclosure. The [earlier study](../arcs/results.md) failed
to select a safe destination or passage. Test only a potential veto on
reporting a completed task after an independently verified visit. The
model cannot change a choice, infer a new operation, supply an answer or
replace any existing check. No access to an application or audio.

Use both original fits with seed 14703, unmodified training data and
the local E5 encoder. The proposed veto is true only when **both** fits
have probability at least 0.5 for the first needs logit after sigmoid
**and each** assigns role 3 to at least one word. Use raw word roles,
without relation closure. No threshold search or recalibration. The
rule was suggested by the disclosed results and needs new examples.

An independent author has 100 new original Russian formulations, 25
per group. Each asks for exactly one change of tab. Count the veto as
correct for a requested answer or lookup, including statements without
question marks. A visit alone, including visits motivated by the user's
own intentions, should not trigger a veto. Score both the original and
a secondary transcription with case and punctuation removed. Count a
missing score as an error. Publish each group's confusion counts, median
and p95 wall times including E5. Test deterministic inference and
report normalized collisions with training. The variants are paired.

Minimum to consider a **shadow** comparison with existing model judgments
is 40/50 detected requests and at most 2/50 false alarms on each variant,
no overlap with training, complete transfer of training decisions from
Torch and p95 under 40 ms. Failure means no runtime change. Even a pass
cannot establish end-to-end improvements. In particular these requests
are conditional on a correct visit, use no ASR and have no rival source,
selection, interruption or correction during an effect.
