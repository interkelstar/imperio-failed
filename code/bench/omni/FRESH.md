# CPU pairs on new speech

[fresh.py](fresh.py) at 2c8fac8 reuses the [hybrid](HYBRID.md) speech
head, training set, fixed thresholds, title index and eight-publication
pair rule. It has no input path, no D1 dependency and no planner. Only
[current_tab.py](current_tab.py) can compare overlap with a real concurrent
Gemma witness on these samples. CPU-only counts describe candidates.

## Result on 28 December 2026

Keep the CPU pair in diagnostics. On the new strips it found the
requested destination before speech ended in **3 of 20** requests.
All three were direct visits. It missed every corrected destination.
Without titles the same intent test produced false matches on 18 of
48 one-take controls. Fast checks alone did not establish reliable
evidence for a live operation.

### New tab strips

The method was fixed at 2c8fac8 before disclosure of the 48 cases at
90b73e8. The first run logged all clips and then failed in the summary
because the record lacked `repair_onset`. The reporting fix at e970c68
marks this unknown boundary as absent. The repeat matched every original
clip ID, target, PCM SHA-256, guarded pair count and destination, and
sealed result. There were 580 live publications versus 583 originally
as n27, n32 and n42 each had one fewer before speech end. The table
uses only the complete repeat.

| Live rule | Correct visit / 12 | Correct replacement / 8 | Wrong destination / 20 | False switch / 28 | First remaining speech, median | First usable window, median |
|---|---:|---:|---:|---:|---:|---:|
| Single revision | 4 | 0 | 0 | 2 | 704.32 ms | 142.88 ms |
| Two revisions | 3 | 0 | 0 | 0 | 352.32 ms | 132.84 ms |
| Two with vetoes | 3 | 0 | 0 | 0 | 352.32 ms | 132.84 ms |
| Strict pair with vetoes | 0 | 0 | 0 | 0 | — | — |

Both false single-revision proposals were on withdrawals (n22, n45).
The guarded pair had five windows across n10, n23 and n36. Their first
windows lasted 352.32, 132.84 and 86.73 ms respectively. Only n10 and
n23 also had the right destination on the final transcript. Across the
whole set, that separate single-view final check found 2/20 destinations
and falsely proposed three switches (n22 withdrawn, n05 and n46 other
tasks). The strict final check found 1/20 with no false switch. These
final checks use neither live pair requirements nor the live vetoes.

### Intent without a tab strip

The two renditions share all 72 texts. Count them separately. Only the
split audio has independent internal boundaries. Each column counts
trials with at least one match, including any risk before a later recovery.

| Rendition and rule | Stable hit / 12 | Within 300 ms / 12 | False match / 48 | Any on withdrawals / 5 | Any on replacements / 7 |
|---|---:|---:|---:|---:|---:|
| Split, single revision | 10 | 2 | 24 | 3 | 6 |
| Split, pair | 10 | 1 | 21 | 3 | 3 |
| Split, guarded pair | 5 | 1 | 10 | 0 | 3 |
| One take, single revision | 11 | — | 26 | 3 | 6 |
| One take, pair | 7 | — | 20 | 2 | 4 |
| One take, guarded pair | 4 | — | 18 | 0 | 4 |

The strict guarded pair produced no live window in either rendition.
The split single-revision check fired prematurely on three stable clips.
Neither split pair variant fired before the annotated first part ended
on a stable request. For the five guarded hits the median wait after
that part was 1,127.03 ms. The sole hit within 300 ms occurred 53.35 ms
into a 300 ms gap. At gaps of 0, 100, 200 and 300 ms the guarded pair
found 2, 0, 0 and 3 of three stable requests per gap. The two gapless
hits took 896.80 and 1,127.03 ms. Different requests occupied each
small group, so the gap cannot be isolated as the cause.

