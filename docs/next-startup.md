# Next startup investigation · 27 December 2026

The original Qt smoke test exited during startup. The Application log recorded an access violation in the repository's embedded CPython 3.12.10 x64. There was no original stack trace. Two separate synthetic processes reproduced the same exception at the same instruction with the same DLL.

| Local time | Process activity | Windows exception | python312.dll RVA |
| --- | --- | --- | --- |
| 21:54:33 | Original smoke test, about 28 seconds after process start | 0xc0000005 | 0x8bc47 |
| 23:40:05 | Headless Qt event loop and TCP sampler, concurrent collection during the first import of the previous UIA adapter | 0xc0000005 | 0x8bc47 |
| 23:40:20 | Minimal two-thread import and collection probe | 0xc0000005 | 0x8bc47 |

DbgHelp resolved the instruction to `subtract_refs+0xd7` at line 491 of [CPython's cyclic collector](https://github.com/python/cpython/blob/v3.12.10/Modules/gcmodule.c#L491), while visiting object references. The symbol file was extracted from the [Python Software Foundation's signed core PDB package](https://www.python.org/ftp/python/3.12.10/amd64/core_pdb.msi). No installer was run. The DLL SHA-256 was `9a0e3435aaa680d868150f87ab3e388ad2eebc22f87e036155c7b4eda8cd2120`.

Both probes ran with Python development mode and fault reporting enabled. The first fault trace placed one thread in collection, another in extension initialization under `perception.py` line 7. The earlier adapter imported three pywin32 modules together. In the reduced probe, the main thread had already loaded pywin32 bootstrap, win32api, win32gui and win32process. A worker imported only `win32ui` from pywin32 build 310. The main thread repeatedly collected generation 1 and yielded while the import ran. GC thresholds were 60, 4 and 8. This process had no Qt, COM client, browser, TCP sampler, audio, model or child process. Its fault trace again showed collection concurrent with extension creation. Windows [loads extension DLLs outside the interpreter lock](https://github.com/python/cpython/blob/v3.12.10/Python/dynload_win.c#L228-L232).

This identifies a sufficient trigger in the old startup path. The historical event alone cannot establish the exact object involved or prove which extension write caused it. No user dumps were read. The intentionally crashing probe is excluded from the test suite.

## Changes and checks

The browser strip, independent observer and focus test now import a small UIA context in `next_uia.py`. They need cached control properties and window identity. The previous adapter also loaded Alpha's screenshot dependency `win32ui`. Next no longer takes that import path. The installed pywin32 package, Alpha adapter, normal GC settings and Windows policies are unchanged.

The COM module's implicit apartment belongs to the main thread. The loader and tab-strip worker separately balance initialization and cleanup. Loader failures cross threads as the exception type name only. The GUI disconnects the input filter on shutdown. It retains replaced capture and session workers until they finish, joining outstanding workers before closing the browser and models. A close request during model load skips opening the browser once loading returns. A blocked native initializer can still delay shutdown.

The speech worker joins its startup timer, owns and closes its two pipes and is attached to a kill-on-close Windows job, as are the separate FLM and browser children. Job protection starts after successful attachment. The short interval between process creation and attachment remains.

The safe regression uses a fresh process, blocks attempts to import the old adapter or `win32ui`, and runs concurrent collection during the first strip lookup. A null handle and deliberately mismatched PID stop the lookup before it can read a window. A separate 30-process series passed 30/30. Five additional headless Qt event-loop trials with the TCP sampler and repeated local UIA client creation passed 5/5. These are isolated import checks. They do not measure real application readiness.

The six automated tests also cover browser startup failure, exit during model initialization, replacing an active capture, a bad worker greeting and an interrupted pipe read. These lifecycle checks use stand-ins and inert child processes. For the real browser and models the separate synthetic Qt smoke test checks the loaded modules and all three direct child exits.

## Follow-up · 28 December

The original six checks did not cover a reader blocked after a successful greeting while a replaced session was draining. An inert child reported readiness and then slept. Closing the host waited until the child exited by itself after six seconds. Closing its buffered input could then raise Windows EINVAL. This was an exit hang distinct from the original collector fault.

In 4af957d the host cancels capture, interrupts the owned decoder before joining pending readers and closes its pipes and process job after they have drained. A replacement gesture alone keeps the decoder. A seventh test uses real session threads and the private pipe with an inert child. The patched isolated copy passed ten repetitions in 1.47 seconds total. Startup still waits for outstanding native initialization. This change does not add a general watchdog for every native API.

```powershell
.local\py\python.exe -X dev -X faulthandler -X utf8 src\test_next_startup.py -v
```

Run the interactive desktop checks sequentially as described in [Next](next.md). See the [trial log](next-results.md) for complete application results.
