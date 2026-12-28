# Windows desktop delivery record

28 December 2026 · prototype/next · HP OmniBook X Flip 14

## Decision

**Daily use has not passed acceptance.** Local operation and successful
individual tasks coexist with missed requests, late actions, ambiguous
operands and observed unintended proposals. Never test this candidate
against sensitive information or a consequential application. Keep Alpha
and the earlier Next trial closed while using the desktop application.

## Independent measurements

Each new task set was reserved before the corresponding application
freeze. Subsequent runs on the same set are regressions. Versions and
case mixes differ. Do not combine their rates to estimate accuracy on
the owner's speech. All speech is synthetic. Test applications used
temporary local files and profiles. A correct no-op counts only for a
task whose expected outcome was to leave the interface unchanged.
A dependent case blocked by a failed prerequisite counts against the
total. Successful changes sometimes required scripted consent.

| First exposure | Application | Complete requests | Early visible successes | Important failure |
|---|---|---:|---:|---|
| [Qt and Chrome](desktop-acceptance.md) | Development source | 8/20 | 0 | Wrong control choices after scripted consent |
| [Brave](desktop-portability.md) | Installed 0.2.1 | 6/10 | 0 | Correct tab, missing answer |
| [New Qt interface](desktop-conversation.md) | Installed 0.2.2 | 8/12 | 0 | Reported command accepted after scripted consent |
| [Brave and Qt](desktop-continuity-holdout.md) | Installed 0.2.3 | 7/12 | 0 | Corrections failed, external guard stopped an extra effect |
| [Continuous Chrome and Brave](desktop-flow-holdout.md) | Installed 0.2.4 | 3/12 | 0 | A quotation triggered a tab change |
| [Volunteer bulletin board](desktop-transfer-holdout.md) | Installed 0.2.6 | 8/12 frozen, 10/12 reviewed | 0 | One missing answer after reaching the source and one failed correction |

On the sixth first exposure the evaluator independently identified
two valid deliberate refusals absent from the scoring allowlist.
The installed agent completed six of eight positive tasks. There
were nine dispatches and no extra changes. First visible change on
these six took a median 2,659 ms after all speech and 2,688 ms after
the first clip. The last visible change came 2,721 ms after all
speech. All 1,346 packets were delivered, with peak age 181 ms.
One of two corrections and one of two positive fact requests worked.
Both methods of scoring give the same number of completed positive
requests. Preserve the frozen score and case records.

The controllers fed timed PCM at the application queue. Window captions,
UI Automation, application signals and page-specific observations supplied
the independent oracles. These checks do not prove physical microphone
or hotkey operation. The package tests use its private interpreter or
the installed windowed host. The ordinary startup checks have no synthetic
capture and no voice activation.

The [timing analysis](../bench/revision/opportunity.py) found the first
semantic part in all six uncut compound requests from the fifth trial
before the end of speech. The median remaining audio was 3,683 ms at
the first exact match and 3,365 ms at the next word or punctuation.
The first matching ASR revision persisted for a median 475 ms. None of
the unchanged intervals reached one second. There were no early sends.
In the prior mixed trial only three of seven joined requests had an
exact first-part match. This retrospective calculation uses the reference
text and final transcript. Neither is available to the running agent.
It gives no permission to reuse a superseded decision.

## What was compared

- [Speech](desktop-speech.md) covers the local Russian decoder, running
  context, CPU quantization, final acoustic evidence and missed endings.
- [Inference](desktop-engine.md) covers candidate language models,
  acceleration, prompt processing, live revisions, cached contexts,
  multi-step grounding and timing. Typed operations constrain generated
  output. No tab name or demonstration path is an execution rule.
- [Grounding](desktop-ranking.md), [OCR](desktop-ocr.md) and
  [safety](desktop-safety.md) record rejected methods and enduring
  problems with noisy labels, missing evidence and indirect speech.
- [Installation](installation.md), [interface](interface.md) and
  [development state](delivery.md) identify the managed components,
  operating controls and outstanding work. [Startup diagnosis](next-startup.md)
  documents the native failure in the earlier implementation.

## Installed regressions on 0.2.6

These are known synthetic cases. The reports use the package-private
modules frozen at 6a3d2b2, with no microphone or owner data.

| Replay | Complete | Positive goals | Deliberate refusals | Early visible | First after first part | First after all speech | Last after all speech | Peak packet age |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Short, including 0–300 ms joins | 9/10 | 8/9 | 1/1 | 2 | 3,111 ms | 1,341 ms | 1,561 ms | 185 ms |
| Original Chrome and Qt | 17/20 | 13/16 | 4/4 | 0 | 1,548 ms | 1,548 ms | 1,548 ms | 185 ms |

Times are medians on completed positive goals. In the short series,
the repeated movement, stop and reversal did not complete. In the
original series, five positive goals used scripted consent, q03 and b09
were declined and the frozen evaluator refused the updated list click
description in q05. A separate installed native row probe with explicit
scripted approval showed the requested selection, current index, focus
and verified state. This does not change q05. Local journals under
.local/independent are continuous-1798439483038305400.jsonl and
trial-1798439639066165600.jsonl.

An independent synthetic Explorer document selection took 5,953 ms
from capture for 3,660 ms of speech, one scripted approval and one
effect. The cross-app trial minimized Chrome, launched Calculator,
returned to the owned Chrome instance and maximized it. The two
interrupt probes saw a 15 ms cancellation before dispatch and under
one clock tick after dispatch, with only the already sent tab change
visible. All eleven inert native form cases and five scope changes
passed. The stalled-provider comparison drained the UIA apartment
5,643 ms after cancellation in the old client and 1,013 ms in the
new one. The new client recovered in 42 ms.

The windowed host ran 17 effects with a generated capture device and
simulated hold callbacks. It took 20.047 seconds to reach ready, peak
packet age on the successful turns was 57 ms. The callback for Esc
returned within a clock tick. Queue, device and child-termination
recovery passed. Shutdown during work took 3,188 ms and left no child
processes. In the application-level offline exercise 297 rounds of
socket sampling included 257 loopback listener observations. Switch,
bottom, return and shutdown passed. No operating-system network or
security setting was altered. This is not a trace of every native call
or a physical disconnection.

Chrome showed the correct matching text on a synthetic page 8,484 ms
after capture and no answer on its missing-fact counterpart. This
measurement did not verify the overlay. Three subsequent native trials
failed its 900 ms display check after the correct paragraph became
visible. Two scoped traces with and without an early independent UIA
read showed the exact answer followed by an EVENT_OBJECT_NAMECHANGE
on the browser frame. The first sampled view preceded invalidation
by 109 ms in both trials. The installed candidate can hide the answer
too soon after revealing an off-screen paragraph.

## Limits of the evidence

This is an offline Windows UI Automation agent with a bounded set of
effects. It does not offer general mouse or keyboard control over arbitrary
pixels, faithful segmentation of every utterance, universal application
launch, or reliable answers from unstructured images. Unknown controls
can require confirmation. A click without an observable postcondition
does not establish the requested outcome. Navigation alone cannot answer
a question about a page. An already sent operation can remain visible
after cancellation.

The tests do not establish actual microphone quality, physical F8 or
Copilot behavior, the owner's pronunciation, Bluetooth device routing,
a real session lock or operation on personal profiles. The existing
Windows Settings window was deliberately left alone. No existing key
mapping, driver, protection or personal account was changed.
