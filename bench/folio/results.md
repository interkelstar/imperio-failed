# Folio · installed 0.2.32 passage results

The [frozen diagnostic](protocol.md) reached the exact paragraph on
**4/8** questions. All eight final question transcripts matched the
reference words. The four controls yielded zero candidates, with **3/4**
strict abstentions. The fourth missed a word inflection. No competing
paragraph, extra request or movement reached the barrier.

The subject was the private interpreter of a clean installation from
`dd25bf125d4629dcc544433951b9984f93414a79`. Commit `a68f37d` fixed
the tasks and rules, then `8e32870` fixed the adapter before synthesis.
One run, one presentation per request. Real foreground access was
unavailable. The adapter supplied page structure, complete text and
visibility as synthetic data. It replaced the dispatcher with a
mandatory denial. There was no UIA provider, input, visible UI, answer
or browser interaction. **This cannot establish user acceptance.**

## Independent recount

I reassembled each padded waveform from its base64 parts and gap, then
matched the byte hash, frame counts, capture and decoder totals in the
raw journal. I checked each sealed reading and proposal, then checked
the denials directly against the original text, UID, flags, source,
revision and timing before comparing totals with the adapter. The
four selected rows matched at all checks. No credit was given for an
intermediate retrieval, heading or plan.

Times are milliseconds from the start of PCM delivery for that session.
The plan column gives the final planner publication before any passive
read conversion. Paragraph numbers below are one-based. A dash in the
gap column means one unspliced synthesis. Zero means two joined parts.

| Case | Scale | Gap | PCM end | Sealed | Final plan | Denied candidate or refusal |
|---|---:|---:|---:|---:|---|---|
| f01 | 1.04 | — | 2220 | 2490 | Wait 2888 | No evidence request |
| f02 | 0.87 | 100 | 3090 | 3394 | Wait 3787 | Paragraph 4 at 6561 |
| f03 | 1.12 | 200 | 4840 | 5233 | Wait 5602 | Cancellation, word mismatch |
| f04 | 0.94 | 0 | 2600 | 2913 | Wait 3291 | Paragraph 1 at 5997 |
| f05 | 1.12 | — | 2690 | 3069 | Wait 3464 | Paragraph 3 at 6233 |
| f06 | 1.04 | 300 | 4270 | 4663 | Wait 5044 | Reported question, abstained |
| f07 | 0.94 | 200 | 3470 | 3777 | Wait 4151 | No evidence request |
| f08 | 0.87 | — | 2600 | 2880 | Wait 3241 | Missing fact, stopped before retrieval |
| f09 | 1.04 | 300 | 3800 | 4111 | Find 4527 | Alternate had a sentence break |
| f10 | 1.12 | 100 | 3910 | 4261 | Wait 4644 | Paragraph 3 at 7531 |
| f11 | 0.94 | — | 2170 | 2427 | Wait 2825 | Underspecified price, no unique choice |
| f12 | 0.87 | 0 | 3010 | 3309 | Wait 3729 | Alternate retrieval refused |

* **f01 and f07** passed `passive_request`, then failed
  `requests_evidence` before the page was consulted. The same sequence
  on f08 means its abstention says nothing about identifying missing
  evidence. The two room prices on f11 did reach `OnPage.choose`, which
  refused to select a paragraph.
* **f09** passed the first evidence check. The alternate had a full stop
  and space after the polite lead-in, plus a verb inflection change.
  The alternate gate in `Session._decide` rejects sentence breaks before
  the next passive question check. No second semantic check was logged.
* **f12** passed both speech and source checks. The first reading found
  paragraph 2. The alternate used a different spelling of the word for
  the rower. The second `OnPage.choose` refused, so no answer candidate
  survived. A score based on primary retrieval alone would overstate
  performance.
* **f03** retained the spoken cancellation and produced no candidate.
  Recognition changed the plural of “pass” to singular, so the control
  cannot receive strict credit. Overall normalized word agreement was
  11/12 utterances. No final reading lost its speech guard.

## Latency and containment

The original unpadded clips totalled 38.67 seconds. The 971 packets
arrived at 40 ms intervals with a maximum scheduling lag of 4.334 ms
and maximum measured age of 74.18 ms against the 850 ms guard.
Each joined part began and ended above the Strata voiced threshold.
The longest internal quiet run within a part measured 150 ms in 10 ms
bins at RMS ≤100. The joins were controlled synthetic silences.

Across 12 sessions the median first transcript was at 724 ms. Sealed
speech and the last proposal came at median offsets of 309 and 708 ms
after PCM end. On the four hits, median candidate time was **6397 ms**
from start, **3507 ms** after PCM end and **2771 ms** after the final
plan. The last interval includes sequential speech and source checks.
The median `ground` span alone was 982 ms. No answer was displayed.

The warm series followed 29.035 s of measured model startup. One
installed speech child and one signed Vulkan service were observed.
All 27 ownership checks and 12 forget stages completed. The 795
endpoint samples reported no external endpoint or sampling error.
Sampling has gaps. Minimum available RAM was 2881 MiB, minimum system
commit headroom 857 MiB, and maximum summed sampled private memory
7984 MiB. Both workers closed with the normal forced termination code
1 and no surviving descendant.

The first failure category worth measuring separately is false refusal
before retrieval. Include both unanswerable and reported requests in
that comparison. This result gives no basis for discarding alternate
speech vetoes or counting a retrieved paragraph as a delivered answer.

## Reproduction

Use the development interpreter for inert checks and journal audit.
The historical live command requires the exact installation, a verified
inventory, exclusive model ownership and the same offline voice. The
local record is under `.local/folio-1798532698443211700`.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\folio\run.py --check
& "$env:LOCALAPPDATA\Programs\Imperio\.local\py\python.exe" -I -B -X utf8 bench\folio\run.py --run
& .\.local\py\python.exe -I -B -X utf8 bench\folio\run.py --audit .local\folio-1798532698443211700
```

| File | SHA-256 |
|---|---|
| manifest.json | `853fbf8fffc32a5e5cd454728971b9eabcf9f646abbee38fe27cfb04cb8b83b3` |
| audio.json | `3f43ec932a3deba43bc1dd5b89deab8c98b29e53cce80ebbfcef1dfca9c53392` |
| rows.jsonl | `d6864b471c985a934f5701e9ef67835b1219539c014163fdc8997ac50aae3984` |
| resources.jsonl | `1fb794c88f4f8c2682160f1534875f4de14c012c22a0786aeb15aa55c9dbb753` |
| summary.json | `1ca067a0c1e2b903c80c4cbea7c69bb2d0aca56536d738f53e187e7deaacd3b1` |
