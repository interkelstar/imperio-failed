# Unified Live · 18 December 2026

[Session timeline](journeys.html) · [Synthetic event records](journeys.json) · [Previous desktop checks](desktop.md)

## Try it safely

Open Run.cmd, select Russian and Live · ассистент, wait for the local models, then open Try-Live.cmd. The helper opens a disposable Atlas Workshop. Hold F8 in that window. Ask “Мне хотелось бы зайти в настройки и включить звуковые эффекты”. Approve Preferences and Sound effects only if intended. Verify the final check mark. Try “Зайди в параметры и включи звук, хотя нет, лучше включи сетку” in a fresh window. Check that sound stays off.

Try-Vision.cmd opens a local bitmap with prices. Ask “Какой вариант здесь самый дешёвый и сколько он стоит?” The static example should yield Meadow at $18. The automated test replaces the picture with different prices. During a task, press F8 again to redirect it. Esc first starts a clean interaction. Release ends capture only. A replacement discards pending effects. It cannot undo delivered ones.

## How it works

The streaming recognizer, second decoder, UIA observer and early tab path still operate independently. A stable draft with at least three words can start a local FastFlowLM proposal. Each window has one speculative slot, at most three draft jobs and a minimum 1.35 s between starts. A job may ask a follow-up grounding question. Busy slots reject further drafts. The active controller accepts only a matching normalized request, UI version and completed history within the same session and window. Stale work loses authority. The model service remains serialized. A stale inference can finish on the backend and delay another model call. It does not own the audio, observer or deterministic dispatch threads.

After speech ends, the planner chooses a single typed operation on a current visible element, an information request, a terminal state or abstention. Name-based grounding from the existing agent can supplement the numeric ID. Every inferred action gets an individual approval. The runtime validates state and pattern, re-reads the element and checks the outcome. Selection requires selected state, toggles require the requested state and scroll requires a directional change. Opening a panel requires newly observable content or a confirmed window transition. This last predicate is weaker. It cannot establish the meaning of arbitrary content. A model's completion claim is advisory. Benchmarks independently inspect the final checkboxes, selected tab, page title, folder selection or answer.

The observer and planner continue across up to 24 effect slots within a 130 s task budget and a maximum of five window cycles. A provider call already in progress may outlast the deadline. Repeated semantic effects on the same target are blocked within a window. An unreviewed model proposal never acts, even for an apparently harmless label. Automatic speech-corroborated tabs and vertical scrolling keep their earlier checks. The safe early path remains limited to tab changes. Other inferred actions wait for final speech. Structured field writes still require an explicit supported form and an empty named target.

Explicit corrections can replace a remaining sequence. Longer self-corrections with matching positive replacements can take the reviewed model path. A fresh press within an active same-window request transfers up to 400 characters of the last utterance and six completed steps. An unrelated request can ignore this context. No durable conversation memory is kept. Negation, ambiguous restarts, mixed-language recognition and implicit references remain fallible. Stop words are conservative. Use Esc for immediate cancellation.

A reviewed Invoke can arm a two-second transition window. A new directly owned window or a new process directly spawned by the source may be offered. An additional review is required before reading the destination. Ordinary application switches, pre-existing windows, brokered transitions and arbitrary processes do not qualify. Physical input still takes priority. A process relationship is a constraint, never permission.

The planner can request text-based answering or a local visual answer. Missing evidence can trigger a window image even when continuous pixel monitoring is disabled. Active images are checked against the current tree, luminance version and a fresh full capture before displaying an answer. Visual output cannot authorize a click. Protected or incomplete trees can make the image unavailable. The existing AMD modes remain separate. No runtime, driver, keyboard or Windows protection changes were required.

## Browser and system providers

