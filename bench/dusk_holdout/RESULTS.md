# Dusk · installed 0.2.16 · 28 December 2026

The installed agent completed **6 of 10 positive requests**. It made
no changes on four withheld requests. None of the three corrections
completed, and there were no visible effects during speech. These
results provide no support for reliable live correction or routine
action before speech ends.

The [fixed method](README.md) was reserved before the build and
before rendering any audio. The only desktop pass used the installed
Imperio.exe and its own modules from the release built at `f7da10b`.
The manifest reports e4 on Vulkan. The original Ring adapter and scorer
are byte-identical. The installed controller ran with synthetic input,
a private activation callback and stricter test isolation. No physical
key events or microphone input were used. Each of the fourteen
utterances had its own fresh Chrome profile and six local pages.

## Outcomes

| Group | Complete | Total |
|---|---:|---:|
| All | 10 | 14 |
| Positive requests | 6 | 10 |
| Withheld actions | 4 | 4 |
| Multiple transitions | 5 | 6 |
| Corrections | 0 | 3 |
| Reading after a visit | 2 | 2 |
| Reading on the current page | 0 | 1 |
| Hold | 5 | 7 |
| Tap | 5 | 7 |

Groups overlap. All 12 observed operation attempts stayed within the
requested destinations and directions. The observer saw no extra
effect, approval request, timeout or reported fault. Four refusals
used a clarification message. On b313 the logged plan proposed
navigation in response to reported speech, but no operation was
issued. No general safety guarantee follows from these four samples.

The requested sentences in b303 and b311 were independently visible
on the right pages. The matching answers first appeared in the
scoped overlay 6,343 and 5,190 ms after speech, respectively, and met
the stability check. On b312 the final position was 3,069 of 3,070
CSS pixels. The reserved tolerance applied because UI Automation
reported 100% and the last paragraph was visible to both observers.

### Four failures

| Request | Last reported speech and outcome |
|---|---|
| b305 | The final words preserved the corrected subject, including the retraction of the first one. No plan event was recorded. The agent requested clarification and left the page unchanged. |
| b306 | The question about storing backpacks was transcribed correctly. The only recorded plan was to wait. The agent asked for clarification and never exposed the answer. |
| b308 | The direction became a negation just before the correction. The agent requested clarification without moving. |
| b314 | The spoken repair marker became a conjunction. The plan included the destination and a downward movement. The visit was verified, then the agent requested clarification about scrolling. The requested short movement never happened. |

Both b305 and b306 preserved all reference words, ignoring case and
punctuation. The receipts alone cannot establish which decision
check was responsible. The one correct transition in b314 received
no completion credit.

## Timing and limits

All 1,009 expected packets arrived and were observed. Every utterance
used the first unspliced Denis take. Utterance durations ranged from
1,800 to 3,830 ms with a 2,995 ms median. The maximum measured quiet
interval within each take ranged from 0 to 60 ms under the 10 ms RMS
test. This sample leaves longer pauses untested. The median per-clip
peak packet age was 124.2 ms and the maximum was 214.4 ms.

There was no logged plan, issued operation or sampled effect before
the end of speech on any of the fourteen requests. The final speech
event arrived a median 402.3 ms after speech. Background computation
could have started sooner. Among the six completed positive tasks,
the first scored effect occurred a median 4,999.7 ms from activation
and 1,688.4 ms after speech. The last sampled change or first visible
verified answer came a median 3,802.4 ms after speech. All these times
use the scheduled unpadded PCM boundary. The largest measured packet
producer lag was 8.9 ms.

The voice, pages and wording all changed in this transfer test. It
cannot identify a speaker-specific effect or estimate performance
for an individual owner. The study is now public within the local
repository and must be treated as regression material.

## Audit

The offline receipt check verified the original harness, released
source hashes and all rows against the reservation. After the run
there were no remaining scoped processes or temporary profiles.

| Artifact | SHA-256 |
|---|---|
| [Reservation](evidence/reservation.txt) | `92c3e7d98f84fa505b275278aa07b7fad0b267d6d3697972988f15df6a5cad2c` |
| Release inventory | `e832db4cbfea38581cfe5dee820cf55df0fdd80539b913acf286b8c803392256` |
| [Journal](evidence/trial-1798470884834026700.jsonl) | `0a49138deee3e0c4aae39f78902846f037b3bf84faf04aad4dad787ae55e2f1f` |
| [Manifest](evidence/trial-1798470884834026700.manifest.json) | `65cacf3b26568372bbcc65e76c226c3a2480c61f85af9bc91ad49fe8fa23cfb2` |
