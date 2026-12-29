# Ripple · prospective installed trial

The SHA-256 of seal.json binds the twenty requests, exact fixtures, controller
and judges. Reveal them only after the subject is frozen. This is a new
trial. Do not mix its results with the Gale or earlier scores.

## Subjects and scope

Use the native 0.2.27 installation on the exclusive test desktop. Check the
trusted inventory digest, every installed file in the supervisor, then the
subject sources, binaries and signed service again inside Imperio.exe. Check
that there are no other llama-app.exe or llama-server.exe processes before,
during or after the run. During inference require the exact owned PID and
executable. Use the existing single-owner mutex, service checks, package
guards, process cleanup and fail-closed synthetic controller. No microphone,
physical input, real profiles, system actions or network services.

Run the five fixture probes before speech. Present each eligible utterance
once with its assigned synthetic chord and actual paced PCM at Session.feed.
The installed resident Host keeps its usual speech, UIA and model paths.
Do not pass the expected source, task or timing boundaries to the runtime.
Do not revise the cases in response to recognition, proposed steps or errors.
Stop on loss of scope or identity. Keep any partial ledger and technical
failure separately. Check termination before releasing the desktop.

## Coverage

Fifteen Chrome requests use three new five-tab catalogs and local two-column
article layouts. The pages contain ordinary titles and no telemetry.
In two requests an editorial title change follows the first visit by 380 ms.
Use the original independent native caption and UIA sampler, hit tests,
ordered position changes, full strip, document identity and observer gap
limit below 500 ms. Require both caption versions and the same document on
the dynamic visits. Use no browser approvals. A switch on a compound goal
only counts when the final requested motion or exact verified paragraph is
also present. A bottom goal needs 100 percent and the last paragraph hit.
An answer needs the real visible scope, correct paragraph, exact verified
sentence and stable overlay through the 900 ms sample.

Five requests use a new disposable Qt splitter with a sidebar, a current
selection preview and a grid of switches. Two independent layouts begin
with the list either exposed or hidden. The child knows the panel data
and never sees the expected requests. Only that child's path differs from
the original board observer. Preserve the Gale narrow approval gate for
the exact next reversible transition, its approved operation and operand,
the original live input and focus checks and the independent Qt and UIA
receipts. Count those scripted reviews separately. Any wrong attempt or
extra effect fails. Never accept a selection of a hidden list item.

Three chains span seven gestures, including a return followed by a question
and a change of destination on a separate gesture. A chain shares a real
foreground profile and the Host's own history. Require matching document,
tab IDs and versions, selection, scroll and order at the boundary, before
activation and at the initial sample. Only continue after a successful
predecessor. Failed dependencies are failures in the twenty-task score and
are explicitly marked unpresented. Never fabricate prior actions or history.
Use a new fixture for each independent request or chain. The whole Host
remains resident between gestures.

The deck predeclares requests describing an unnamed destination by function
or content, and revisions including cancellations. These strata can overlap.
There are five utterances with at least sixteen words. Retain the strict
negative criteria for deliberate abstention, exact normalized final speech,
the same observable state, no attempt, answer or action and complete audio.
An error, silence or unseen change cannot earn abstention credit.

## Audio and timing

Both frozen Piper voices have ten requests. Produce the entire bank before
opening the scored Host. Use the original voice and configuration digests.
Start at seed 821704. For each voice and seed run one separate development
child on the remaining requests in the original order. Each request gets up
to 24 candidate takes per seed. Take the first complete single output chunk
whose longest internal quiet run is at most 300 ms. Shorten the base length
scale by .02 per candidate down to .80, restarting every eight attempts.
For utterances containing commas, keep those commas for the first eight
candidates and omit them for the next sixteen. Do not change any words.
Only entirely unqualified requests may advance to the next seed, through
821723. Stop if the bank is incomplete. Record rejected candidates, the
first qualifying waveform, internal quiet intervals and the padded hash.
Rerender in full before presentation and demand exact metadata and hashes.
No recognition-based choice, concatenation of separate takes, speed edits,
inserted gap, prefix marker or scheduled pause.

Use 16 kHz mono signed PCM. Mark a 10 ms frame active at RMS above 100.
Trim only outer quiet frames and pad to a whole final 40 ms packet. Store
the start and duration of each internal quiet run relative to trimmed
speech. Report longest-run bins of 0, 10–90, 100–190 and 200–300 ms,
including empty bins and the actual exposed counts. A zero indicates no
full quiet frame at this threshold. These runs describe the synthesized
waveform. They do not prove a semantic clause boundary or human prosody.

Keep the 850 ms packet-age cap, actual frame counts, independent observer
times, final speech comparison, proposed plans, refusals, attempted effects,
verified checks and separate timing for the end of speech. An early success
requires an independently visible effect before the end of the utterance
and full final success. Count early plans separately. Report mis-selections
and extra effects even on failed or withdrawn requests.

## Run order

Use native PowerShell in the repository root. Supply the trusted inventory
path and digest, reservation digest, and the printed probe and trial
directories. Verify each exit status before the next stage.

```powershell
$dev = '.local/py/python.exe'
$installed = "$env:LOCALAPPDATA/Programs/Imperio/.local/py/python.exe"
$test = 'bench/ripple_holdout/trial.py'
& $dev -I -B -X utf8 $test --check $seal
& $installed -I -B -X utf8 $test --probe $inventory $digest $seal
& $dev -I -B -X utf8 $test --prepare $seal
& $installed -I -B -X utf8 $test --trial $inventory $digest $seal $probe
& $dev -I -B -X utf8 $test --audit $trial $seal
```
