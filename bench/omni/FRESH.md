# CPU pairs on new speech

[fresh.py](fresh.py) at 2c8fac8 reuses the [hybrid](HYBRID.md) speech
head, training set, fixed thresholds, title index and eight-publication
pair rule. It has no input path, no D1 dependency and no planner. Only
[current_tab.py](current_tab.py) can compare overlap with a real concurrent
Gemma witness on these samples. CPU-only counts describe candidates.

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