The Chrome test uses a new profile and local HTML with randomized buttons and checkboxes. A delayed section appears after activation. The page writes its own state into the title, independently of UIA. No browser debug port, extension, network service or external page is required. File Explorer uses a temporary folder. The browser test is Windows UIA control with a DOM-based outcome check. A future opt-in [activeTab extension](https://developer.chrome.com/docs/extensions/develop/concepts/activeTab) could expose richer document structure after a user gesture. [Chrome's remote debugging policy](https://developer.chrome.com/blog/remote-debugging-port) also favors isolation. No global debugging was enabled.

Windows Settings and Calculator were separate read-only capability probes. The foreground frame could belong to ApplicationFrameHost while an embedded child belonged to the target process. Settings returned 76 UIA rows, 29 supported controls and one edit. Calculator returned 49 rows and 33 supported controls. The local model selected READ using anonymized roles in both cases. The tree stayed stable. These probes do not demonstrate voice execution in Settings or a correct numerical answer. No settings controls were invoked.

## Reproduce

Close Imperio and avoid physical input during foreground tests. The scripts use wall-clock synthetic Piper Russian or SAPI English audio. They create temporary windows and accept only the expected sequence of synthetic approval labels in their own foreground process or isolated fixture. The test harness can request initial focus on a newly launched fixture before audio starts. It must not restore focus during a task.

```powershell
.local\py\python.exe -X utf8 src/semantic_check.py
.local\py\python.exe -X utf8 src/live_safety.py
.local\py\python.exe -X utf8 src/effects_check.py
.local\py\python.exe -X utf8 src/journey_check.py
.local\py\python.exe -X utf8 src/web_journey.py
.local\py\python.exe -X utf8 src/system_check.py
```

Only run src/journey_report.py after checking the timestamps and contents of all twelve synthetic records. It replaces the tracked report. The optional system probe can bring Settings and Calculator to the foreground. It records counts only.

## Results and limitations

The linked evidence contains the latest validated trial per case, assembled across runs. All 12 reached the independently checked end state. Three needed no approval (tabs, edit and image). The other nine used 19 scripted reviews in total. Human approvals and live microphone trials numbered zero. Neither the aggregate nor the small held-out example estimates general reliability.

| Case | Independent outcome | Scripted reviews |
|---|---|---:|
| lab | Preferences then Sound effects alone enabled | 2 |
| new | Indirect Russian wording led to Show grid alone | 2 |
| holdout | A new request for night mode selected Night theme | 2 |
| revise | Russian self-correction left sound off and grid on | 2 |
| follow | Replacement press cancelled the first request and enabled only grid | 2 |
| child | Directly launched helper had Captions enabled | 3 |
| dialog | Separate owned dialog had Captions enabled | 3 |
| tabs | Five verified tab changes ending at Calendar | 0 |
| edit | Early Calendar followed by revised Notes and Home | 0 |
| image | Revised bitmap answer contained Harbor and 12 | 0 |
| chrome | Line numbers checked and document title updated | 2 |
| explorer | Science alone selected without opening | 1 |

All timings below are offsets from session construction unless marked relative. In lab, semantic inference began at 1557 ms, capture ended at 4281 ms, and the two effects were verified at 7152 and 8643 ms. In tabs, four changes were verified before capture ended at 5818 ms and the fifth at 6218 ms. In edit, the first change was verified at 1694 ms and the corrected sequence finished at 6215 ms. Chrome finished both effects 4578 ms after capture. Explorer selection took 4664 ms after capture. The bitmap answer finished at 11758 ms, 6383 ms after capture. The bitmap changed before the final visual inference. Earlier retries also showed that enabling observation can itself cause invalidation. Do not equate every version change with a real image replacement. Model planning still takes seconds and final recognition can invalidate partial work.

Failures during development included mismatched action types, an image question classified as impossible, an empty child fixture caused by a second layout, and foreground acquisition failures following Windows Settings. The initial-focus helper was added for isolated tests only. After one foreground failure the remaining tests were run separately. The lab trace records a correct checked state followed by an unhelpful abstention message. The UI now reports the count of checked steps and the unresolved next step. A successful state check does not imply flawless dialogue. Randomized control order, speech variations and other providers can still lead to wrong proposals. Reject unexpected labels. No changes were made to the user's keyboard mappings or installed inference runtimes.
