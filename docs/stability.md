# Foreground identity and interruption latency

## Foreground trace

A minimal probe invoked real controls in disposable Windows dialogs without the overlay, speech or model server. It sampled the foreground handle on a separate thread every ~0.5 ms. Times in this table are approximate sampled intervals, relative to the start of each probe.

| UIA target | Start call | Child foreground | Root foreground again | Call returned |
| --- | ---: | ---: | ---: | ---: |
| Font checkbox | 112.1 | 113.6 | 114.9 | 121.1 |
| Color button | 68.2 | 70.0 | 71.1 | 75.8 |
| Font checkbox | 93.3 | 95.4 | 100.6 | 103.0 |
| Color button | 65.5 | 67.3 | 68.1 | 72.2 |

In all four transitions the foreground briefly became a native Button in the same process, with IsChild true and GA_ROOT equal to the original dialog. No switch was sampled in two WinForms tab probes. Comparing the exact foreground HWND falsely rejects these transitions. This reproduces a failure mechanism independently of Qt. It does not explain every historic interruption.

The new scope check accepts that child and rejects a different PID, an owned top-level popup, a separate top-level window and a missing foreground. Those boundary checks passed on actual window handles. There is no grace period, focus restoration or retry of a dispatched action. User input still cancels work.

## Repeating a request after cancellation

[Interruption samples](interruption-samples.csv) use the same synthetic English library request in a WPF window. The fixture checks the page after the approval. Prewarm once per trial before the first request. No extra prime between cancellation and replay. The clock restarts at the second simulated press. The action time is relative to estimated signal end using the [transfer protocol](transfer.md). These are small samples with automated approval and no physical microphone.

Previously abort terminated the shared FLM process. The worker leased that process for the entire loop, including approval waits. In two of three interrupted trials it reused a terminating engine and failed with RuntimeError. One of those had already reached the page. A third waited 7766 ms for the lease, even though final speech was available at 2056 ms from press. Its first verified change came 6817 ms after signal end. Another preliminary immediate replay terminated before the old harness could score it. It is excluded from the instrumented series.

| After fix | Successful | First verified change after signal |
| --- | ---: | ---: |
| Warm control | 1/1 | 447 ms |
| Esc at approval and 400 ms pause | 2/2 | 446, 414 ms |
| Esc at approval and immediate replay | 1/1 | 1358 ms |
| Esc during inference and immediate replay | 1/1 | 422 ms |
| Replacement at approval without Esc | 1/1 | 418 ms |
| Explicit unload before press | 1/1 | 787 ms |

The five replacement requests reused the same server. Median 422 ms, four within 500 ms. Esc handler return took 0.97 to 1.66 ms. This measures session invalidation, not model shutdown. The cold request showed the page at 1884 ms from press while the inference lease was ready at 6351 ms. The full task still took 7604 ms. Do not compare lease request timestamps across versions as if they were the same phase. The new planner leases only when it needs inference. A slow pending inference can still delay another generative request. A separate deterministic test blocks the server, cancels running and queued requests, verifies direct lookup still works and checks cancellation during startup and explicit unloading.

## Cross-application replay

[Raw samples](stability-samples.csv) include case IDs, PCM hashes, first observed change, recognition times, actual approvals and checked states. Compare only matching clips from the final run of [the prior benchmark](transfer-samples.csv). Failures never count toward the 500 ms target. The two environments have different activation semantics and must not be pooled.


**Input desktop.** The first 15 of 16 planned cases started. All 12 previously successful cases among those 15 still completed. Both the color and font cases that previously stopped on focus checks now passed. No focus cancellations occurred. This yielded 14/15 completed, 10/15 completed within 500 ms and a median 459.5 ms among completed tasks. The previous version on the same IDs achieved 12/15, 8/15 and 464.5 ms. The two WPF requests immediately following those dialogs fell from 5603 to 458 ms and 5343 to −205 ms. The calendar command still hit a false negation after the first step. Neither the negation check nor the confirmation requirement was relaxed.

Windows then stopped granting foreground to newly launched test windows. Case 7 did not begin. The attempted reverse series, a separate stale-state test and the live portion of the foreground sampler also could not acquire their initial target. No global setting or synthetic input was used to force activation. These are fixture setup failures, distinct from losing a bound target during a request. Counting the missing case as unsuccessful gives 14/16 complete and 10/16 within 500 ms for the scheduled foreground series. Full foreground repeatability remains unverified.

**Separate desktop.** The test-only isolated_check.py creates a temporary Win32 desktop without switching the user's desktop. There is no system foreground there. For this test only it substitutes the active HWND from the fixture thread via GetGUIThreadInfo. The harness still verifies the spawned PID and expected approval sequence. This exercises actual controls, recognition and model inference but cannot validate foreground behavior on the input desktop. Of 16 reverse-order requests, 14 completed. The median was 3458 ms among successes. None met 500 ms. Several UIA calls added seconds between approval and verification.

The slow provider exposed a timing dependency in the map task. Previously the optional follow-up recognizer ran only if the UI had already changed by the time the final decode finished. Allowing revision after approval instead made the map task succeed in the isolated recheck. The corrected transcript arrived at 4853 ms before the UI change at 6658 ms. Further actions still require actual verification. The initial foreground series predates this last scheduling change. The CSV keeps rechecks separate.

## Reproduction

Run from the root with the tray app closed. Use a user-launched PowerShell 7 terminal and allow the fixtures to keep focus. The tests replay synthetic PCM. A failed initial foreground check should be investigated separately from command accuracy.

```powershell
$python = '.local/py/python.exe'
& $python -X utf8 src/pool_check.py
& $python -X utf8 src/focus_check.py
& $python -X utf8 src/interruption_check.py control pause review pause inference replace cold
& $python -X utf8 src/transfer_check.py 8 10 2 5 13 12 11 14 15 9 3 6 0 1 4 7
& $python -X utf8 src/transfer_check.py 7 4 1 0 6 3 9 15 14 11 12 13 5 2 10 8
& $python -X utf8 src/isolated_check.py 9 1 5
```

The timing report accepts foreground, isolated, before-interruption and after-interruption JSONL paths, an output directory and an optional isolated follow-up JSONL. It checks hashes against the existing transfer CSV. New synthesis may produce different hashes. Use the same cached PCM throughout.

## Standby regression

The tray warm-up test took 9250 ms. Working sets were 221 MiB before warm-up and 749 MiB plus 4402 MiB for FLM when ready. Together they used 0.094 CPU seconds over ten seconds. With the test timeout shortened to 12 seconds the process exited at 12.9 seconds and the host dropped to 291 MiB. Production still uses 90 seconds. This test did not load the optional second recognizer.
