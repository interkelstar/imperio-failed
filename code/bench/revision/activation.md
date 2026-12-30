# Isolated test window activation on 29 December 2026

The public readiness check on 0.2.33 stopped before any presentation
again at 10:10:58. See .local/independent/resume37/fenready36.txt
and the empty .local/lantern-trial-jzo9ual2/receipts.jsonl.

The clean reinstall of 0.2.33 did not resolve the foreground issue.
After a successful Start launch and shutdown the public setup again
failed at controller.py line 163 at 10:03:48. No speech or action.
See .local/independent/clean36/fenready36.txt and the empty receipt
file in .local/lantern-trial-csdmjmgj. Keep the new Fen set sealed.

At 09:52:32 on 0.2.33 the same public probe failed again at
controller.py line 163 in .local/independent/smoke36/fenready36.txt.
The .local/lantern-trial-fv5zlndy receipt file is empty. No gestures
presented. Installed inventory SHA-256
b7ab2cf8d23ef4ed8fddcd00cfd9fac3316ee71d2b3aa3356808038a240377bd.

After removal and clean installation of 0.2.32 at 09:33:19 the same
setup stopped at controller.py line 163. No presentations. See
.local/independent/clean35/fenready35.txt and the empty receipt file
in .local/lantern-trial-xzn6hagy.

After the 0.2.32 upgrade and successful Start launch the open probe
failed again at 09:12:02 in controller.py line 163. No presentations.
See .local/independent/smoke35/fenready35.txt and the empty receipt
file in .local/lantern-trial-9kdao23v. Installed inventory SHA-256
f7a7e5f4673a194921df0c5ca8cf06e3435b88ca32fe6af41acc37697e66d7ef.
The independent Fen audio trial remains unopened. Do not equate
the other installed PCM probes with a visible foreground action.

After the 0.2.31 upgrade, Start launch and clean exit the new public
probe failed at 08:10:51 in controller.py line 163. No presentations.
See .local/independent/smoke34/fenready34.txt and the empty receipt
file in .local/lantern-trial-asdf8utl. The installed inventory digest
was b3cf9cab24b2d285e08dc4d9219edc747f7e19a11ea188c68c8af89ef9cf58ae.
Do not grade a task or consume the blind test from this state.

The setup check on released Cirrus fixtures stopped before speech
at controller.py line 163 on installed 0.2.30, both before and after
the clean installation. The local directories are lantern-trial-sjz38h76
and lantern-trial-g9hwl_02. The latter has a zero-byte receipt ledger.
Keep the independent Fen protocol closed. No grant can be assumed
from the ability to launch and observe the app's own settings panel.

At 07:36:31 the fresh Chrome setup on released material failed again
at the same line, after the device job exited. The .local/lantern-trial-900tadvo
ledger is empty. The .local/independent/follow34/fenready.txt log
records the controller failure before the first presentation.

At 06:17 the Win32 harness could open the frame. At 06:23 two
new pairs of test windows under .local/independent/tree33g and
tree33h failed before a review. There were no attempted effects.
The trial with the new event loop does not yet resolve the first
postcondition timeout. The independent blank Qt source in earlycard33
also failed to become foreground. The separate Chrome preparation
retell33c failed at controller.py line 163 before speech.

At 06:25 in tree33i, the child itself reported WM_ACTIVATE,
WM_SETFOCUS, a visible enabled root and no minimization.
GetActiveWindow identified the new window. GetForegroundWindow
remained the old window throughout all samples. UIA SetFocus
returned but the checked [SetForegroundWindow](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setforegroundwindow)
request returned zero. See the [fixture](expand_window.py).
A separate activation of the uniquely identified synthetic frame
using Computer Use returned "failed to activate captured window"
twice in tree33j and k. No clicks, key presses or captures of
other apps. The session later reported connected and unlocked.
The cause of the Windows refusal is unknown.

The separate foreground attempt in tree33m acquired the child control
via process, HWND ancestry and UIA identity. The only request was
SetFocus on the focusable Tree itself. It also returned normally
and zero of 39 samples identified the trial as foreground. No root
request or native fallback ran in this arm. The product guard stood.

[separate.py](separate.py) runs the private test Python via a fixed
STARTUPINFO desktop, non-inheritable handles and a lifetime job.
A random [desktop object](https://learn.microsoft.com/en-us/windows/win32/winstation/desktops)
has no switch rights on the creator handle and is never made visible.
The runner checks its name in the worker and the fixture. The input
desktop must remain Default and no desktop setting changes.
In separate33a, foreground was null on all 80 observations although
the child reported an active window. In separate33b a single
native request on that empty desktop failed too. No further work,
no foreground emulation and no score. This setup cannot measure
a visible effect on the user's display.

Run one owner per trial. Commands are for a developer on a test
machine. The separate control is expected to stop at the guard.

```powershell
& .\.local\py\python.exe -B -I -X utf8 bench\revision\separate.py --test tree --live
```
