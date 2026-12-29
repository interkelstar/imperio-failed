# Ripple · installed 0.2.27

The frozen score is **4/20**. Of 17 actual presentations, two of 14
positive requests reached their full goals and two of three negative cases
met the abstention criteria. Three dependent requests could not be presented
after unsuccessful prerequisites. They remain failures in the original
denominator. All 17 recordings were fully consumed. No visible effect
occurred before the end of speech.

## What ran

* The reservation in `55f7957` preceded the application freeze
  `d231084fb3034c99d5cbadbca8b62a569b93c3ef`. The [seal](seal.json) hash
  was `df67cd9949306d9474175b831133155883ed0d10031cfa9921c630c6e14a4008`.
  [Protocol](protocol.md), [requests](deck.json) and the [waveform bank](audio.json)
  were disclosed in `8738d2b` before the first attempted gesture. The bank
  hash was `e60aef30c6c09bf0bef86b39710acb787d9da612a08378e6688ef0a0cb343549`.
* The installed product code was `{CA80EBBF-C6E9-4971-BB2C-6BF84DA471BD}`.
  The supervisor checked the 9,403 inventory files against fingerprint
  `39f152253adc90e0aea0ade0ef00a53b2018327b22323f47a8e35f67e43d9e55`.
  The installed EXE checked 42 source and binary entries plus the signed
  language service. It used e4 on Vulkan. All 44 service ownership checks
  in the [scored manifest](evidence/trial/manifest.json) passed.
* The [initial probe](evidence/probe/summary.json) passed 5/5 before speech.
  The same three local Chrome catalogs and two Qt splitter configurations
  were used for scoring. The desktop, input owner and models were exclusive.
  The controller used temporary data, private key callbacks, a substituted
  PCM source and the actual installed session, language, UIA and execution
  paths. A real microphone open would have raised. There were no physical
  key events or changes to preferences. All owned temporary profiles were
  gone after exit, with no remaining Host or inference service.

### Interrupted initial attempt

The [first execution](evidence/preactivation/error.json) failed at
`score.py:596` before b971 got a session. The [first observation](evidence/preactivation/interrupted.json)
was in scope. There were no feed timestamps, ASR events, attempts, reviews
or receipts. This failure is retained in `a8237fe`. It is a failed
activation, with zero spoken presentations.

The frozen test controller gave its synthetic Ctrl and F8 down bits to
the missed-release watchdog only on holds. On taps it sent the make events
while returning real modifier state. The installed .27 gesture start also
compares that state with its event mask, so a synthetic Ctrl make with a
released physical Ctrl can veto activation. The initial attempt did not log
the poll itself. This explanation follows from the source and from the
successful adapter run.

Before any scored audio, `a27f111` fixed the test signal in a separate
[tap adapter](tap.py). Within the original tap callbacks it mirrors only the
two simulated down bits, delegates the other polls and fails on conflicting
physical input. Holds, raw callback order, focus, authorization, scope,
audio, runtime code and scoring remain unchanged. The trial rerendered
the same complete bank as the interrupted attempt. The [tap ledger](evidence/trial/tap.json)
shows 10 starts that sampled Ctrl after the synthetic primary make, and
10 ending chords. Seven further presentations used the original hold path.
Every scored gesture passed its independent start and release checks. No
utterance was replayed after reaching the speech input.

## Outcomes

The [full ledger](evidence/trial/receipts.jsonl) has SHA-256
`13094011ba4b99efa906fcd8c99de0b5c86618576280c7d7bb3bf8d4840af111`.
The original [audit](evidence/trial/summary.json) distinguishes failed
prerequisites, text differences and effects. The following comparison uses
the frozen token normalization. A text match alone gives no credit.

| Key | Final words | Observed outcome |
|---|---|---|
| b971 | Match | Pass. Selected the rowing boats page. |
| b972 | Match | Clarification after the request to go back. The previous destination stayed selected. |
| b973 | Unplayed | The return needed for the local question failed. |
| q974 | Match | Asked for clarification of a direct checkbox request. No review or change. |
| b975 | Match | Pass. Resolved the planetarium by description, then reached the end after the title changed. |
| b976 | Match | Asked which tab to use for the bell recording. |
| b977 | Unplayed | The first visit in the redirection pair failed. |
| q978 | Different | The corrected label changed grammatical number. Clarification and no toggle. |
| b979 | Different | Dropped one word. No visit and no answer about seating capacity. |
| b980 | Match | Pass. Withdrew the visit, kept the source unchanged and made no attempt. |
| q981 | Different | Transcribed eighth notes as the number eight. The test gate blocked an unapproved proposal. |
| b982 | Match | Corrected the recording source to trams. No visit and no answer about the depot. |
| b983 | Match | Clarification on a direct visit to antique clocks. |
| b984 | Unplayed | The visit required before the second return failed. |
| q985 | Different | The final words about measure numbers were truncated. The test gate blocked an unapproved proposal. |
| b986 | Match | Clarification after replacing the first target with a description of a paddleboard. |
| b987 | Match | No effect or answer, but asked which tab to use in response to reported speech. Failed the deliberate abstention criterion. |
| q988 | Match | Pass. The cancelled list request left all controls unchanged. |
| b989 | Different | Lost the initial preposition. Asked to clarify a question about visible information. |
| b990 | Different | Transcribed the request to scroll as an alternative to stop. No selection or motion. |

