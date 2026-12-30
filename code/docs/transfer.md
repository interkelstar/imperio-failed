# Transfer to other Windows interfaces

## Protocol

Compare fd8dbed with a frozen candidate on paired local audio. Use eight development requests and reserve eight more until after the first optimization pass. The reserved block includes a new stock dialog and new requests for two previously tested interfaces. Repeat that block in reverse order. A subsequent follow-up speech experiment uses known cases and cannot count as a new holdout.

The test applications run in separate short-lived PowerShell processes. Studio uses WPF buttons in a random order and reveals new controls after navigation. Planner uses WinForms tabs, randomized tab order and checkboxes. The other targets are the real Windows common Font and Color dialogs hosted by disposable processes. No dialog is accepted, persisted as a document setting or connected to user files. These are four bounded interfaces, not an unrestricted desktop trial. Browser, Electron, custom graphics and large real documents remain untested here.

The first candidate and every later proposal are checked against the foreground fixture PID and the next expected label before test approval. A wrong proposal fails the trial. The application never gets the expected labels. The test checks the final page or selected tab, all visible checked items and the exact approvals. The color editor must expose an enabled control that was disabled initially. A generic delta alone is insufficient. Tasks interrupted by focus loss and correct first actions followed by failed second actions count as failures.

The clock starts at simulated press. Vosk consumes real-time 16 kHz PCM in 40 ms blocks. The action timestamp comes from the first observed UIA change. Subtract capture end and add trailing quiet time, estimated from the last 20 ms block with RMS over 100. A negative number indicates an early change. The 500 ms column counts only fully successful tasks. Medians use completed tasks and can hide failures. The harness approves immediately, so human reaction time is additional. No physical push-to-talk key or microphone was measured. English SAPI generated about 0.8 seconds of quiet at the end of several clips. Keeping it in the replay makes the target impossible for actions gated on release on those clips. Raw offsets relative to capture can be calculated from change minus end.

## Frozen comparison

[Per-trial data](transfer-samples.csv) include audio hashes, transcripts, approvals, observed states, times in milliseconds and failures. Both versions use the same PCM per request. Warm-up precedes the series. Trials share one process and failures may interrupt the model server. The first eight baseline runs preceded development. For the other eight the candidate ran before the baseline. This is a small local experiment without randomized version order or controlled background load.

| Run | Complete | Complete within 500 ms | Median first change after signal |
| --- | ---: | ---: | ---: |
| Baseline development | 5/8 | 0/8 | 1804 ms |
| Frozen development | 6/8 | 4/8 | 249 ms |
| Baseline reserved | 7/8 | 0/8 | 2591 ms |
| Frozen reserved | 6/8 | 4/8 | 439 ms |
| Frozen reserved reversed | 4/8 | 1/8 | 3395 ms |

The pooled initial comparison was 12/16 complete in each version. The median fell from 1926 to 439 ms. The candidate gained the Russian strikeout case but lost the Russian color editor case. Only the captions and high contrast task met the target in both reserved passes. In the reverse pass, three windows lost focus and the two library requests took over five seconds. The loss of focus is a cancellation condition. The frozen measurements do not identify the cause. The map request exposed a separate issue. The first change was quick but the second instruction was corrupted in recognition. The calendar request also produced a spurious negation and pending work stopped. These results rule out a stable 500 ms claim.

## Recognition experiment

The [paired raw outputs](transfer-asr.csv) use the same 16 clips, one warm-up per model, CPU int8, five threads and beam two. Lowercase Unicode word tokens, fold ё to е and sum per-utterance edit distances. This isolates final recognition without Vosk arbitration, UI automation or planning.

| Model | Language | Median decode | Exact | Word errors |
| --- | --- | ---: | ---: | ---: |
| Base | Russian | 116 ms | 3/8 | 11/31 |
| Small | Russian | 330 ms | 6/8 | 2/31 |
| Base | English | 105 ms | 8/8 | 0/42 |
| Small | English | 297 ms | 8/8 | 0/42 |

