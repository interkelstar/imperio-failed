# Answer invalidation and monitor placement

Before a result can be painted it belongs to its original source
monitor. Registration failure, uncertain geometry or a different
monitor at paint, acknowledgment or a later check invalidate it.
See [answer_display.py](answer_display.py) for eight controlled
tests with display doubles. These do not exercise physical monitor
changes, hotplug with identical identifiers or real mixed DPI.

[answer_events.py](answer_events.py) registers a temporary event
listener **only on its own process and thread**. Two hidden static
windows and one hidden child window receive synthetic accessibility
events. The test checks delivery through the native message pump
and the actual callback. There is no foreground request, display,
user input, personal data or reread of the UI tree.

On installed 0.2.33 the first attempt failed to import win32api in the
test without pywin32_bootstrap. Once fixed, all six real events arrived
in name37b. Three name changes left stale content eligible. One was a
virtual child on the source, two were events on a descendant HWND.
Four additional direct callback checks failed. The development change
passed all six real events and nine callback cases in name37c. This
proves invalidation on delivered signals within scope. The fixture
does not measure whether real pages emit such signals. A noisy provider
can dismiss an answer unnecessarily. An undisclosed change or one
between observations can still go undetected.

Run with an isolated development or installation interpreter.

```powershell
& .\.local\py\python.exe -B -I -X utf8 bench\revision\answer_events.py --native
```
