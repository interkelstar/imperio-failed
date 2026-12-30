# After a tab switch · 29 December 2026

Reject this veto. It flagged 37 of the 50 outstanding requests, below
the [minimum of 40](protocol.md). It also would have rejected 19 of
the 50 completed visits, above the ceiling of two. Most of the false
alarms involved speakers intending to find a fact themselves.

| Speaker's intent | Veto | Continue as complete | Missing score |
|---|---:|---:|---:|
| Visit only | 4 | 21 | 0 |
| User will search | 15 | 10 | 0 |
| Assistant should answer | 23 | 2 | 0 |
| Assistant should find or present | 14 | 11 | 0 |

The original text and the paired lowercase transcription without
punctuation produced exactly the same decisions. Both paths use
the same normalization inside [Veto](veto.py). Median and p95
including E5 were 8.53 and 10.93 ms on the originals, 8.61 and
10.53 ms on the normalized inputs. Peak 14.95 ms. The times do
not include UI access, queueing or any other speech check.

[Export](fit.py) at 5519327 and [evaluation](check.py) at db8415c
preceded [disclosure](independent.jsonl) in 33fc3ff. The 100 distinct
formulations matched the [reservation](reservation.md) and had no
normalized overlaps with training. The offline fit took 8.76 s.
Verification on 288 training cases found no decisions changed in
576 model checks, maximum absolute probability difference 3.58e-7.
Local artifact .local/mission-dev/veto.npy, SHA-256
a962c2f1d0dd1a94e1a484c6572ed4e5de89ad3525ae0af973e5645a0be47358.
Logs .local/independent/live31a/missionfit.txt and live31b/missioncheck.txt.
No application received a prediction. These are isolated conditional
decisions with written text, separate from the installed acceptance tests.
