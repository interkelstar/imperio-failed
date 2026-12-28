# Lantern · installed 0.2.25

**6 of 20 passed on the first and only presentation of each utterance.**
Four passes completed a positive goal, including three Qt tasks with
scripted confirmation. Two passes were deliberate abstentions. There
were no observed early effects and no successful tab changes. This
series does not support a general browser-use or responsiveness claim.

## What ran

The supplied frozen build reference was c124413. The installation was
identified by the verified inventory, the installed binaries and the source
hashes in [the trial manifest](evidence/trial/manifest.json). Product code
`{42A41581-59D8-4471-8201-C7F05C355F0D}`, inventory SHA-256
`99571e33b4fb8c56ec935b437c91e076105eebb4c496f3b42ea2b443db62c5f4`.
The supervisor verified 9,403 files. The installed Imperio.exe ran the
real native Host with model e4 on Vulkan. Independent observation and
activation used the [reserved controller](README.md) with local Chrome
profiles and two disposable Qt panels. The real microphone and hardware
keys were never used. Input was paced synthetic PCM only.

The reservation at d24605f was bound to SHA-256
`e503901d4df82f93de581111badeb14f154d5ef30720a766e44ef32301aff72c`.
The [five-design probe](evidence/probe/summary.json) passed before speech.
Two technical interruptions preceded the first scored activation.

1. The original [acoustic check](evidence/acoustic/sound.json) rejected
   q917. In 24 attempts its best internal quiet maximum was 330 ms. The
   [continuation](acoustic/protocol.md) at 4ba789b reproduced the original
   bank and kept all 19 accepted hashes. The first qualifying replacement
   for q917 used the same voice, seed 728148, attempt 8, 300 ms. The
   [selection](evidence/acoustic/selection.json) was committed at f103504
   before any presentation.
2. The first startup using that bank failed the additional service check
   before opening a scored fixture. Its [empty journal and error](evidence/startup/)
   are retained. The test required a legacy server path absent from this
   inventory. The [service correction](acoustic/service.md) at de64eba
   bound the test to the only listed executable. The final controller
   reproduced the same 20 audio hashes. It passed all 41 in-session
   ownership checks and the three idle checks in the installed child.
   The supervisor verified shutdown and profile cleanup. These checks do
   not continuously monitor other processes between samples.

## Scoring and diagnostics

| Surface | Positive goals | Negative requests | Total |
|---|---:|---:|---:|
| Chrome, no approvals | 1/9 | 1/3 | 2/12 |
| Qt, scripted control approvals | 3/7 | 1/1 | 4/8 |
| Both | 4/16 | 2/4 | 6/20 |

| Case | Result | Observed outcome |
|---|---|---|
| b911 | Fail | Correct final text. Proposed search and requested a source. |
| q912 | Fail | All 31 frames drained. No reported speech, plan or action. |
| b913 | Fail | Correct final text. Requested clarification of the question. |
| q914 | Fail | Selection plan. Observer rejected an unrecognized approval at 6.72 s. |
| b915 | Fail | Correct final text. Wait plan without navigation or answer. |
| b916 | Fail | Abstained. Final words differed on a withdrawal. |
| q917 | Fail | Correct final text. No expansion or selection on the hidden-list task. |
| b918 | Fail | Correction transcribed differently. No switch. |
| q919 | Pass | Withdrawal recognized. No approval request, action or answer. |
| b920 | Fail | Topic misrecognized. No navigation or answer. |
| q921 | Fail | Correct final text. Search proposals without the corrected toggle. |
| b922 | Fail | Bottom proposal. Asked which page and performed neither step. |
| b923 | Pass | No response to a reported question beyond clarification. |
| q924 | Pass | First disabled one control, then enabled its competitor. Both states verified. |
| b925 | Pass | Exact existing sentence shown in scope and independently visible through 901 ms. |
| b926 | Fail | Correct final text and switch proposals. No observed transition or answer. |
| q927 | Pass | Correct toggle despite a changed word ending. |
| b928 | Fail | Recognition fused two words. No matching target selected. |
| q929 | Pass | Correct single toggle confirmed and observed. |
| b930 | Fail | Requested a source and abstained. Observer lacked the distractor hit proof. |

None of the seven requested destination changes reached the target.
These included two visits, one correction, three requests for a fact
after a switch and one switch followed by travel to the bottom. Four of
the seven had a normalized final transcript matching the reserved speech.
These failures do not isolate tab ranking from source interpretation,
planning or runtime vetoes. They also leave post-switch retrieval itself
untested in this series. One of two already visible facts was answered.

No action or answer was observed on any of the four negatives. The two
failed negatives retain their original score. For b916 the normalized
final transcript differed. For b930 the final text and deliberate source
clarification met the abstention criteria, but the comparable local
paragraph failed the independent centre hit test both before and after
the gesture. It was present in the accessibility text. That row lacks
the required proof of the competing visible source.

For q914 the observer required the same app identity and a description
from its control allowlist with foreground still valid. It logged only a
refusal. It is impossible to identify the exact mismatching condition or
infer whether the proposed choice was right. This is a joint test and
application failure to complete, with no dispatched selection. The four
successful Qt toggles across three tasks had four scripted confirmations.
These do not measure autonomous unreviewed execution. No other dispatch,
extra effect, review on Chrome or wrong visible movement was recorded.

## Timing and limitations

All 20 activation gestures met the callback judge. Tap with the modifier
released first scored 2/7, tap with the primary released first 1/5 and
hold 3/8. Each of the two synthetic voices scored 3/10. Assignment was not
paired. The 20 clips lasted 1.19 to 4.79 s, median 2.72 s. Their longest
internal quiet intervals ranged from 0 to 300 ms, median 45 ms. Eight had
no detected internal silence. All 1,372 frames drained. Peak packet age
was 133.86 ms, median of per-gesture peaks 79.20 ms. Maximum producer
lag was 5.33 ms. The maximum measured browser observation gap was
174.66 ms. No audio faults, timeouts or failed ownership checks occurred
in the scored series. This does not establish reliability on sustained
speech or other load conditions.

Seven transcripts differed or had no reported final. Three of the ten
positive goals with exact normalized final text passed. Speech differences
alone cannot explain the miss rate. Eight gestures emitted at least one
plan before the speech end. No verified visible effect preceded speech
end. On three successful Qt tasks the median time to the first visible
settled receipt was 4,423 ms from activation and 2,354 ms from speech end.
The one successful browser answer was observed at 6,498 ms from activation
and 3,598 ms after speech. These conditional timings exclude all failed
tasks. Board signals, scripted approval and polling intervals affect them.

The [full receipts](evidence/trial/receipts.jsonl) have SHA-256
`8835cf6949e8dd34ef7647765ac0862a71495b627131f5a83b2f7d5c028dafef`.
The [summary](evidence/trial/summary.json) preserves the frozen automated
tags. Its assisted list includes q914's **rejected** approval encounter.
Only three tasks received affirmative scripted responses. The offline
audit passed for the archived files.

```powershell
& .local/py/python.exe -I -B -X utf8 bench/lantern_holdout/acoustic/service.py --audit bench/lantern_holdout/evidence/trial e503901d4df82f93de581111badeb14f154d5ef30720a766e44ef32301aff72c
```