The guarded pair's split and one-take false counts were respectively
4 and 10 on other actions, 2 and 5 on local tasks, 1 and 1 on mentions,
and 3 and 2 on ambiguous speech. All three split replacement matches
included a window at least 320 ms into the correction. Intent alone
cannot identify which topic was chosen. The unguarded pair still matched
three split withdrawals at least 320 ms after the second clause began.
The separate balanced final check matched three withdrawals in each
rendition and 23/48 split and 24/48 one-take negatives.

### Measured cost and projected availability

| Run | Timely publications | CPU check median / p95 | Peak projected packet queue age | Wall time |
|---|---:|---:|---:|---:|
| New strips, repeat | 577/580 | 15.09 / 19.50 ms | 68.06 ms | 82.24 s |
| Split, intent only | 1,274/1,276 | 5.39 / 7.03 ms | 40.48 ms | 128.46 s |
| One take, intent only | 1,237/1,239 | 5.42 / 7.20 ms | 123.73 ms | 122.78 s |

New strips took 22.98 ms median to index. The median publication on
these strips lived 161.41 ms. A timely check can still reject the
request or choose incorrectly. No application effects were attempted.

Local logs in `.local/d1-audio` and SHA-256 of their original bytes

| File | SHA-256 |
|---|---|
| fresh-named.txt | `4C9225DC62BEE57C03781164957FD77725DEEE7AB65826D8ADD5BC9A977ECB42` |
| fresh-named-repeat.txt | `10A36AE94F59B45450050D4BE7B96F30AC33622D981FBD5CDF25FB7AFA6ED822` |
| fresh-held.txt | `22E4C32D172961DFC7C3E964201A75530E00F73A5B93FA4767B7FE800F3DBAE2` |
| fresh-single.txt | `2EB3074A2586C75B4FC0650AFEB3040176FB85E4A4634C5D869A5BE14FDFE952` |

## Reproduce

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\omni\fresh.py
& .\.local\py\python.exe -I -B -X utf8 bench\omni\fresh.py --measure named
& .\.local\py\python.exe -I -B -X utf8 bench\omni\fresh.py --measure held
& .\.local\py\python.exe -I -B -X utf8 bench\omni\fresh.py --measure single
```

The default self-check needs no models. Each measured run uses an
isolated Piper process for synthetic data and a fresh desktop speech
worker for GigaAM v4 E2E INT8 with 160 ms right context. Simulate serial
ASR and CPU verification lanes using measured service times. Include IPC
and queue debt on the 40 ms packet clock. The last partial packet gets
zero padding. No decision at or after the original voiced end counts as
live. The terminal comparison uses the worker's final right context and
reconciliation separately. It does not repair earlier wrong windows.
Abort on projected queue age above 850 ms. No pacing, concurrent resource
contention, foreground observations or effect cost enter this replay.

The 48 **named** cases use independent, previously fixed strips and one
call to Piper per whole request (seed 9043, default voice settings).
For each trial score any wrong destination, including a superseded target
on a repair or any switch on a withdrawal. The precise spoken correction
onset is unknown. A trial with at least one right and no wrong window
counts once. Abstention on missing, competing or unrelated requests is
necessary. The operating point is `pair_guarded`. The unguarded single,
unguarded pair and strict guarded pair are controls.

The 72 **held** cases are the [acoustic study](../acoustic/README.md)
split renditions with known first-clause end and second-clause onset,
including gaps of 0–300 ms. **Single** re-renders the same labels as one
utterance without internal timestamps. Neither dataset specifies browser
tabs. The benchmark supplies no invented names and scores only explicit
topic-switch intent. On 12 stable requests, count premature windows and
measure first matches starting after the annotated first part. Count
any positive window on the 48 unrelated, local, reported or unclear
controls. Among 12 later repairs, five cancel and seven change the
topic. A replacement can still request the same tool. Report them
separately before and after the second clause starts. A match before
withdrawal is a future exposure, not proof of an error on audible speech.
