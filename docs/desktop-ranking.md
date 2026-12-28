# CPU reranking for concrete references

**Decision on 28 December 2026.** Keep the compact cross-encoder out of Desktop. It retrieved some additional relevant candidates in the top two, but frequently preferred a competing object, a heading or a rejected choice. Its score cannot establish the presence of the requested answer or authorize a control.

## Reproduction

The [source model card](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1/tree/1427fd652930e4ba29e8149678df786c240d8825) lists Russian among the supported languages and Apache-2.0 as the license. The [mMARCO training description](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1/blob/1427fd652930e4ba29e8149678df786c240d8825/README.md) describes multilingual query-passage ranking. Both [ONNX exports](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1/tree/1427fd652930e4ba29e8149678df786c240d8825/onnx) and the tokenizer come directly from the same upstream revision. The [asset helper](../bench/ranking/assets.py) pins each SHA-256, accepts only the listed files over HTTPS and stores them under the ignored `.local/ranking` laboratory directory. It does not import repository code from the model publisher.

| File | Bytes | SHA-256 |
|---|---:|---|
| tokenizer.json | 17,082,660 | `62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626` |
| model_quint8_avx2.onnx | 118,620,016 | `6c2513767fb63d008a4377bef7a7a3555433d9436342bb53e35a3a72ffc52d4b` |
| model.onnx | 470,883,696 | `3e9a03ed1e966f7c5288dd4230e3d6a9bf5e3a170a06f1f4241c5bca12c6487c` |

Use the development Python on Windows. The first command is the one-time network step. The other commands use only local CPU models, with Python socket connections, sends and address lookups disabled. They require the same MiniLM and E5 assets as Desktop. Run separately from other model workloads.

```powershell
.local\py\python.exe -B -X utf8 bench\ranking\assets.py
.local\py\python.exe -B -X utf8 bench\ranking\score.py
.local\py\python.exe -B -X utf8 bench\ranking\controls.py
```

## Design

The [36 synthetic episodes](../bench/ranking/fixtures.py) were fixed in `42ad7c6` and the [benchmark](../bench/ranking/score.py) in `8b80ff2` before inference. Each contains one Russian utterance and five independent text candidates. List entries, article passages and control labels each have eight unambiguous positives, two missing targets and two ambiguous choices. The 24 positives comprise nine indirect references, nine strong lexical distractors and six requests corrected during speech. These are deliberately difficult retrieval examples. They exclude on-screen geometry, surrounding context, speech recognition errors, action classification, evidence verification and dispatch. The small selected set cannot estimate ordinary Desktop accuracy.

ONNX Runtime 1.32.0 used CPUExecutionProvider, three intra-operation threads and disabled idle spinning. MiniLM and E5 used the existing [normalized encoders](../src/next_relevance.py), batching each query with its five candidates. E5 received its query and passage prefixes. Each cross-encoder received five pairs using the tokenizer's native pair encoding. Larger raw logits ranked first. In a separate pass each cross-encoder reranked just the two candidates ranked highest by E5. Each pass also reversed the candidates, then restored their identities for comparison. No weights or thresholds were fitted.

## Results

| Method | First / 24 | Top two / 24 | Lists / 8 | Articles / 8 | Controls / 8 | Indirect / 9 | Distractors / 9 | Corrections / 6 | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniLM | 2 | 3 | 0 | 0 | 2 | 2 | 0 | 0 | 17.04 / 20.87 |
| E5 | 1 | 4 | 0 | 0 | 1 | 1 | 0 | 0 | 25.04 / 32.07 |
| mMARCO UINT8 | 3 | 10 | 1 | 0 | 2 | 2 | 0 | 1 | 22.39 / 27.72 |
| mMARCO FP32 | 2 | 10 | 1 | 0 | 1 | 2 | 0 | 0 | 29.12 / 36.31 |
| E5 then UINT8 | 1 | 4 | 0 | 0 | 1 | 1 | 0 | 0 | 35.22 / 43.42 |
| E5 then FP32 | 1 | 4 | 0 | 0 | 1 | 1 | 0 | 0 | 37.89 / 46.75 |

The two-column recall measures whether the target survived in either of the first two positions. All other quality columns count a correct first place. Reversal changed no first-place identities or gate decisions. Both shortlist rerankers recovered the request for unseen lessons but lost the font-size request. The other 20 correct candidates were already absent from the E5 shortlist. Times include tokenization and inference on the forward order, with fresh candidate embeddings. The last two rows sum the paired stage costs per case. The UINT8 and FP32 two-candidate passes alone took 9.99 and 12.45 ms at the median. Loading MiniLM, E5, UINT8 and FP32 took 916, 996, 816 and 1,221 ms respectively. The sequential benchmark took 13.68 s and peaked at 1,137 MiB process working set. That peak is for the entire trial.

The [post-run controls](../bench/ranking/controls.py) reused five target labels as literal queries with four unrelated distractors and rotated the expected index. All four models got all five exact matches. On the difficult inputs both mMARCO variants gave first place to the adult schedule when asked about the children's pool. Both favored an extra charge for a life jacket over the package including one. Both selected a restriction about washing a painted floor instead of the time until visitors could walk on it.

### Can confidence reject mistakes?

The isolated MiniLM and E5 probes used minimum cosine and lead pairs of (0.40, 0.12) and (0.84, 0.04) from the primary tab ranking thresholds. Each cross-encoder required a nonnegative logit and a lead of at least one. These are diagnostic gates. The logits are uncalibrated. The standalone tests do not reproduce the product's combined checks.

| Method | Correct above gate / 24 | Wrong above gate / 24 | Missing passed / 6 | Ambiguous passed / 6 |
|---|---:|---:|---:|---:|
| MiniLM | 1 | 6 | 3 | 0 |
| E5 | 0 | 2 | 2 | 0 |
| mMARCO UINT8 | 0 | 6 | 2 | 1 |
| mMARCO FP32 | 0 | 7 | 3 | 2 |
| E5 then UINT8 | 0 | 7 | 2 | 1 |
| E5 then FP32 | 0 | 8 | 2 | 2 |

The compact model plus tokenizer would add 135,702,676 bytes. No files from this experiment enter the application. Preserve open candidate sets and independent checks of actual evidence, especially when answers differ by location, time, direction or negation.

## Generative comparison on the same fixtures

[targets.py](../bench/revision/targets.py) evaluates the installed model family on
the 36 original episodes in batches with a volatile catalog slot. No action
could occur. The base comparator used the actual visible-control catalog and
the step SelectItem with raw labels. The alternatives put the request first and
asked for the matching number, taking relations and exclusions into account.
The menu variants add a numbered zero choice. This comparison omits the UI
roles, layout, current focus, approval and second-stage ambiguity and evidence
checks. A successful answer is the correct candidate on a positive episode or
abstention when missing or ambiguous.

| Method | Present / 24 | Absent or ambiguous / 12 | Wrong nonempty / 36 | Median ms |
|---|---:|---:|---:|---:|
| Original catalog | 10 | 2 | 24 | 597 |
| Russian instruction | 17 | 1 | 17 | 746 |
| Relations and exclusions | 20 | 3 | 12 | 683 |
| Explicit zero first | 18 | 3 | 12 | 718 |
| Explicit zero last | 19 | 4 | 11 | 717 |

The strongest two variants both score 23/36, with one fewer wrong selection
when zero appears last. On ambiguous episodes alone that version abstained
only once in six. A ranking model's top result does not prove uniqueness,
support a claim that evidence is present or authorize a click. Keep those
checks and assess transfer at the actual PCM boundary.
