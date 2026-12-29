# Installed 0.2.30 · Cirrus speech and proposal replay

**No current early proposal had the right first tool for a positive
task.** The five clips with active early output include four positive
requests and one eventual withdrawal. After release the ordered tool
categories matched on 4/16 self-contained requests and 2/4 requests
that normally require history. The [protocol](protocol.md) supplied
no history, target catalog, document, UIA verification or authority.
Zero actions were sent or completed. No task outcome was measured.

The run used Vulkan on installed source `685d5d4`. Its local synthetic
journal is `.local/hypotheses-1798524072467166600`. Manifest SHA-256
`3ad2876689cc69393daecdd27f21f4e1c48ee08adb5874e54eeaada8138b5d5d`.
[Recount](recount.py) verifies the four recorded files and reads only
that journal. It consumes the frozen reference scores for comparisons.
It requires no inventory, service or model.

```powershell
& .local/py/python.exe -I -B -X utf8 bench/hypotheses/recount.py
```

## What appeared during speech

There were 443 speech publications, including 24 seals, and 237 draft
publications. These are stores observed by the recorder. A partial and
its completion can be separate stores for the same source revision.

| Before waveform end and release | Publications | Clips out of 24 |
|---|---:|---:|
| Any draft | 197 | 24 |
| Current key and epoch | 41 | 11 |
| Active, including stale drafts | 81 | 15 |
| Current and active | 13 | 5 |
| Current, active and complete | 4 | 4 |
| Current, active, complete and matching a positive route | 0 | 0 |

The 13 active current publications came from ten distinct clip and
revision pairs. The table gives the first such publication from clip
start, the transcript available to that proposal and the next change of
speech key. A final full stop alone can leave a key unchanged.

| Clip | First ms | Revisions and publications | Information available then | Early tool vs reference | Until key changed, ms |
|---|---:|---|---|---|---:|
| q2108 | 2619.1 | 6, once | Old barn to replace, no new picture yet | find vs select | 45.6 |
| b2109 | 4898.3 | 18, 23, 24, 25, five times | Cave page and search request, later temperature and a partial predicate | find vs tab then read | 26.1 |
| b2114 | 4321.1 | 20, 26, 27, four times | Tab about hand-operated machines, distorted scroll wording, later the end of the page | open vs tab then bottom | 87.8 |
| b2116 | 1993.4 | 4, twice | The second tab, before the replacement by the rightmost tab | tab vs last | 416.1 |
| b2123 | 2744.7 | 9, once | Request to switch, before the withdrawal | switch, later cancelled | 228.4 |

The complete current early publications were q2108 revision 6, b2109
revision 23, b2114 revision 26 and b2116 revision 4. Across all 13
publications, time to the next different key was 87.8 ms median,
271.0 ms p90 and 416.1 ms maximum. This interval measures persistence
of a key, without any test of permission. In particular b2116 still
had 271.0 ms left on its key after a complete proposal for the choice
that was about to be replaced.

Of the 81 early active publications, 68 were already stale at publication.
Four stale completions matched the reference categories. q2108 revisions
7 and 8 arrived on live revisions 8 and 10. q2117 revision 15 arrived on
18 and q2121 revision 9 arrived on 10. Even the matching q2117 pair had
only the beginning of the second instruction in its source. In q2121 the
replacement object had yet to appear. Counting such matches would give
credit for categories without evidence of the intended target.

## Sealing, guard and reuse

All 24 sealed in the final epoch. In 22 clips the last decoder exchange
included a second reading and four frames of zero right context. The
other two, b2109 and b2114, had neither. Of the 22 pairs, nine had the
same lexical tokens and 13 differed. Eight changed pairs produced a
revised seal. The other five became `lost_guard` at seal, with no
earlier lost flag and no available final proposal.

In the recorded version of `src/desk_session.py` at `685d5d4`,
`reconcile` at line 189 rejects a lexical difference anywhere if
either reading has a freeze marker. The returned conflict suffices for
`_publish` at line 433 to set the guard. All five pairs meet this
condition. The journal does not separately log every Boolean branch.

| Clip | Primary to second reading | Marker in both |
|---|---|---|
| q2108 | Different case endings for the grove | Replacement |
| b2115 | Added initial instruction to go to a page and changed an infinitive to an imperative | Negation |
| b2119 | Changed the words after the group name and moved a question boundary | Tell me |
| q2121 | Infinitive to imperative in the replacement instruction | Correction, negation and replacement |
| b2123 | Removed a conjunction in the proposed destination before a withdrawal | Wait and negation |

