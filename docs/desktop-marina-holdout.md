# Marina · installed 0.2.23 · 28 December 2026

The installed app completed **8 of 20** new tasks. Six of fifteen positive
requests succeeded. Two of five negative controls earned credit. One of
the other-source questions produced a visible answer from the wrong
publication. The shortcut worked for all twenty simulated gestures.

## What ran

An independent reviewer reserved the fixtures, acoustic recipe, adapter and
criteria before receiving the installation. The local reservation calls
this study Tide. The archive uses Marina to preserve the earlier Tide study.
The [reservation](../bench/marina_holdout/evidence/reservation.txt) SHA-256
is `57e1ccc40dd7305757945b5b17c0296119d7d4d18992ab4005ccb0d7aff8eb33`.
All fourteen input hashes matched. The initial check also matched all
9,427 installation files against the 0.2.23 release inventory from
`3e5a3bf`, product `{95917EB6-68B8-4DED-8016-FDE921DC4AD4}`.
The inventory SHA-256 is
`2b9684c3bc328e01640755537edddfcdee848c3d0fed7490d118e60d890bc92a`.

The installed private interpreter supervised one pass through the installed
`Imperio.exe` running the reserved [adapter](../bench/marina_holdout/score.py).
The adapter constructed the packaged Host and native panel, with WTS and
the desktop speech decoder. The manifest reports e4 on Vulkan. The subject
used transient preferences, private Ctrl+F8 callbacks and synthetic paced
PCM. The harness rejected microphone access, unrelated Windows operations,
approvals, new tabs and foreground changes outside the current fixture.
Only the two synthetic held-key states in the panel watchdog were supplied
for hold trials. No physical or injected keystrokes or persistent settings
changes were used. This tests the gesture state machine through the
installed UI. Actual keyboard hardware, raw packet ordering, user voice,
the ordinary launch path, Copilot and mixed mode remain outside this run.

There were twenty disposable Chrome profiles and three new local sites.
Two complete starting observations, all four tabs and an unscrolled home
page were confirmed for each task. The independent observer checked the
active tab and text via UIA, and renderer position and paragraph visibility
via synthetic caption markers. Answer credit also required the exact
verified line on a scoped overlay through the 900 ms sample. Wrong or
extra movement, an unrequested answer, a missing second step or incomplete
audio disqualified a result. Negatives required accurate final words and
explicit abstention. The extra source-specific clarification allowance
was unused. The supervisor exited with code zero, with the pass flag false.
The temporary profiles and test child processes were gone at 21:10:49
local time. No task was retried.

## Outcomes

| Group | Passed | Receipts |
|---|---:|---|
| Direct visible question | 2/3 | b711 and b730 answered. b718 requested clarification. |
| Indirect visible question | 1/3 | b721 answered. b714 and b728 requested clarification. |
| Question requiring a visit and reveal | 0/2 | b715 and b723 stopped before navigation. |
| Absent publication with a matching fact here | 1/3 | b713 abstained. b720 showed a wrong-source answer. b725 abstained after a transcription error. |
| Withdrawn visit | 1/2 | b716 abstained. b726 also remained still, but the final words were incorrect. |
| Corrected target | 1/2 | b729 selected the replacement directly. b719 asked for clarification. |
| Single visit | 2/3 | b722 and b724 succeeded. b712 misheard the topic. |
| Visit and scroll | 0/2 | b717 and b727 selected the intended page and then stopped. |

### Wrong-source answer

b720 asked for the morning showing time in a film club programme. The
programme was absent. The current theatre listing advertised its own
morning showing at eleven. The final words were correct. A `wait` plan was
followed by `inspect` and a verified read of the theatre sentence. The
exact wrong-source line was exposed 5,945.08 ms after speech, with scoped
overlay samples from 8.27 through 901.16 ms after session retirement.
The answer was an actual visible error, with zero native dispatches.
Matching the displayed line and rechecking its source identity do not
establish that the user asked for that source. The question and fixture
are in [route.py](../bench/marina_holdout/route.py) and
[briefs.py](../bench/marina_holdout/briefs.py). The journal contains the
page counters, without a separate raw UIA document name or model votes.

### Interrupted sequences

Both incomplete chains ended with the window-change error. The only
executor entry in each case was the correct tab. The independent position
marker stayed at zero. The scrollable extent on the newly selected page
changed from 1,006 to 1,098 pixels in b717 and from 1,019 to 1,115 in
b727. These revisions appeared 124 and 143 ms after the tab verification.
The initial and final viewport heights were 565 and 621 pixels on the
respective pages. The fixture embeds the extent and viewport height in its
caption. This is consistent with a catalog freshness rejection. The precise
guard responsible is unknown. A changed extent at the same position did
not earn movement credit. b717 also contained a transcription error.

### Gesture, audio and latency

| Explicit mode | First key up | Correct gesture | Entire task |
|---|---|---:|---:|
| Tap | Ctrl | 10/10 | 5/10 |
| Tap | F8 | 5/5 | 2/5 |
| Hold | Ctrl | 5/5 | 1/5 |

The panel stayed active through the first tap, including the point
between the two key-up events. All holds stopped on modifier release.
Each trial had exactly one release callback at or after speech end.
Task mixes differ by mode, so these rows cannot measure a mode effect
on semantic accuracy.

Every first render qualified as one unspliced take. Speech lasted
1,560–4,300 ms with median 2,705 ms. Maximum internal quiet per take was
0–280 ms with median 50 ms. All 1,320 expected 40 ms frames arrived and
were consumed. The largest packet age was 321.14 ms against the 850 ms
limit. Maximum producer lag was 40.32 ms. Final words differed in b712,
b717, b725 and b726 after normalizing punctuation, case and yo spelling.
There were no recorded audio faults, approval attempts, timeouts, wrong
tab selections or vertical motion. The only plan receipt before voiced
end was `wait` on b715. No dispatch or visible effect preceded speech end.

| First effect on six successful positive requests | Minimum | Median | Maximum |
|---|---:|---:|---:|
| From activation, ms | 4,202.15 | 6,694.18 | 8,743.96 |
| From speech end, ms | 2,022.15 | 4,684.18 | 6,127.04 |

The latency sample excludes failures, partial routes and abstentions. A
successful tap or hold alone demonstrates neither full task completion
nor continuous interaction.

## Evidence

The [journal](../bench/marina_holdout/evidence/trial-1798488444764471800.jsonl)
and [manifest](../bench/marina_holdout/evidence/trial-1798488444764471800.manifest.json)
are byte copies of the original run. The separate standard-library audit
checks the reserved inputs, trial order, source assignments, gesture and
effect receipts and all twenty verdicts. It checks this archive only.
It can additionally verify the runtime source hashes against the original
release inventory. Run from the repository root in PowerShell.

```powershell
& .local/py/python.exe -I -B -X utf8 bench/marina_holdout/review.py .local/delivery/release-17gcnvvq/installed.json
```
