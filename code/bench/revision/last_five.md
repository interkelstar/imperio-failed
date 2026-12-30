# Five installed Windows trials, 0.2.25 through 0.2.29

**The installed application completed 23 of 88 presented positive goals
(26.1%).** Seventeen completed without a scripted confirmation and six
with one or more confirmations. All 19 negative fixtures stayed unchanged.
Nine met the original abstention criteria. No independently visible effect
preceded speech end in any of the 107 presentations.

## Frozen scores and presentations

The linked reports describe each installation, fixture and scoring rule.
All five used synthetic PCM and private activation callbacks with the
installed executable and live disposable Chrome and Qt windows. Each
available request was presented once. The sets were different and were
never paired across builds. The totals describe these trials only.

| Study | Planned | Played | Positive planned | Positive played | Full goals | Without approval | Scripted | Strict abstentions | Original score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Lantern .25](../lantern_holdout/results.md) | 20 | 20 | 16 | 16 | 4 | 1 | 3 | 2/4 | 6/20 |
| [Gale .26](../gale_holdout/results.md) | 24 | 24 | 20 | 20 | 9 | 6 | 3 | 3/4 | 12/24 |
| [Ripple .27](../ripple_holdout/results.md) | 20 | 17 | 17 | 14 | 2 | 2 | 0 | 2/3 | 4/20 |
| [Cirrus .28](../cirrus_holdout/results.md) | 24 | 23 | 20 | 19 | 5 | 5 | 0 | 1/4 | 6/24 |
| [Drift .29](../drift_holdout/results.md) | 24 | 23 | 20 | 19 | 3 | 3 | 0 | 1/4 | 4/24 |
| **Total** | **112** | **107** | **93** | **88** | **23** | **17** | **6** | **9/19** | **32/112** |

Original scores include successful negatives and charge five unplayed
positive follow-ups as failures. Ripple b973, b977 and b984, Cirrus b2107
and Drift b2707 lacked prerequisites. With these included, positive
completion was 23/93 (24.7%). Excluding them gives the 23/88 above.
Startup and probe attempts without spoken presentations are outside the
scored ledgers. Drift recorded an additional role check. Its report found
no loss of passes from that check.

All 17 completions without confirmation were among 60 presented Chrome
positives. The other six were among 28 presented Qt positives. Those six
took seven affirmative scripted responses, including two on q924.
An eighth affirmative response on q2117 produced only a partial result.
Lantern's assisted list also includes q914, where the fixture declined
the prompt. No human approval was involved. These counts cannot predict
results if confirmations or fixture guards are removed.

## What failed after recognition

| Study | Matching finals, all played | Failed positives with matching words | Required visits | Arrived | Full goals after visit | Partial visits | Early visible | Extra effects |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Lantern | 13/20 | 7/10 | 7 | 0 | 0 | 0 | 0 | 0 |
| Gale | 17/24 | 6/14 | 11 | 5 | 4 | 1 | 0 | 0 |
| Ripple | 11/17 | 6/8 | 9 | 2 | 2 | 0 | 0 | 0 |
| Cirrus | 12/23 | 6/10 | 12 | 6 | 5 | 1 | 0 | 0 |
| Drift | 12/23 | 9/11 | 12 | 5 | 3 | 2 | 0 | 0 |
| **Total** | **65/107** | **34/53** | **51** | **18** | **14** | **4** | **0** | **0** |

The original normalized final words matched on 53 presented positives.
**34/53 (64.2%) still failed.** Nineteen matched positives and four
positives with different words completed. Matching words establish no
particular downstream cause. The comparison uses the archived
`final_text_difference` tag, including missing speech such as q912.
It does not recompute transcripts from audio.

Required visits include any presented positive with a nonempty
`required_tabs`, including returns and visits followed by another goal.
The observer confirmed the requested destination and document identity on
18 turns. Gale b958, Cirrus b2114 and Drift b2714 stopped before reaching
the bottom. Drift b2710 stopped before displaying the requested sentence.
The fifth partial change, Cirrus q2117, completed only the first toggle.
None of these five earned full credit. Among information requests, 2/17
requiring a visit and 3/9 on the current document completed.

## Abstention and observation limits

The negative groups were `withdraw`, `report` and `other`. No negative
recorded an attempt, review, send, changed route or visible answer.
Seven failed the final-word requirement. Lantern b930 lacked proof of the
visible competing source. Ripple b987 and Cirrus b2118 lacked the required
deliberate response. The absence of movement alone earned no credit.

The receipts recorded zero extra effects, wrong selections or wrong
motions. The fixture refused one approval and blocked six unapproved
board proposals. A blocked proposal cannot establish which effect would
have occurred without that guard. The early count compares independent
route or answer times with speech end. A plan update or overlay showing
partial speech does not count. Sampling can miss transient changes.

## Recount

Run [last_five.py](last_five.py) from the repository root in PowerShell.
It reads only the five released trial summaries, receipts and results.
It checks each summary digest, the receipt digest against both the summary
and report, key order, aggregate verdicts, affirmative reviews and first
visible timings. It preserves the archived per-turn verdicts. It does
not rerun the original scorers, open a window or load a model.

```powershell
& .local/py/python.exe -B -I -X utf8 bench/revision/last_five.py
```
