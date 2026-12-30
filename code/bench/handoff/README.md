# Intermediate answer before a second effect

This is a lifecycle diagnostic with a known plan. It does not measure recognition,
intent accuracy, owner speech or blind acceptance.

Run on an exclusively reserved Windows desktop with no other input owner.
From the repository root, use one of the following commands.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\handoff\probe.py
$private = Join-Path $env:LOCALAPPDATA 'Programs\Imperio\.local\py\python.exe'
& $private -I -B -X utf8 bench\handoff\probe.py --installed
```

The second command supervises the installed windowed `bin/Imperio.exe`. It
imports the installed host and checks the origins of the modules under test.
Both modes load the disposable Chrome fixture from the checkout. The harness
supplies ephemeral preferences, a synthetic tap through Panel.key, one ingress
packet and the sealed transcript. A substitute inference pool proposes
`read → next`, identifies the current page and matches the exact fixture text
in real passage candidates. No microphone, real models, physical gestures,
personal profiles, desktop screenshots or debugger connection are needed.
The host retains its native input registration, interruption path, GUI event
loop, answer subscription, UIA sessions, timers and postcondition checks.

Each case gets three local documents with equal titles and distinct facts, a
fresh browser process and a separate temporary profile. The external observer
uses the fixture PID, HWND, foreground and caption, its own UIA client, the tab
identities and the active document text. The execution boundary rejects every
operation except inspection of the original visible text and, in the control
only, a single selection of the second tab after the completed display. An
attempt to act in a negative trial is a failure even if blocked. No trial
permits prompts or window discovery.

* **normal** requires the original answer before the second tab and its new
  fact become active. A forwarding observer checks the actual Qt text draw,
  full opacity, sufficient clip, exposed native window, busy state, released
  and flushed capture, the live subscription and a compositor fence. The
  five-second minimum starts at the first qualifying draw. The overlay must
  clear its text and hide its HWND before the dispatch notification and native
  attempt. A later working indicator may reuse the HWND. The trace records its
  visibility at notification separately and rejects reappearance of the answer.
* **escape** injects Esc through Panel.key while the protected text is visible.
  The original document must remain selected.
* **switch** changes to the third tab with an independent UIA selection during
  the display. The caption stays constant. The host may cancel or refuse the
  outstanding step. There must be no selection by the agent.
* **edit** changes the original text node on a local page timer 5.5 seconds
  after load. The source must first have been observed with the answer painted.
  The new text and the same document must be observed before or at retirement.
  The trace distinguishes edits observed during a live session. A native event
  can revoke the display before the concluding evidence check.

The harness stops on a failed condition. Each run writes an exclusive synthetic
JSONL under `.local/handoff/` and prints its location. Times are milliseconds
from the synthetic activation. UIA samples approximately every 90 ms bound the
time of the observed destination, subject to provider and scheduler delays.
Paint and window observations do not prove physical monitor output or human
reading. A pass requires the final clean record as well as all four cases.

## Checkout observations

The same probe from `b84e1e2` ran once on [source 00967b9](evidence/source-00967b9.jsonl)
(checkout HEAD `b84e1e2`, identical `src`) and once on
[source abb3ba2](evidence/source-abb3ba2.jsonl). Both exited cleanly with
four passing cases each. Each control issued one tab selection. None of the
six negative trials issued an effect. The edit trials ended in a refusal,
the Esc and substitution trials in cancellation.

| Case and event, ms after synthetic activation | 00967b9 | abb3ba2 |
| --- | ---: | ---: |
| Normal, verified read | 204 | 157 |
| Normal, first full draw | 344 | 313 |
| Normal, compositor fence | 360 | 329 |
| Normal, cleared text and hidden HWND | 5750 | 5641 |
| Normal, dispatch notice and native attempt | 5797 | 5704 |
| Normal, session verified next tab | 5875 | 5766 |
| Normal, observer saw second fact on second tab | 5875 | 5829 |
| Esc, intervention / answer hidden | 687 / 687 | 641 / 641 |
| Switch, independent selection requested / answer hidden | 781 / 812 | 719 / 734 |
| Switch, observer saw third fact on third tab | 906 | 844 |
| Edit, first full draw | 219 | 297 |
| Edit, observer saw the replacement / answer hidden | 2391 / 5610 | 2297 / 2453 |
| Edit, session retired | 5750 | 2500 |

The first control reused the now-cleared HWND by the time of dispatch.
The second still had a hidden HWND at dispatch. In both runs the observer
saw the overlay disappear with empty text before the attempt and no answer
redraw. Equal timer readings do not establish zero elapsed time.

The first edit trial exposed stale text even though the final check blocked
the selection. The new text was observed while the session was live in both
trials. The interval from that observation to hiding the old answer was
3,219 ms before the active UIA observer checked intermediate evidence and
156 ms afterward. The page mutation itself was not timestamped. These
single samples give no bound on worst-case revocation latency and say
nothing about the lifetime of a terminal answer after a session retires.

## Installed 0.2.17

The [first installed run](evidence/installed-0.2.17.jsonl) used the same
probe with `--installed` against the windowed host packaged from `53ea0ac`.
The preflight SHA-256 of `.local/delivery/release-vepk_zay/installed.json`
matched `7f8173829391cbb5e0ab8a7f56454a8796e91484335a5d6c258f9fa249d9bfdc`.
The process exited cleanly and all four cases passed.

| Case | Observations in ms from activation | Agent dispatches | Final state |
| --- | --- | ---: | --- |
| Normal | Verified read 156, full draw 219, compositor fence 234, hidden 5609, attempted 5656, verified next 5734, observed destination 5797 | 1 | Second tab and its own fact |
| Esc | Intervention 703, hidden 703, retired 828 | 0 | Cancelled on the original tab |
| Switch | Intervention 719, hidden 734, observed substitution 844, retired 859 | 0 | Refused on the independently selected third tab |
| Edit | First full draw 281, observed edit 2422, hidden 2562, retired 2578 | 0 | Refused on the original tab with its new text |

The control kept its answer visible for 5,390 ms from the first full draw.
The HWND was still hidden at the dispatch notification. In the edit trial,
the session was active when the independent observer saw the replacement.
The measured interval from that sample to clearing the overlay was 140 ms.
This tests the installed host with injected decisions and a real browser.
It does not establish how often speech or the planner produces this sequence.
