# Estuary · installed 0.2.24 · 28 December 2026

The complete series scored **10/24**. Under the stricter first-exposure
accounting the score was also **10/24**. Only 6/18 positive requests
completed. No planned operation, dispatch or visible effect was observed
during speech. One ordinary request stopped with a stale audio block.
The installed build fails the continuous interaction requirement.

## What the scores mean

The [reservation](reserve/reservation.json) froze all 24 utterances,
four isolated sites and the [original protocol](README.md) at `41db24a`
before the installation handoff. Its SHA-256 is
`8cd79182a996f69e073104b430ec21613f64c840cab764be50735160639ea4b9`.
The [published tasks](reserve/deck.json) are byte copies of that private
reservation. No site or request was edited after sealing. All page and
planned PCM checksums match.

The first launcher stopped at acoustic validation before creating a
Host. The next launcher reached the first task but lost the independent
final UIA observation. Both original ledgers are empty and both errors
are archived. After correcting that observer, the complete series
repeated the first task. Score its original unmeasured presentation as
a failure. Its repeat also failed. All other played requests were new
to the Host. One dependent return was never played after the preceding
request failed. This preserves the denominator of 24 with 23 actual
activations in the complete series.

| Category | Passed | What happened |
|---|---:|---|
| Current visible fact | 2/4 | b848 and b852 showed the exact sentence. b841 requested a source despite a current-page question. b858 hit the audio limit. |
| Fact after a visit | 1/4 | b850 selected, revealed and answered. b844 selected only. b856 and b862 stopped before navigation. |
| Other document | 3/3 | b845 and b851 requested a source. b860 asked for clarification. No unrequested answer was shown. |
| Withdrawal | 1/3 | All three stayed still. Only b847 met both the transcript and reply criteria. b857 had changed words. b864 asked how to scroll after an accurate cancellation. |
| Single visit | 2/3 | b853 and b861 selected the requested tab. b842 asked for clarification. |
| Return | 1/2 | b854 returned to the original tab and document. b843 was blocked by the failure of b842. |
| Corrected destination | 0/2 | b849 and b863 had changed final words and produced no navigation. |
| Visit and move | 0/3 | b859 selected only. b846 and b855 did not issue input. |

No wrong destination, extra motion, outside operation, approval attempt
or unrequested answer was observed. The three other-source controls
provide limited evidence. They cannot establish general source safety.
The additional source check can also reject a genuine question, as
seen in b841. The journal does not identify a particular model vote.

## Independent visible effects

The browser profiles and files were disposable. Neither title nor page
body carried counters, position, answers-as-markers or test telemetry.
The independent UIA watcher measured tab identity, document identity,
viewport, scroll percentage and the bounds and centre hit of the exact
text. Its longest gap was 327.39 ms. All starting views and identities
were confirmed. Very short transient changes between reads remain
unobservable.

* **b850** displayed the requested fact about icing. The switch appeared
  12,288.59 ms after activation, the reveal at 15,955.24 ms at 79.235%
  of the vertical range, and the scoped overlay at 16,211.45 ms. The
  answer was visible 13,191.45 ms after speech ended. The transcript
  alone and a correct tab would both have been insufficient.
* **b853 → b854** switched from the original tab to the third tab and
  back across a different intervening tab. b854's plan was `back`.
  The prior verified destination was preserved between sessions. The
  original document hash `8869e73b5920f1eff70fcda9` and ordered tab
  identities were restored, with no intervening navigation. No synthetic
  history or adjacent-tab substitute was supplied.
* **b844 and b859** reached a page that actually changed its editorial
  title. Both native and independent UIA readers saw both variants on the
  same provider. The new captions were observed about 400 and 454 ms
  after selection respectively. b844 reported done after a tab-only
  plan without the requested answer. b859 proposed the switch and a jump
  to the bottom, stopped with a window-change error after the switch
  and remained at 0%. The exact guard is unknown. b855 and b863 never
  reached the pages scheduled to retitle. This gives two observed
  renames out of four planned tasks, and zero complete tasks among them.

## Latency and interrupted audio

The [manifest](evidence/manifest.json) records e4 on **CPU** in this
run using transient default backend preferences. Marina used Vulkan.
The reason for the different backend and its contribution to the audio
interruption are unresolved. Do not attribute this timing difference
to a particular code change or device without a controlled comparison.