Keep Base for initial recognition. Small is optional after verified early navigation on short Russian requests. It is loaded on demand, so the first disputed follow-up also pays loading cost. An incorrect negation is never removed using this heuristic. Further evidence needs new speakers, natural corrections and room noise.


## Reproduction

Use PowerShell at the repository root with the tray app closed. Setup-Agent.ps1 installs the pinned [MiniLM encoder](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42/onnx). Use the FollowUpSpeech switch to include the [Small model](https://huggingface.co/Systran/faster-whisper-small/tree/536b0662742c02347bc0e980a01041f333bce120). The stock dialogs require English Windows labels. Test files use synthetic audio only. PCM stays under .local and new synthesis may differ. The baseline uses the archived source and the identical speech wrapper to find the original DLL. Do not interact with the foreground windows during replay.

```powershell
git archive fd8dbed src -o .local/transfer-base.zip
Expand-Archive .local/transfer-base.zip -DestinationPath .local/transfer-base -Force
$python = '.local/py/python.exe'
& $python -X utf8 src/transfer_check.py --baseline 0 1 2 3 4 5 6 7 > .local/base-a.jsonl
& $python -X utf8 src/transfer_check.py --baseline 8 9 10 11 12 13 14 15 > .local/base-b.jsonl
& $python -X utf8 src/transfer_check.py 8 9 10 11 12 13 14 15 0 1 2 3 4 5 6 7 > .local/first.jsonl
& $python -X utf8 src/transfer_check.py 15 14 13 12 11 10 9 8 > .local/repeat.jsonl
& $python -X utf8 src/transfer_report.py .local/base-a.jsonl .local/base-b.jsonl .local/first.jsonl .local/repeat.jsonl .local/comparison.csv
& $python -X utf8 src/transfer_asr.py .local/asr-comparison.csv
```

Use PowerShell 7 for UTF-8 output redirection. The script arguments select case IDs. Replays use installed models, so a new run with Small installed includes the follow-up revision. The archived numbers below and in the CSV distinguish this from the frozen run.

## Final integration run

Commit afdb605 adds optional follow-up revision. Run IDs in order 9, 13, 2, 5, 1, 7, 8, 10, 11, 12, 14, 15, 0, 3, 4, 6. Pass this JSONL as the last argument after the output path to include it in transfer_report.py. The data are labeled final. The reserved block had already been inspected at this point.

| Version | Complete | Complete within 500 ms | Exact final text | Median first change on completed tasks |
| --- | ---: | ---: | ---: | ---: |
| fd8dbed | 12/16 | 0/16 | 11/16 | 1926 ms |
| afdb605 | 13/16 | 8/16 | 12/16 | 467 ms |

Restricting the comparison to the same eleven tasks completed by both versions, median latency dropped from 1820 to 467 ms. Nine of these eleven had exact final text in each version. Seven met 500 ms on the final version and none on baseline.

Five of the eight fast actions preceded estimated speech end. The first change is not the completion time. The map request reached its page 255 ms before estimated speech end and subsequently enabled Satellite view. The optional Small pass ran on this case. Final recognition took 1685 ms after capture including first load and the full sequence took 5317 ms after capture. The calendar negation still cancelled the request. The final version gained cases 7 and 9 over baseline but lost case 8. The aggregate increase cannot demonstrate unchanged reliability on individual tasks.

In both failed focus checks (2 and 8), a subsequent foreground PID sample belonged to the fixture. The test did not establish whether the same window had regained focus or another window was active. The action may already have reached the application. Neither task was credited or retried. The immediately following tasks took 5343 and 5603 ms after estimated speech end, with final speech available 203 and 171 ms after capture. Instrument the UIA provider and model lease separately before attributing these stalls. No foreground checks were relaxed.

Additional regressions passed on the disposable Qt target. Three semantic goals, the stale-state and cancellation checks and all ten trials of speed_check.py 2 --prime --matrix passed. The two main Qt requests took 106 and 81 ms after estimated speech end. One alternate theme request took 2285 ms. The two trials with simulated 300 ms reaction time took 415 and 398 ms.
