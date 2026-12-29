# Offline planning without a foreground target

The [probe](headless.py) runs a diagnostic entry point in installed
Imperio.exe. No gesture, microphone, desktop access or dispatch.
The two CPython processes use [socket guards](check.py), four simulated
denials, a loopback control, temporary profiles and process-local proxies.
The signed language worker has offline flags, loopback and endpoint
sampling. Windows network settings stay unchanged. These observations
cannot establish the absence of all possible native network traffic.

b2101 requests adjacent navigation. b2112 recounts another person's
request. The [wake comparison](../demand_prime/wake-pcm.md) used the
same two published clips with language initially off. This test begins
with a primed service. Any active proposal on b2112 fails the diagnostic.

## Clean installation of 0.2.32

* Verification in .local/independent/offline35a passed. The first
  run offline35b under e4a4a21 stopped at the active proposal assertion
  on the report. Both terminal plans matched. No external observations
  in 178 samples. Both guards installed and workers closed. Local
  folder isolated-offline-djg9gnfk.
* d927c9d retains the failure but finishes the audit and records
  revisions. In offline35c, 165/165 frames arrived, peak age 25.71 ms.
  The expected positive final arrived 805 ms after speech, the final
  abstention 355 ms after speech. One active proposal on b2112 at
  1,472 ms was an incomplete OpenApp for revision 3 while revision 4
  was already current. The older evidence was Wait. The proposal was
  ineligible by revision, tool type and lack of corroboration. It was
  still assigned to the shared draft. No decision or execution thread
  ran. Both interpreter guards passed. No external observation in 181
  samples. Remaining commit at least 1,186 MiB. No surviving child.
  Exit 2. Trace under .local/isolated-offline-zcivqfip SHA-256
  2af31999a2021643b5b0d2be662f0827c092771a795d0763c227f433f9a99e68.

## Separation after 0.2.32

59236b9 keeps compatible evidence within the producer. A short lock
covers the exact ASR revision comparison and shared draft store.
Audio ingestion, cancellation, model calls, report callbacks, UIA
work and event waits do not use that lock. An earlier proposal
published while current can still be present during an update.
The decision path must independently check the live revision and
authorization before use. This does not change model predictions.

[Eight inert tests](../revision/stale_draft.py) passed. An independent
reviewer reproduced four failing scenarios on dd25bf1. At ede786e the
diagnostic records attempted offers as well as shared drafts. It checks
accepted offers against actual publications and compares exact live
input. An active report proposal withheld by this mechanism **still
fails** the semantic test.


## Installed 0.2.33

In .local/independent/installed36, off36 **failed** again (exit 2).
The positive terminal plan arrived 768 ms after the end of PCM.
The report ended in abstention after 357 ms. The internal incomplete
OpenApp for revision 3 recurred, but this time it was rejected.
There were no published active proposals for the report. Both positive
offers were published. The change prevents this stale publication
without curing the mistaken interpretation. No observation or dispatch.

All 165 frames arrived, peak age 25.27 ms. Guards present in both
interpreters, minimum remaining commit 1,136 MiB, 178 samples with
zero external observations. Both workers closed. Local folder
isolated-offline-hhi6hcz3, trace SHA-256
1404674adfa70deecddb366238b58ae5b7e843589169534c7ec768177f8ab35f.


After removal and clean installation, .local/independent/clean36
again failed with exit 2. Same two terminal outcomes after 735 ms
and 386 ms respectively. The producer's incomplete OpenApp proposal
on the third reading was again blocked. All 165 frames arrived,
maximum age 23.81 ms. Both guards passed and both workers exited.
No external endpoint sampled in 184 observations. Minimum remaining
commit just 592 MiB. Local folder isolated-offline-df4xbh1s, trace
SHA-256 e0f97d3f3b3117c7664e950234a372169f8c84ea2632ca04cdf4bfe1691decb0.
