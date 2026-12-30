# Installed speech and proposal diagnostic

This is a non-actuating replay of the public [Cirrus](../cirrus_holdout/protocol.md)
archive. It neither consumes nor scores a new acceptance bank.
The installed subject is 0.2.30 from
`685d5d4e604ef92e13cb1ae9e353d27c244d0a5e`, inventory SHA-256
`b14f371112257cc477322123c41c2a86afb9e345265e36609f1e3f33e47461b5`.
Use an exclusive model window with Imperio closed. The final command
accepts only the directory printed by a completed run.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\hypotheses\replay.py --check
& .\.local\py\python.exe -I -B -X utf8 bench\hypotheses\checks.py
& "$env:LOCALAPPDATA\Programs\Imperio\.local\py\python.exe" -I -B -X utf8 bench\hypotheses\replay.py --run
& .\.local\py\python.exe -I -B -X utf8 bench\hypotheses\replay.py --audit .local\hypotheses-<number>
```

## Input and ownership

- The first two commands use only public records and test doubles.
  The live command uses the installed private interpreter and installed
  application modules. No desktop EXE, tray, activator, UIA observer,
  active-window lookup, device, hotkey, playback or executor runs.
  The imported action definitions require the QtCore event filter type
  and UIA type library. No filter, application or provider is created.
- Check the Cirrus seal, trial manifest, receipts, renderer and every
  clip's metadata. In a separate development process the original Piper
  code reconstructs every qualifying and rejected take. Match raw and
  padded SHA-256, sequence and length. Use all 24 takes in deck order,
  2,527 packets in total. The historical dependency b2107 had a clip
  but no playback. No examples, audio files or commands from the owner.
- Verify every installed file before imports of subject code, recheck
  source, host and signed service on exit. Hold the input-owner mutex,
  reject competing hosts and services, check owned service path, retain
  child lifetime jobs and sample the host and model children for external
  connections. The host rejects non-loopback inference via a Python audit
  hook. Sampling cannot rule out every transient socket.
- Follow Direct startup order with the desktop Worker, automatic Engine,
  screen encoders and PRIME. In the pinned next_giga.py, Worker starts
  the private interpreter with --desktop and two pipes. serve(True)
  warms with zeros and reads a signed length and payload on stdin.
  The CPU model receives those bytes. There is no sound input API
  in this path. Check decoder-bound packet SHA-256 separately from
  zero-only right context added by finish_window after release.
- Use a fresh Session per clip, invalid zero window IDs, no history,
  only a browser type or a neutral enabled checkbox in memory.
  Only _listen and _infer run under the original exception handler.
  Block session startup, observation, focus validation and execution.
  Observe speech and draft assignments, decoder replies and flush.
  Require zero sent and completed actions and an empty job queue.
  Forget model state after each clip. Preserve incomplete logs on faults.
  No restart, alternate transcript injection or manual correction.

## Timing and interpretation

Start a monotonic clock before the two session threads. Deliver signed
16-bit mono 16 kHz PCM at absolute deadlines **ending** each 40 ms
interval. Never prefeed the first packet. Release after the last padded
packet. Report delivery lag and packet age separately. Keep the 850 ms
ingress guard and flag scheduler lags of a frame or more. Record actual
release and flush times. Time out after 30 seconds from release.

All timestamps are milliseconds from the same clock origin. End of
speech means the unpadded synthetic waveform end on the presentation
timeline. A proposal is early only if published strictly before that
end and release, with matching speech key and acoustic epoch at that
instant. Active excludes empty, wait-only and stop-only proposals.
Keep early mistakes and obsolete revisions in the ledger. First-any
includes every proposal, first-active and first-complete require a
current publication. Neither measure establishes permission to act.

Final readiness requires the latest sealed speech and current epoch,
no lost guard, flush and a complete proposal with that speech key.
Use the latest of the three publication times, including in the case
of reuse of a compatible unsealed result. Report empty proposals,
indirect vetoes and missing outcomes separately. Retain all denominators.
Timing summaries use available observations only with counts, median,
nearest-rank p90 and maximum. Missing output is never a successful refusal.

Compare normalized word lists and exact ordered tool categories after
the run. Read is required for answers, tab alone is insufficient.
The Qt disclosure uses a button and then a choice. Keep 16 self-contained
positives, four history-dependent requests, three withdrawals or reports
and one absent source separate. The missing-source request is genuine
but impossible to ground here. Do not penalize a proposal as an input.
An exact category sequence cannot prove a particular target, a
correction between two targets of one type, a valid approval, a shown
answer, visible latency or task completion. Full policy checks, concurrent
UI work, screen grounding and physical activation remain unmeasured.