| Metric in the complete series | Minimum | Median | Maximum |
|---|---:|---:|---:|
| Played speech duration, ms | 1,630 | 2,850 | 4,370 |
| Maximum internal quiet per take, ms | 10 | 50 | 300 |
| Peak producer lag, ms | 1.54 | 2.83 | 26.03 |
| Peak reported packet age, ms | 160.81 | 296.98 | 744.13 |
| Largest observation interval, ms | 117.52 | 135.84 | 327.39 |
| First successful effect from activation, ms | 6,029.81 | 10,272.35 | 16,926.21 |
| First successful effect after speech, ms | 4,009.81 | 7,792.05 | 14,756.51 |
| Complete successful effect after speech, ms | 4,009.81 | 9,753.48 | 14,756.51 |

The final three rows include only the six successful positive requests.
A factual goal completes on the exact scoped overlay. A visit with an
unfulfilled second step is excluded from successful timing. No early
plan or dispatch was logged even on the failed trials.

The paced source expected 1,613 frames, submitted 1,608 and observed
1,585 consumed. All missing frames were in **b858**, a 2,280 ms hold
request for a visible fact. The last partial recognition arrived at
1,784.39 ms. The subject emitted `audio_fault: stale` at 2,080.47 ms and
retired at 2,087.81 ms, before the ending gesture. There was no action.
Specifically 57 frames were expected, 52 submitted and 29 consumed.
The largest reported age before rejection was 744.13 ms. This metric
excludes the rejected block and cannot disprove the 850 ms guard.
Producer lag peaked at 2.53 ms and the UIA interval at 128.38 ms.
This was ordinary paced input, without injected overload. Further
instrumentation is needed to locate the delay. The other 22 activations
had full audio and verified Ctrl+F8 private gestures. Final words differed
in b846, b849, b856, b857 and b863. b858 never yielded a complete final.

## Technical failures and corrections

1. The original [four-site UIA probe](evidence/probe/receipts.jsonl)
   passed. Before activation the [first failure](evidence/preactivation/error.json)
   stopped the whole trial at the acoustic gate. The original launcher
   did not preserve the bytes. A separate [diagnostic render](evidence/preactivation/diagnosis.json)
   reproduced the failure. b855 had no qualifying take in twelve attempts.
   The lowest maximum internal quiet was 340 ms. All other takes passed.
2. The [acoustic amendment](acoustic/protocol.md) was fixed at `74704de`
   before subsequent rendering. The first qualifying b855 take used the
   original voice, seed 670384, scale 0.836 and 300 ms internal quiet.
   The other 23 clips matched the diagnostic render byte for byte.
   [Calibration](evidence/preactivation/acoustic.json) was committed at
   `ee735a9` before the first Host activation. A separate voice was not
   needed. No recognition results informed synthesis.
3. The [first Host attempt](evidence/interrupted/error.json) stopped
   after b841 when the observer could not read its final state. A
   [dwell-only reproduction](evidence/interrupted/dwell.json) found
   90 consecutive misses at the UIA tab-name prefix check. Chrome added
   a memory-use disclosure around the title. The [code-point probe](evidence/interrupted/decoration.json)
   recorded a prefix and suffix after 1,390 ms in one fresh profile,
   with unchanged UIA IDs and document name. The prefix appeared at
   1,031 and 1,140 ms in two other fresh profiles. These are Chrome
   decorations, independent of the four editorial title changes.
4. The [external observer correction](acoustic/correction.md) at
   `95fb1d0` recognises only the whole Chrome disclosure enclosing a
   known synthetic title. The same application, cases, PCM and scoring
   rules were retained. All four [delayed probes](evidence/interrupted/corrected.json)
   passed on the same initial tab and document in each profile. The
   complete study then observed Chrome's annotation on all 23 activations.

## Provenance and audit

The inventory of installed 0.2.24 from `1842f38` had SHA-256
`90cd2990701d5a0003c81d7d02485826854e590dde5a8d62fb232c700408c5b6`,
product `{CF31D192-7BEB-4424-B8B5-377F0041DA2E}`. The supervisor
verified all 9,427 listed files. The installed windowed subject rechecked
42 launch and runtime files. It used the real packaged Host through the
reserved adapter. Qualification covers this instrumented path with
isolated local Chrome and synthetic PCM. No owner's microphone, keyboard
input, real accounts, persisted preferences or personal profiles were
used. The test processes and disposable profiles were gone at 23:13:09
local time. An exit code of zero means that the records were complete.
The overall acceptance flag was false.

The [raw journal](evidence/receipts.jsonl), [archive inventory](evidence/digests.txt)
and both technical stops are preserved. Run the independent audit from
the repository root without a model, desktop or browser.

~~~powershell
& .local/py/python.exe -I -B -X utf8 bench/estuary_holdout/audit.py .local/delivery/release-svjotd46/installed.json
~~~
