# Pre-activation service identity correction

The original inventory and executable checks passed. The first launch
after acoustic calibration reproduced the 20 selected recordings, loaded
the Host and stopped before the first fixture. It failed the additional
service check in runner.py at line 69. The check required the legacy
runtime/llama-server.exe. The pinned 0.2.25 inventory contains exactly one
possible service, signed/llama-app.exe. The previous condition could not
succeed on that installation. The failing check did not log its subtests,
so no claim is made about other processes during that particular check.
Keep the empty receipts and failure under evidence/startup.

Use service.py in place of continuation.py for the trial and audit only.
Keep the preflight, exact recordings, EXE, original judge, checks and task
order. Verify the pinned inventory, the sole listed service and its file
hash. Require no running service of either name when idle. At every owned
check require one live engine process, exact PID equality, the single
expected name and the exact installed path. Record only check outcomes.
The installed child must show two successful idle checks before startup,
41 owned checks during the series and one idle check after shutdown.
