# Repeated UI latency and speech veto checks

17 December 2026, local Windows machine. Runtime b7cae73. See [the original transfer study](transfer.md) for the UI providers and [the focus investigation](stability.md) for interruption behavior.

## Measurement

Each pass starts a fresh Imperio process and primes the usual local model pool. Whisper Small still loads on demand. The test replays the same cached Russian Piper and English SAPI audio at wall speed. SHA-256, phrase, language, application and expected labels are checked against the earlier transfer data. These are now regression cases, no longer unseen inputs. Each trial uses a new disposable WPF, WinForms or Windows dialog process. Only this test harness clicks exact expected approval labels automatically. A human needs additional review time.

The primary clock starts at the end of the last 20 ms PCM block above RMS 100. It ends on the first observed UI Automation change. Negative offsets mean the change happened while speech was still playing. A fast score also requires successful completion of the entire command, exact approvals and the expected final UI checks. For generic controls, a UIA delta alone cannot guarantee success outside the fixtures. This benchmark excludes microphone hardware, physical key events and user reaction time. Synthetic input may contain long trailing silence. The release clock starts when simulated capture ends, including that silence. No silence was trimmed in the main series.

[Full samples](latency-samples.csv) contain times in milliseconds from simulated press, plus derived offsets. `offer_after_signal` measures when the first proposal was visible. `offer_to_change` includes the scripted click, revalidation, dispatch and observation. `after_capture` measures first change relative to release. `finish_after_signal` includes remaining planning and subsequent actions. Medians and nearest-rank p95 use completed cases. All attempts count in success rates. Exact speech ignores case, punctuation and the Russian yo/e distinction.

## Runs

| Run | Complete / 16 | Within 500 ms / 16 | Median ms | Max ms | Exact final / 16 |
|---|---:|---:|---:|---:|---:|
| 0, prior runtime | 15 | 9 | 459 | 2104 | 13 |
| 1, initial changes | 16 | 10 | 440 | 2096 | 14 |
| 2, reversed | 15 | 11 | 426 | 1963 | 13 |
| 3, independent noun review | 16 | 11 | 448.5 | 1988 | 14 |
| 4, reversed | 16 | 9 | 458 | 2555 | 14 |
| 5, final forward | 16 | 9 | 449 | 2297 | 14 |
| 6, final reverse | 16 | 11 | 367 | 2683 | 14 |

The baseline included some concurrent translation experiments, so its timing is indicative. The two misses in runs 0 and 2 were both the calendar request. In run 2, the review path depended on the first approval arriving before decoding. Runs 3 and 4 removed this dependency, added veto preservation and cached UIA state. The final change requires the original Whisper beam result for split-word evidence even if a greedy decode agreed with Vosk. Runs 5 and 6 use this stricter version in ascending and descending order. Comparisons across builds combine several changes and scheduling variation.

Final pair combined — 32/32 successful, 20/32 within 500 ms of the signal, 28/32 within 500 ms of release. Median first effect 430 ms, p95 2297 ms, maximum 2683 ms. Twelve changes preceded the end of speech. Nine cases met the primary target twice (0, 4, 5, 6, 9, 10, 11, 12, 14). Full task completion took a median 3211.5 ms from signal end. Exact final text was 28/32. The two repeated discrepancies were the Russian strikeout inflection and the Russian color editor. No lost focus in this pair. Two repetitions on cached voices cannot establish general reliability.

## What exceeded 500 ms

All numbers in milliseconds. The columns give forward / reverse values for the same PCM. The first two timing columns sum to the verified effect.

| Case | Signal to offer | Offer to effect | Signal to effect | Capture end to effect |
|---|---:|---:|---:|---:|
| 1 Calendar and week numbers | 2131 / −494 | 166 / 128 | 2297 / −366 | 2120 / −543 |
| 2 Underline | 1084 / 1052 | 247 / 211 | 1331 / 1263 | 521 / 453 |
| 3 History | 454 / 417 | 100 / 81 | 554 / 498 | 344 / 288 |
| 7 Strikeout | 575 / 566 | 206 / 227 | 781 / 793 | 476 / 488 |
| 8 Color editor EN | 332 / 353 | 188 / 189 | 520 / 542 | −255 / −233 |
| 13 Color editor RU | 1899 / 2505 | 176 / 178 | 2075 / 2683 | 1968 / 2576 |
| 15 Notes RU | 561 / 583 | 116 / 111 | 677 / 694 | 459 / 476 |

