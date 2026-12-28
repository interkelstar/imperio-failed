# Installed Explorer trial

Run only in an exclusive desktop test interval after auditing the installed 0.2.2 package and exiting Imperio. The first command opens a new Explorer window on an empty synthetic file set and checks the UIA boundary. It loads no models. Run the second command only after a successful preflight. It creates a fresh fixture.

~~~powershell
.local\py\python.exe -I -B -X utf8 bench\explorer\check.py --installed .local\delivery\release-EXAMPLE --preflight
.local\py\python.exe -I -B -X utf8 bench\explorer\check.py --installed .local\delivery\release-EXAMPLE
~~~

The controller checks the current user's MSI version, installed interpreter and source hashes. The local development voice generates synthetic PCM. A separate installed Python process runs the installed recognition worker, engine, retrieval, Session, UIA access and action code. Audio enters Session.feed in real time. There is no physical microphone, activation gesture or human confirmation in this test.

The harness requests a new window for one unique temporary directory. Windows can reuse its Explorer process. The harness requires a new top-level handle, the system Explorer image, stable PID, exact generated title, foreground ownership, a single folder view and a matching item list. A reused tab fails the trial. It queries no address bar, navigation pane, personal folder, other window title or shell history. The UIA root is the child folder view. A provider returning the parent window fails closed. Only the exact synthetic file labels can enter the observation cache. The test removes the global window inventory and supplies the generated folder name as the caption.

The three synthetic names compete for one selection request. Scripted approval applies only to the exact expected item. A guard permits a single SelectionItem.Select through the ordinary execution path. It rejects every other action, including clicks, Invoke, typing and keyboard navigation. A separate UIA client queries the list's aggregate selection before and after the operation. This independently checks the installed session's result against the same Windows provider. The test does not establish safety on unrestricted Explorer trees. Observed latency starts at the first audio frame and includes scripted approval.

The controller reports only counts, times, flags and fixed failure codes. It does not record screen contents. Teardown sends WM_CLOSE only to the verified single-view fixture and removes only its original unchanged empty files. If the harness loses window ownership or cannot confirm closure it leaves the test directory in place to avoid triggering navigation. Windows can retain its own usual shell history for the synthetic folder.