Eleven of 17 normalized finals matched. Six of eight positive requests with
matching words still failed. Only one of five unnamed source requests
succeeded. The five long utterances produced one complete result. The four
corrections retaining a live request had no successes, with three actually
presented. Both full withdrawals passed. No chain completed. Only one of
the four dependent gestures could be activated, so there is little direct
evidence about following a previous action. No exact answer appeared in
three exposed questions, with one more question blocked by dependency.

Chrome passed 3/15 with 12 presented. Qt passed 1/5, the withdrawal. Neither
of the two test-gate refusals in Qt produced a dispatch, a review or any
recorded control change. The last reported plans included maximize and
select on q981, and find and uncheck on q985. The gate recorded a generic
unapproved board effect in each case. The ledger does not identify the
exact blocked operand or establish what an unrestricted deployment would
have done. No extra effect, wrong selection or wrong motion was observed.
There were three actual sends, all verified. No approvals were issued.

## Timing and acoustic coverage

* All 1,715 planned 40 ms packets were fed and consumed. The largest packet
  age was 290.0 ms against the 850 ms limit. Maximum pacing lag was 15.33 ms.
  The largest independent browser observation gap was 370.89 ms. No audio
  fault, runtime fault or timeout was recorded in the scored run.
* Across 17 utterances the median duration was 4,110 ms. The median first
  partial was 747 ms from activation. The final speech update came a median
  619 ms after speech end. A plan event occurred on 16 gestures. Nine plan
  updates, including an empty plan and a wait, occurred during speech on
  only q978, b982 and q985. None of those tasks succeeded. There were zero
  early sends, zero early observations and zero early visible effects.
* b971 first changed at 7,127 ms, or 4,567 ms after speech. b975 first
  changed at 9,986 ms, or 4,036 ms after speech. Median time to the first
  effect was 8,557 ms from activation and 4,302 ms after speech on **just
  these two successful actions**. The first activation on a warm Host
  does not characterize sustained throughput. Retiring a gesture, including
  refusals, took a median 2,448 ms after speech.
* On b975 the sampler saw the initial destination at 9,986 ms, the new native
  caption at 10,541 ms, and the changed UIA caption and Chrome memory
  annotation at 10,604 ms. The document and strip IDs stayed the same.
  The observed position reached 100 percent at 12,960 ms, including a hit
  on the final paragraph. This shows one complete compound effect despite
  retitling. b990 did not select a page, so there was no second retitle
  exposure.

| Longest internal quiet run | Reserved | Presented | Passed |
|---|---:|---:|---:|
| 0 ms | 5 | 4 | 0 |
| 10–90 ms | 8 | 6 | 2 |
| 100–190 ms | 0 | 0 | 0 |
| 200–300 ms | 7 | 7 | 2 |

These are RMS runs within single generated utterances. No separate clips
were joined. Several shorter runs occurred inside longer-bin recordings.
Zero means no full 10 ms frame below the threshold. Neither the acoustic
measurement nor the synthetic gestures demonstrate owner speech, human
prosody or physical shortcut reliability. Voice A passed 4 of 9 exposed
requests and voice B passed 0 of 8. They had different requests and
silence distributions, which preclude a controlled voice comparison.
This sample provides no evidence of dependable early execution or general
task completion.

## Offline verification

Use the repository root in native PowerShell. These commands do not launch
the application or models.

```powershell
$seal = 'df67cd9949306d9474175b831133155883ed0d10031cfa9921c630c6e14a4008'
& .local/py/python.exe -I -B -X utf8 bench/ripple_holdout/trial.py --audit bench/ripple_holdout/evidence/probe $seal
& .local/py/python.exe -I -B -X utf8 bench/ripple_holdout/tap.py --audit bench/ripple_holdout/evidence/trial $seal
```

The live pass used the [original protocol](protocol.md) with `tap.py`
substituted only for the final `--trial` and its subsequent `--audit`.