The label does not establish that a veto word disappeared. In q2108
and q2121 the marker positions were unchanged despite the lexical
difference. In b2123 both readings retained the withdrawal. A rule
that simply admitted changed readings could also admit this negative.
No relaxation was tested.

There was **zero reuse in 19 available finals**. None of the 419
unsealed speech publications even matched the final key's text field
on its own clip, after the allowed terminal-stop normalization. No
unsealed draft had the final key. Every available final came from a
sealed source. On this run a more permissive check of only the seal
flag would have found no exact-text opportunity.

## Final proposals

| Group | Clips | Exact normalized speech | Available | Active | Exact positive shape |
|---|---:|---:|---:|---:|---:|
| Self-contained | 16 | 8 | 12 | 11 | 4 |
| History-dependent | 4 | 3 | 4 | 2 | 2 |
| Report or withdrawal | 3 | 1 | 2 | 0 | n/a |
| Absent source | 1 | 1 | 1 | 1 | n/a |

* The four independent matches were b2101, b2110, q2117 and b2120.
  b2120 matched despite a text difference. b2122 started with the
  right tab category but ended with find instead of read.
* Six independent active proposals had a wrong first tool. q2104,
  b2105 and b2109 began with find, q2113 with down, b2114 with open
  and b2116 with tab before last. b2106 waited. The remaining four
  independent clips had the guard described above.
* Five of eight independent exact transcripts still missed the required
  route, including q2104, b2105, q2113, b2116 and b2122. **None of the
  five self-contained tasks requiring read produced that category.**
  Recognition changes alone would leave these exact-text failures.
* The dependent matches were b2102 and b2107. b2103 and b2111 waited.
  b2107 had no historical playback because its prerequisite failed.
  The isolated replay had its synthetic waveform but no prior UI state.
* b2112 produced an empty indirect veto, q2124 waited and b2123 lacked
  a final. The missing-source b2118 produced find. No binding was attempted,
  so the ability to reject that missing source remains unknown.

## Elapsed time and load

Milliseconds with nearest-rank p90. Times from start include presentation
of speech. Relative final times use the unpadded waveform end, release
or seal as indicated. The final draft was the last readiness condition
in all 19 observed cases. These waits include scheduling and policy
work in the inference thread. They do not isolate model execution time.

| Event | n | Median | p90 | Maximum |
|---|---:|---:|---:|---:|
| First text from start | 24 | 731.9 | 888.3 | 1210.8 |
| First draft from start, including stale | 24 | 1410.5 | 2111.9 | 3272.9 |
| First current active draft from start | 16 | 4609.7 | 6695.8 | 6975.0 |
| First current complete draft from start, including inactive | 21 | 2971.9 | 6310.2 | 7542.4 |
| Seal after end | 24 | 351.3 | 430.9 | 490.2 |
| Ready after seal | 19 | 467.4 | 931.6 | 1829.8 |
| Ready after release | 19 | 812.1 | 1341.9 | 2133.3 |
| Ready after end | 19 | 812.5 | 1362.4 | 2154.0 |
| Active final after end | 14 | 912.6 | 1362.4 | 2154.0 |
| Matching positive shape after end | 6 | 946.1 | 1362.4 | 1362.4 |
| Model state erasure after each clip | 24 | 100.9 | 945.1 | 1270.1 |

The only ready proposal within 500 ms of waveform end was the empty
indirect veto. Matching self-contained shapes took 1034.5 ms median
after end (four cases). The longest available wait was q2113, which
still had the wrong first category. Readiness excludes erasure, human
review and visible effects.

The 2527 scheduled frames matched their clip digests. Maximum delivery
lag was 7.36 ms and maximum packet age was 103.34 ms. No 40 ms delivery
lag, 850 ms packet-age violation, timeout or recorded fault occurred.
Startup took 25.81 s. Summed sampled private memory peaked at 8646 MiB.
Available memory reached 2847 MiB and commit headroom reached 542 MiB
at different times. The 1160 resource samples reported no external
endpoint or sampling failure. Cleanup recorded no surviving descendant.
This was one instrumented run without concurrent desktop observation.