- In the forward pass, Calendar waited for full speech review. Capture end to final text was 1877 ms with the first Small use. In reverse it was 632 ms and approved navigation had already happened. The timer includes model loading, decoding and arbitration. It does not isolate their individual costs.
- The Russian color request was decoded as “Открои редактор, святов.” The direct verb match fails and the agent uses model inference. Final text to proposal consumed 1596 / 2198 ms including lookup and snapshot checks. The English label matcher can propose a button before release, but verification still takes about 190 ms.
- The two font clips have 810 / 305 ms trailing silence respectively. Checkboxes wait for the full recording. In a separate [release experiment](release-samples.csv), retaining 80 ms after the last above-threshold block gave 627 and 557 ms for Underline, 570 and 579 ms for Strikeout. All four passed, none met 500 ms. Shortening silence changes ASR output and is excluded from the paired series. Physical release behavior remains unmeasured.
- The Russian Notes clip includes 218 ms trailing silence and another 294 / 323 ms to final text. History is near the boundary and varies across runs.

## Decoder comparison

[Offline sweep](decoder-samples.csv) on the same 16 requests and eight vetoes. One warmed decode per clip and configuration, excluding initialization, capture, Vosk, UI and planning. The median spans all 24 clips. Exact text counts use the 16 affirmative requests. The veto count checks for a withdrawal token anywhere, which does not establish semantic accuracy.

| Whisper CPU int8 | Beam | Median ms | Exact / 16 | Veto token / 8 |
|---|---:|---:|---:|---:|
| Base | 1 | 95.5 | 11 | 8 |
| Base | 2 | 97 | 11 | 8 |
| Base | 4 | 104.5 | 11 | 8 |
| Small | 1 | 275 | 14 | 8 |
| Small | 2 | 277.5 | 14 | 8 |

Every configuration transcribed the final word of the Russian color request as “святов”. Small improved several other requests, but its extra cost and the remaining recognition error argue for keeping selective review. A future benchmark should separately time the model queue, prompt processing and generation before changing the fallback. No automatic toggle or weaker approval policy was introduced.

## Negation

Vosk split the final Russian noun in “номера недель” into “номера не дел”. Base also heard the split, while Small returned the joined spelling without a final soft sign. The [review rules](architecture.md) check the independent beam output, streaming tokens, dictionary and Small before proposing a correction. The change is independent of whether the navigation gate has appeared. There is no calendar or application vocabulary in the runtime. Only a separate named approval can authorize each change. For “Включи зачёркивание”, the stream can end with a stray particle. When only Vosk hears a trailing “не”, the overlay warns about the conflict rather than treating the request as certain.

[Two veto passes](negation-samples.csv) used the same eight Russian and English phrases, including a leading prohibition, negated follow-ups and late withdrawal. The first preceded the timing fix and the second used the final runtime. Both passed 8/8. Seven commands per pass stopped without a change. In both late English cancellations the previously approved Playback page remained visible, and Shuffle stayed off. No test allowed a prohibited toggle or a disputed word override. These cases do not bound error rates on natural speech. Esc remains the independent cancellation mechanism.

## Reproduction

Close Imperio, keep an interactive desktop available and leave the temporary test windows alone. Use the repository root in PowerShell with the installed speech fixtures and `Setup-Agent.ps1 -FollowUpSpeech` assets. Cached PCM is local and ignored by Git. Regenerated clips may have different hashes. Use a fresh output directory to avoid replacing historical measurements.

```powershell
$py = '.local/py/python.exe'
& $py -X utf8 src/transfer_check.py | Set-Content -Encoding utf8 -Path .local/a.jsonl
& $py -X utf8 src/transfer_check.py (15..0) | Set-Content -Encoding utf8 -Path .local/b.jsonl
& $py -X utf8 src/negation_check.py | Set-Content -Encoding utf8 -Path .local/negative.jsonl
& $py -X utf8 src/release_check.py | Set-Content -Encoding utf8 -Path .local/short.jsonl
& $py -X utf8 src/latency_report.py .local .local/a.jsonl .local/b.jsonl --veto .local/negative.jsonl --release .local/short.jsonl
& $py -X utf8 src/safety_check.py
& $py -X utf8 src/pool_check.py
& $py -X utf8 src/decoder_sweep.py
```
