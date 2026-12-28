# First topic request in a changing transcript

This is a CPU-only experiment in **shadow mode**. There is no actuator,
catalog, execution permission, audio input, microphone or user trace.
It uses the verified [local RuModernBERT NLI checkpoint](../safety/assets.py)
and the existing Windows development dependencies. Nothing is downloaded
or installed. Training and evaluation stay in one process. It saves no
learned weights and prints only counts, numerical metrics and item IDs.

```powershell
.local\py\python.exe -I -B -X utf8 bench\spans\study.py --check
.local\py\python.exe -I -B -X utf8 bench\spans\study.py --live
```

Use `--check --before-seal` for standard-library checks without the held
file. Add `--details` to see per-episode flags or run `--live --frozen`
separately as an ablation with no encoder updates.

## Frozen design

The proposed operation is limited to the first explicit request to switch
to one existing browser tab by subject. The model sees only the current
whole text. It predicts one end offset for that initial request, or
abstention. Continued reading on the same page, a new tab, a switch by
position, a report, a revoked initial goal and an implicit source alone
are outside this experiment. A replacement goal remains for full planning.

The 136 original training utterances have hand-marked offsets. A marker
is stripped before tokenization. Literal cuts at the annotated span,
inside its final word and inside its continuation give 282 training
items including 146 positive ones. There is no phrase generator,
accepted task in training, UI input or model-generated label. Another
32 original items determine the strict threshold. Independent held text
is supplied separately only after freezing the design.

The local classification checkpoint is loaded with strict tensor checks.
Discard its NLI head. A new linear layer emits an endpoint logit per
token and a second logit for membership of the prefix. Token zero is a
learned abstention option. Minimize pointer cross-entropy plus 0.25 times
the mean membership binary cross-entropy on alphanumeric tokens. Keep
the first 20 blocks frozen. Check cached outputs plus the final two blocks
against the full encoder before the six training epochs. AdamW uses
0.002 for the head and 0.00003 for the two blocks. Seed 37051, maximum
batch 16, two CPU threads. Test calls always run the full encoder on one
exact revision. No held representations are cached.

Report both a pointer probability over 0.5 and a strict gate above the
maximum incorrect formed or final span score on calibration, with a
floor of 0.5. This can close the gate. Scores are uncalibrated. A predicted
endpoint must equal the annotated character offset with the same leading
text, including any ASR mistakes aligned by hand. A correct endpoint
cannot prove that the correct tab was identified.

The new held set uses complete and partial word cuts. `prior` and
`latest` cover all exposed browser episodes in installed synthetic
studies through 0.2.7 and 0.2.8–0.2.9 respectively. Their source digests
are pinned by the [journal](../latency/windows.py) and [later
study](../latency/reported_held.py) readers. The live intervals use only
distinct unsealed hypotheses before recorded audio end. A new ASR
version can invalidate a result before 100 ms. Time includes tokenization,
encoder and pointer readout. Recognition, load contention, queues,
independent corroboration and effect observation are outside the clock.

## Interpretation

- `wrong_live` counts episodes with **any** timely incorrect formed
  proposal. `any_wrong_unpaced` also includes late proposals. A later
  withdrawal counts as exposure even when it was unforeseeable earlier.
- A formed proposal requires a subsequent word onset visible in the
  current text. Original decoder boundary metadata is missing in these
  journals. No punctuation-only update supplies corroboration.
- `correct_pair` and `wrong_pair` require two timely projections of
  the same initial span on different growing transcripts, within eight
  updates and with no intervening prediction change. A late result
  cannot serve as a witness. These are repeated outputs of one model.
  Their errors can be correlated. An earlier proposal may lack the next
  word boundary. The current one must have it.
- `confirmed_with_clean_pair` intersects a clean match with an
  **original** full externally judged success. No measured model output
  affected the original trial. A fast candidate is still insufficient
  without an independent planning witness, fresh target evidence,
  unchanged revision, acoustic authority, scene, policy and postcondition.
