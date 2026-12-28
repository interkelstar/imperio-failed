# Desktop speech recognition experiment

The [comparison](../bench/speech/compare.py) evaluates GigaAM v4 recognition separately from the desktop controller. It does not import the actuator, open a window, activate a microphone or change the runtime. Only fixed synthetic speech is accepted.

## Reproduction

Run on native Windows with the local development dependencies, Piper voice and GigaAM v4 assets. Keep other model workers closed for timing comparisons.

```powershell
.local\py\python.exe -B -X utf8 -u bench\speech\compare.py
```

Piper synthesizes 16 new two-part Russian requests in a separate process with ONNX Runtime seed 9157. The fixtures cover continuations, changes of mind, potentially merged words and English terms. Each group uses inserted gaps of 0, 100, 200 and 300 ms. The two parts are resampled to mono 16 kHz, trimmed at the first and last 10 ms blocks above RMS 100 and joined. Only the last packet is padded to 40 ms. A zero inserted gap joins two independently synthesized fragments and does not establish natural uninterrupted prosody. Audio stays in memory. The script prints input digests, synthetic transcripts and timings to standard output.

## Paths

- The normal streaming path uses the 320 ms future context and the punctuated e2e head alone.
- The dual streaming path applies both e2e and raw RNN-T heads to each shared encoder result. The order of the two streaming trials alternates across utterances.
- The full-context path converts the entire identical waveform to a tensor and calls the already loaded model with no stream state and `future_context_ms=None`. In the local dual-mode Zapformer implementation the default chunk is -1, with unrestricted attention. The two heads decode this new encoder result separately. Streaming state is not reusable for this bidirectional pass. The program loads one set of model weights in all.

The script uses the same [local model loader](../src/next_giga.py) as the product, four CPU threads and a warm-up for each path. The Python socket audit hook rejects outbound lookups and connections in both processes. This is a local benchmark safeguard, without a network trace of native dependencies.

## Metrics

Word error rate (WER) and character error rate (CER) use aggregate edit distance against the text supplied to Piper. Scoring case-folds, equates Russian ё with е and separates words at punctuation. CER excludes spaces. Latin terms receive no phonetic aliases. A phrase match requires the entire normalized utterance, a join match requires the last two words of the first part and first two of the continuation together, and a tail match requires the final three words.

The script feeds the same packets without sleeping and projects completion times onto a virtual 40 ms input clock. Pending decode time carries over to subsequent packets. An early first part requires an exact normalized prefix and a word boundary before the acoustic end of the second part. Continuation timing counts the first two correctly recognized words of the new part with an observed boundary. Results exclude pipe transport, capture scheduling, endpoint detection, UI observation, planning and actuation. They cannot establish real-time product latency or a safe action threshold.

## Results on 28 December 2026

The 16 clips contained 157 words and 61.74 s of synthetic speech with inserted pauses. Durations ranged from 2.91 to 4.55 s. The SHA-256 of their ordered concatenated hexadecimal input hashes was `f0d26367d87c12d2c7d5fac5369c3941c74706971b6753214990e130da9cf545`. On the Ryzen AI 7 445 laptop, synthesis took 3.40 s, the single CPU model load took 8.69 s and the trials took 42.28 s. Peak process working set was 1,704 MiB.

| Recognition | Word edits | WER | CER | Exact phrases | Exact joins | Exact tails | Matches streaming e2e |
|---|---:|---:|---:|---:|---:|---:|---:|
| Stream e2e | 8 | 5.10% | 2.08% | 10/16 | 12/16 | 16/16 | 16/16 |
| Dual stream e2e | 8 | 5.10% | 2.08% | 10/16 | 12/16 | 16/16 | 16/16 |
| Dual stream raw | 8 | 5.10% | 2.34% | 10/16 | 12/16 | 16/16 | 14/16 |
| Full e2e | 8 | 5.10% | 2.08% | 10/16 | 12/16 | 16/16 | 13/16 |
| Full raw | 6 | 3.82% | 1.82% | 11/16 | 12/16 | 16/16 | 12/16 |

| Path | Compute per utterance, median | Compute / audio | Largest packet call | Median flush | Median projected delay after speech | Maximum projected delay |
|---|---:|---:|---:|---:|---:|---:|
| Stream e2e | 1,165.8 ms | 0.303 | 157.7 ms | 89.6 ms | 107.5 ms | 217.6 ms |
| Dual stream | 1,218.7 ms | 0.308 | 214.9 ms | 93.9 ms | 111.3 ms | 197.7 ms |
| Full pass with both heads, following stream e2e | 267.4 ms additional | 0.072 additional | — | — | 387.4 ms | 551.7 ms |

The median full encoder time was 225.2 ms. Adding just the measured e2e head gave 247.9 ms and adding just the raw head gave about 245 ms. These are component sums from one forward pass with two successive decodes. Both heads together reached 440.1 ms in the slowest full pass. That work could delay a replacement gesture on a shared worker.

The first part appeared verbatim with a boundary during the second part on 11 of 16 clips for all streaming paths. Median projected delays from the end of the first part were 840.1 ms for e2e alone, 844.3 ms for dual e2e and 865.4 ms for dual raw. The first two continuation words became available before speech ended on 14 of 16 clips. Their median delay from the start of the second part was 1,289.2 ms for e2e alone and 1,294.4 ms with both decoders. This interval includes speaking those two words. These numbers measure recognition readiness only.

All four corrections preserved the revised ending in streaming recognition. All paths kept GitHub, USB, Wi-Fi and Bluetooth. All missed PowerPoint. In one navigation example, both streaming heads introduced a negation into the first word. Only full raw recovered the intended positive request. Full decoding repaired a preposition on a travel topic and dropped another before GitHub. Each gap group uses different words, so differences between groups cannot isolate the effect of silence.

**Recommendation.** Keep e2e for immediate revisions. The second streaming head was relatively cheap, but its errors were strongly correlated with e2e. Agreement cannot independently establish intent or override a veto. The small exact-match gain on full raw came at a substantial delay. A future study could use a bounded, revocable full pass as an additional reason to abstain on uncertain short requests. It must not grant an effect or delay a new capture. No product behavior changed in this trial.
