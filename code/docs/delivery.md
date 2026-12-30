# Imperio for Windows · delivery state

## Resumption

Read the owner's FINAL PRODUCT DELIVERY brief at
`C:/Users/kelstar/.codex/attachments/9beb6399-8d4d-49a6-83db-b22a3055f9ca/Pasted text.txt`.
The goal is active in the Codex thread. Work locally on prototype/next.
The starting point of the desktop work was a9d1f61. Keep the older Alpha
and Next entry points intact. Preserve local history and user data.
Use native Windows, PowerShell and the project's .local/py/python.exe.
Do not publish. See [AGENTS.md](../AGENTS.md) for boundaries.

The laptop reports Windows 11 Pro x64 build 26300, HP OmniBook X Flip
14-kc0xxx, Ryzen AI 7 445 with six cores and twelve threads, Radeon 840M,
NPU Compute Accelerator Device in OK state and 24,439,604 KiB visible RAM.

## Current state · 29 December 2026

**0.2.33 is installed. No independent pass. Keep it closed outside isolated trials.**
Start with the
[delivery record](desktop-delivery-results.md) for the independent
tests, unexpected actions and capability gaps. [Earlier work log](delivery-history.md)
contains the chronological development evidence and [source review](delivery-history.md#reference-check).
Check [installation](installation.md) for active media and package history.
Only one host, model stack and input owner at a time. Never use personal
profiles, documents, microphones or real user keys for development.
The [interface](interface.md) describes the tray, gestures, settings
and the owner-only physical checks.

### 10:09 local · delivery assessment B

The requested product is not ready. Installed build 0.2.33 from
d686acb, media in .local/delivery/release-53we1y34/setup. Both
ordinary [launch checks](desktop-engine.md) finished after the clean
install. No host or model process left running, no sign-in startup.
The [offline run](../bench/offline/headless.md) reproduced the
internal error and low commit reserve. See [installation](installation.md)
for the post-removal inventory, archived media and retained reference.
No source or packaging changes since the build.

The [decision record](desktop-delivery-results.md) separates visible
observations from disabled-actuator comparisons. Do not mark the
goal complete or grant the rejected classifiers permission to act.
Keep the focus guard. Before using the independent Fen reservation
require an actual successful open Chrome and Qt setup on the
interactive desktop with synthetic data. The old acceptance, audio,
input, and UI tests cover different subsets on different releases.
No microphone, physical key or personal-profile test by the agent.

### 10:04 local · 0.2.33 removed and cleanly reinstalled

The [clean installation](installation.md#removal-and-clean-install-of-0233)
passed. The subsequent [foreground setup](../bench/revision/activation.md)
stopped at the same guard before speech. No scored gestures and no
authorized substitute for live postcondition checks. Keep Fen sealed.
The [paired replay](../bench/folio/pair33.md) verified zero stale stores
and 57 rejected proposals. Same four of eight hits, median 3,345 ms
after speech to reach the correct candidate on those hits. No early
current active proposal on either installation in this replay.

The independent [speech contrast](../bench/standing/results.md) found
31 confident mistakes out of 140 pairs even with exact annotated
candidates, including 26 false rejections. Do not deploy it. See
[delivery blockers](desktop-delivery-results.md#why-the-delivery-requirement-is-still-unmet)
for the alternatives tried and the distinct failures. The product
goal remains unmet. No authority change.

### 09:56 local · 0.2.33 installed

The [upgrade](installation.md#installed-upgrade-to-0233), both
[launches](desktop-engine.md) and 413 inert checks using installed
modules passed. The [browser setup](../bench/revision/activation.md)
stopped at the foreground guard. Fen remains sealed. The [offline
test](../bench/offline/headless.md) again detected an internal action
proposal for reported speech, this time withheld before publication.
The [paired Folio run](../bench/folio/pair33.py) has exclusive use of
the installed models until shutdown. Run the separate [contrast
test](../bench/standing/protocol.md) only after that. The training,
implementation and protocol were frozen before disclosure at 98ac005.
fc09808 fixed an import conflict before fitting.

### 09:46 local · 0.2.33 frozen at d686acb, build in progress

The [Folio diagnostic](../bench/folio/results.md) finished 4/8 with
exact primary speech on all eight questions. The post-reinstall
[foreground check](../bench/revision/activation.md) failed again.
An [offline diagnostic](../bench/offline/headless.md) found an
obsolete active proposal on a reported request. The product now
retains old witnesses privately without publishing stale proposals.
No change to the model. The same test will count even unpublished
active proposals. The new [regression test](../bench/revision/stale_draft.py)
fails in four cases on the previous host and passed on 59236b9.
745 source checks passed. See [installation](installation.md) for
the archival of the older 0.2.25 through 0.2.27 cabinets.

### 09:30 local · installed 0.2.32 after the removal and clean install

The [removal and reinstall](installation.md#removal-and-clean-install-of-0232)
passed. The package and source are unchanged. No live app, keys, microphone
or owner data in the independent [Folio diagnostic](../bench/folio/protocol.md).
The agent running it has exclusive use of the installed models until exit.
No external authorization or product permissions have changed. The new
clause alternatives both failed, waiting for the independent recount.

The [last five scored EXE trials](../bench/revision/last_five.md)
through 0.2.29 completed just 23 of 88 presented positive tasks and
none had a visible effect during speech. The 0.2.32 [foreground
attempt](../bench/revision/activation.md) returned the same failure
as in 0.2.30 and 0.2.31. Do not spend the sealed Fen set without
a successful isolated public preflight. The installed [PCM wake
comparison](../bench/demand_prime/wake-pcm.md) preserved speech and
cut more than three seconds on two paired positive comparisons but
still finished multiple seconds after the end of the utterance.
The minimum remaining system commit in that run was 491 MiB.

### 09:10 local · installed 0.2.32

[Upgrade](installation.md#installed-upgrade-to-0232) and audit
complete. Run the installed launch, foreground, encoder parity,
shutdown, recovery and replay checks separately. The 960 annotated
training rows were frozen by e737732 before test disclosure 324f590.
An independent review identified standalone separator subwords.
Before fitting, tokenization alone found missing word boundaries in
408 of 1,084 Russian encoder inputs. After alignment at 9af861a,
zero were missing in either encoder. The predefined gates stand.

### 09:05 local · memory reserve during recovery

Source dd25bf1 frozen for 0.2.32. Building under
.local/delivery/release-su3ld_pp. All 745 source checks passed in
status35d. [Recovery](../bench/revision/mapping.md) hit two memory
stops. Both paths passed with mapped vocabulary tensors and a shared
Unigram model. Check the installed recovery with the unmodified
worker paths, repeat [vector parity](../bench/revision/lexicon.py)
against 511fd3e79a104276baf5000ab70dadc165eb1eeb8244f2d56a320871f4c5e5e0,
then replay the installed [speech wake](../bench/demand_prime/pcm.py)
with inventory digest and frozen source. Keep Fen sealed unless all
ordinary foreground preflights recover. Do not waive focus.

The [structured word tags](../bench/revision_roles/results.md)
failed on fresh speech text. Neither model qualified. A separate
[interval study](../bench/clause/protocol.md) is frozen at 4b97474
before disclosure. Wait until both remaining training banks are
frozen, then independently release the reserved test at 40d4aae.
No new runtime permissions or word rules.

### 08:46 local · speech-triggered wake in development

The independent [Strata study](../bench/strata/results.md) on installed
0.2.31 found 10/18 exact positive function sequences, 0/6 repairs and
3/6 active controls. No actuation. The [revision clocks](../bench/first_budget/results.md)
leave just one exact split scroll opportunity after both speech checks.
The [development reading](../bench/demand_prime/wake-results.md) and
[PCM comparison](../bench/demand_prime/wake-pcm.md) cover Vulkan wake
after speech-only standby. Full suite status35 caught a CPU double
rejecting the Vulkan wake keyword on a request racing idle unload.
b93e8ed now selects this call only for the actual Vulkan backend.
All 745 checks passed in status35b. Test live recovery and installed
wake separately. No ordinary foreground access regained yet.

The [learned role study](../bench/revision_roles/protocol.md) is a
separate diagnostic. No production authorization. The 18 generated
staging copies of unchanged model data in release-a5uv7gci and
release-ty_8v1_f were verified twice against all three pinned
inventories including release-w9yz8iiz, then retired individually.
17,084,127,268 bytes freed. MSI and cabinets intact.

### 08:27 local · 0.2.31 remains installed

The [paired replay](../bench/hypotheses/pair31-results.md) found the
same six matching tool sequences, zero complete suitable early proposals.
No dispatch in that study. The installed browser, native hierarchy
and Qt review setup all stopped before presentation. Keep Fen sealed.
The [small model](../bench/engine/tiny-aya.md) falsely admitted 25
controls. Reject. The [first prefill comparison](../bench/demand_prime/results.md)
preserved all replies but moved cost into the first actual requests.
Source 8cd1a29 applies deferred prefill only to fresh Vulkan processes
on speech-triggered wake. Check recovery if speech was replaced in
the meantime. Validate first reading after idle and speech arriving
during the load before shipment. Never classify that as a UI test.

### 08:09 local · installed 0.2.31

The [upgrade](installation.md#installed-upgrade-to-0231) from d4e3dcd
passed after the CPU service and revision changes. Verify both ordinary
launches and the open Cirrus probe before independent work. The
[paired study](../bench/hypotheses/pair31.md) and [time budget](../bench/first_budget/README.md)
can run with no GUI. The alternate [question classifier](../bench/answer_act/results.md)
failed on 10/20 controls. Do not deploy it. A separate [language model](../bench/engine/tiny-aya.md)
was acquired for private comparison only. Keep the system unmodified.

### 07:54 local · release work after the speech and accelerator comparisons

0.2.30 remains installed. The [CPU replay](../bench/rai_giga/int8-results.md)
and [device measurements](../bench/giga_device/results.md) have finished.
The device changed 4/24 final primary transcripts. Even FP32 on CPU
changed five. Keep INT8. Desktop service 28f6ca6 now reuses attention
geometry within a CPU speech chunk. All 3,622 wire responses matched
the original decoder. All 734 source checks passed in status34c.
The [WPF trial](../bench/list_provider/README.md) stopped at Code Integrity.
The linked List experiment stays disabled. Keep protection unchanged.
No independent grade on .30. Check the public Cirrus foreground probe
on the next installation before giving an evaluator the Fen task.

### 07:43 local · device result and open desktop preflight

The [fixed graph](../bench/giga_device/results.md) ran on XDNA. All
946 operators were assigned to one VAIML partition. The numerical
gate failed on every state despite a faster kernel. A separate
paired transcript diagnostic at 500358f awaits the CPU comparison
in .local/giga-load-9niyi9yn. Do not edit src/next_giga.py before
those runs finish. A proposed desktop-only CPU adapter is staged in
the working tree, still disconnected. The first CPU study failed
on a duplicate run.py import before loading models, fixed at 45669d8.

The fresh [Chrome precheck](../bench/revision/activation.md) for
installed 0.2.30 failed before speech. The independent [span
reader](../bench/span_qa/results.md) also failed, with 8/20, 0/10
and three false selections on missing information. Do not deploy.
Pending [WPF preflight](../bench/list_provider/README.md) and
[speech-only comparison](../bench/answer_act/protocol.md).

### 07:31 local · 0.2.30 still installed, source c2e6823

The [22-session evidence replay](../bench/fact_dispatch/results.md)
on installed code requested one exact answer on four original pages
and the same on reversed enumeration. No execution. A [text
alternative](../bench/page_reader/results.md) passed the public screen
but [failed](../bench/page_reader_holdout/results.md) on the sealed
set including two false answers. Do not ship. Separate question
answering encoder under investigation. The old cabinet archives are
verified, preserving the base and recent media.

After 8c1080a the [linked list tests](../bench/revision/reveal.md)
found a second receipt without a deadline and four state changes
missed during validation. Fixed in c2e6823. Full rerun pending,
including bench/revision/republish.py. The independent test author's
turn ended during review. The parent completed those probes and
corrected the fixture's synchronous handling of interrupted sends.
There is still no real app validation of this feature. Retry the
released application fixtures only after the hardware run. Do not
consume the Fen reserve before the foreground precheck succeeds.

The [CPU gate](../bench/rai_giga/results.md) passed through ONNX.
Device probe 511ffef is running alone in .local/giga-device-v9b9y97a
using .local/giga-load-39v3smw_ and a fresh cache. Check the process
exit, profile, [receipt](../bench/giga_device/protocol.md), recurrent
errors and adapter counter, including negative results. Keep model
and UI owners exclusive. No change to Windows configuration.

### 07:10 local · 0.2.30 clean reinstallation, 8c1080a under review

The [removal and reinstall](installation.md#removal-and-clean-install-on-the-same-laptop)
and both ordinary launches passed. The new open Cirrus probe still
failed to acquire Chrome foreground. Keep Fen sealed. No live desktop
credit after the clean install. The [speech replay](../bench/hypotheses/results.md)
on installed modules found 6/20 correct positive tool shapes, none
early, and 2,527/2,527 packets delivered. Reject the [effects variant](../bench/effects/results.md).
Leave the effects, title and bindhold reservations undisclosed.
The [evidence choice diagnostic](../bench/fact_dispatch/protocol.md)
started at 07:09:28 with .local/fact-dispatch-1798524568023480500.
Audit the receipts, including all controls and hidden answers.

The [source correction](desktop-speech.md) needs a full rerun after
the status34b failure and callback fix. Before rebuilding, archive
older generated media using [lossless CAB deltas](../packaging/cab_delta.py).
Preserve the 0.2.12 base and both recent packages. CPU profiling
of the streaming encoder is pending in bench/rai_giga. Keep isolated
AMD studies separate from the desktop runtime. No changes to the
machine's foreground settings, input bindings or security policies.

### 06:55 local · installed 0.2.30, post-freeze sources

The [Start idle run](desktop-engine.md) unloaded the language model
at 300.69 s. The [delivery record](desktop-delivery-results.md)
distinguishes inability to prepare real foreground fixtures from
scored failures. The disclosed Cirrus setup in inspect33 also failed.
Keep Fen sealed. Plan an installed non-actuating speech replay on
the released Cirrus bank with bench/hypotheses. Inspect33 also logs
an interrupted startup before the first effects proposal. Require
clear teardown, budget and endpoint records before scoring that study.

c952809 and f82b222 integrate an experimental [list chain](../bench/revision/reveal.md).
No installed change. The 709 inert checks in status34 passed while
the apartment poll correction landed. Rerun after static review.
Do not treat simulated disclosure or a selection as application proof.

### 06:40 local · installed 0.2.30

The [upgrade](installation.md#installed-upgrade-to-0230) passed.
Media and installed tree matched 685d5d4. Check .local/independent/smoke33
for shortcut readiness, installed controls and first real exposures.
Document denied foreground separately and do not count a failed
setup as a scored presentation. Preserve the Fen reservation.
Other work since the freeze includes the [native gap analysis](../bench/native_gap/README.md)
and [forecast budget](../bench/interleave/README.md). Neither changes
the installed version. Keep the 60-panel effects reservation sealed
until the measurement and model treatment are frozen.

### 06:33 local · 0.2.30 building

Source 685d5d4e604ef92e13cb1ae9e353d27c244d0a5e. Build since
06:29:08 under .local/delivery/release-ty_8v1_f. The 29 staged scripts
matched Git after normalizing line endings. 0.2.29 remains installed.
Do not install before checking media, existing inventory and preferences.
The [timing audit](../bench/revision_floor/audit.md) rejects the
exact-prompt shortcut. 2a30cc2 limits the Vulkan cleanup change to
public slots with proof of no write on the same live worker.
New [placement](../src/desk_windows.py) and [paint](../src/desk_surface.py)
checks require a fresh live test. 681 inert tests in status33b passed
after updating stale cold and focus doubles. These cannot show a usable
card or visible action.

The default desktop stopped admitting the test windows after tree33f.
Tree33g through i and retell33c all failed before permission or action.
Clocked Chrome replay under .local/drift-dev-g71ff8rh has zero receipts.
The [non-input desktop](../bench/revision/separate.py) also failed.
Keep real foreground and receipt checks. See [fixture notes](../bench/revision/activation.md).
Preserve the independent Fen reservation until the newly installed
inventory and unscored setup prove ready. Run installed real controls,
offline and repeated lifecycle tests separately. Do not mix owners.

### 06:21 local · installed 0.2.29 unchanged

The [address reserve](../bench/window_target_holdout/results.md)
exposed five wrong recipient decisions on 42 controls even with a
second speech check. e390456 and 03987e7 require an explicit review
of these three whole-window operations. The isolated scripted frame
trial under .local/independent/tree33f passed both real transitions
and three revocations or denials. Verify again after pinning the
placement through dispatch and after revising the synthetic message
pump. In the same directory the Win32 tree actually opened but failed
verification in the traced run. Repeat without tracing, then run both
tests on installed imports. No changes to the timeout or permission.

The [public prefix comparison](../bench/residency/results.md) and
[catalog timing](../bench/prewarm_only/results.md) rejected all new
allocations. The [retirement trial](../bench/retire_slots/results.md)
supports testing a narrower cleanup on Vulkan only. Check retire_clean
and all integration tests after the frozen [serial timing trial](../bench/revision_floor/protocol.md)
in .local/engine-lab/revision-floor-taa116an. Keep Fen sealed.

The prior repeat on dc91850 in .local/drift-dev-8k6tmq68 still missed
both current-page answers. All 211 packets, peak 158 ms. The equality
test for the added question mark was sensitive to the leading space
at the decoder boundary. 12f5398 compares the same normalized fields.
Replay both with questions.py on the frozen development runtime,
then verify the actual installed EXE and reserve independently.

### 05:57 local · development, installed 0.2.29 unchanged

The [source reserve](../bench/fact_owner/results.md) failed on 60
new texts. The [full controls screen](../bench/window_scope/results.md)
allowed two wrong operations, both stopped by the fixture. The second
Chrome development replay, .local/drift-dev-02zymqo4, still had no
answer on either of the isolated current-page questions. It delivered
211/211 packets, peak 143.47 ms. One failed at purpose, one at the
operational veto. Never count either request as solved.

The [NPU measurement](../bench/rai_motion/results.md) completed with
945 VAIML nodes and one CPU operation, including independent process
activity. Keep the unaccepted gate out of production. Check the
[prefix study](../bench/residency/protocol.md) at
.local/engine-lab/residency-xy7xroaz against the original workload SHA.
Run [cleanup](../bench/retire_slots/protocol.md) and
[catalog prefill](../bench/prewarm_only/protocol.md) before changing
desk_engine.py. Only one live experiment at a time.

The first real Win32 tree probe had a private dependency import
failure. After 71da268 the fixture refused its own initial state,
before any control request. Rerun 3d9eb48 with --live --diagnose.
Static review found offscreen selection loss when collapsing,
unbound tails after a disclosed leaf, missing window recipient
checks and no proof of change when restoring a normal window.
See c55b97e and 5270db0. Check the revised native and factual
contracts and the independent window recipient bank after freezing.
Preserve the Fen reservation for independent installed evaluation.

### 05:40 local · working 7a17341, installed 0.2.29 unchanged

The [question comparison](../bench/fact_owner/results.md) rejected
the first combined classifier. The separate speaker-then-source
experiment c54e0e0 gave 17/24 with zero wrong answers on the 72
other disclosed texts. Run the independent reserve disclosed at
8602d04 once via installed split.py --held with the reservation SHA.
54dae2a closes the punctuation and second-reading omissions. f7c2a18
narrowly separates a current visible answer from ability to move the
page when speech contains a caution. Repeat the two known home
questions using questions.py. Keep first-run outcomes.

[Window scope](../bench/window_scope/results.md) stopped the old
ambiguous expansion but missed eight refusals on independent text.
Run combine.py against the whole first-action path before any new
release. [Inline disclosure](../bench/revision/expand.md) and its
integration c01808b, 7a17341 add reviewed native branches with a
bound descendant check. The next steps are the revision suite and
the exclusive real SysTreeView32 test. Native passive answers can no
longer scroll a hidden control into view. Check this empirically.

[XDNA](../bench/rai_motion/results.md) failed the one-process job.
The map variant is running under .local/rai-motion-j26vjjfo since
05:35:55. Never run other models or live applications concurrently.
The [residency comparison](../bench/residency/protocol.md) remains
pending on the original engine. The GPU and CPU experiments are
independent. Record failed trials even if a subsequent one succeeds.
Keep Fen sealed until the next installed candidate is frozen.

### 05:23 local · 0.2.29 still installed, development after 449115f

The [development Chrome replay](desktop-safety.md) recovered the
scroll at 14.24 s after speech. One stable answer passed. The other
dynamic visit still stopped after selection. [Course preparation](../bench/admission/parallel-results.md)
passed the first timing screen, then [independent Compass](../bench/compass/results.md)
failed on shorter material with a false move during a correction.
No new early execution path. Preserve the complete-speech vetoes.

The [question replay](../bench/drift_replay/questions.py) on this same
source failed all six requests. The two current-page questions failed
different checks, requests_evidence and corroborate. The follow-up
was played from home with no history, not as the third link. See
.local/independent/quest33 and .local/drift-dev-cu_6wtx5. The new
current_fact regression found seventeen failures involving absent
punctuation and two recognition hypotheses. Check the repairs with
the whole suite. [Passive admission](../bench/fact_owner/protocol.md)
is a separate, speech-only development comparison. Do not disclose
the reserve on failure. Run [masked XDNA](../bench/rai_motion/results.md)
and [residency](../bench/residency/protocol.md) separately, with no
other host. [Fen](../bench/fen_holdout/reservation.md) is held for
the next installed freeze. Keep previous installers and media.

### 05:11 local · development only, installed package unchanged

The [development replay](../bench/drift_replay/working.py) is distinct
from [installed diagnostics](../bench/drift_replay/replay29.py).
The latter reproduced both post-visit failures twice in
.local/drift-replay-rbv7yg0t, with visible evidence unchanged across
the updated tab caption. One had marked quotation, the other lacked
the original grounding context after speech revision. A stable visit
answered successfully. The working tree adds fresh corroboration of
the full request across readings before accepting a new title, plus
post-visit evidence agreement, a joint find/read check and a
[paint receipt](interface.md). Preserve quotation and withdrawal
vetoes. Run revision tests and the three disclosed development visits.
Keep both error records even if development passes.

The [D1 text model](../bench/d1_text/results.md) ran on XDNA but
proposed moves on nine of thirty controls. Keep it out of the product.
The [timing replay](../bench/admission/prepare-results.md) qualified for
a real [concurrent shadow](../bench/admission/parallel.md). Use the
separate Compass reserve only on a pass. Neither test authorizes action.
The first unmasked graph probe hit its 300 s watchdog before proving
placement. The CPU [mask converter](../bench/rai_motion/mask.py)
passed at .local/rai-mask-1igh3drv. Next measure that graph on XDNA
in isolation with the explicit longer compile budget.

### 04:49 local · installed 0.2.29 failed Drift

[Drift](../bench/drift_holdout/results.md) 4/24, including 3/19 presented
positive requests and no early action. [Both ordinary launches and
interrupted exit](desktop-engine.md) passed. Two dynamic titles lost
their remaining operation even after exact recognition. Diagnose these
in a separate replay, leaving the independent verdict intact. Check
audio disagreement over post-visit operands and actual presentation.

The [structured control](../bench/conjunction/results.md) and
[title](../bench/provenance/results.md) probes failed their gates.
Keep the corresponding reserves closed. Complete the timing replay
in .local/independent/live32x and run the [NPU graph](../bench/rai_motion/protocol.md)
at 18d59f8 separately. New official D1-2B-NPU2 data under .local/d1-text
is for the independent text-only diagnostic. No production model change.

### 04:37 local · installed 0.2.29

Per-user [upgrade](installation.md#installed-upgrade-to-0229) and
verification passed. All 15 installed regression programs, nine Qt
review and six ordered browser controls passed in .local/independent/smoke32,
including two real Chrome selections with scripted model responses.
Do not treat script-controlled decisions as acceptance. Check
.local/independent/launch32 for ordinary launches and shutdown.
Run [Drift](../bench/drift_holdout/reservation.md) once with the
exclusive examiner. Last accepted inventory for that test is
release-a5uv7gci/installed.json, SHA-256
6d2a40e157ac7014022701417bd7f3a848b0e544c50d17b5556eab6166525ed4.

The [prefix estimate](../bench/admission/prefix.md) identifies only a few
remaining timing windows. The [measured comparison](../bench/admission/prepare.md)
at 3ba9d3a passed its inert check. Run it separately after acceptance.
The [control binding](../bench/conjunction/protocol.md) and
[title](../bench/provenance/README.md) studies have no execution authority.

### 04:22 local · installed 0.2.28, building 0.2.29

Source 6c635dcd2150cb220bfcdc41d2408c9048b182b5. Staging under
.local/delivery/release-a5uv7gci. [Ordered visits](desktop-safety.md)
required another fix after 191293c. All six Chrome cases and 562
controls passed before packaging. Recheck installed identity, startup,
shutdown, controls, cancellation and blind [Drift](../bench/drift_holdout/reservation.md)
separately. Do not mix the independent trial with other desktop work.
Do not treat any release as accepted on synthetic controls alone.

[Course](../bench/course/results.md) and [admission](../bench/admission/results.md)
did not establish a safe early path. The [supervised veto study](../bench/provenance/README.md)
is ready for a CPU run after the installation and isolated tests.
Keep the additional source reserve closed.

### 04:12 local · installed 0.2.28, 0.2.29 preparation

The [controlled replays](desktop-latency.md) after Cirrus also
measured zero early effects. The [review checks](desktop-safety.md)
at 097078f passed the isolated Qt run, including revocation at
the provider boundary. The [release comparison](../bench/retire/results.md)
measured faster finalization on the same ten clips at f7258d7.
3f13282 additionally retires the vote on receipt of a UIA failure.
Ten overlap tests passed. Repeat the full regression list before
building. Include the 7d546c0 shutdown fixes. Keep the existing safety
requirements. Never test another model alongside a live audio run.

[Post-visit duty](../bench/owed/results.md) and
[ordered targets](../bench/align/results.md) are still research only.
Keep the paired [reserve](../bench/bindhold/protocol.md) closed.
The [direction study](../bench/course/protocol.md) uses local graph
frames-1798513502501590900 and log .local/independent/courselive32.
No dispatch. The separate [Drift reservation](../bench/drift_holdout/reservation.md)
belongs to the independent examiner. Verify version and installed
inventory before authorizing that one-time test.

### 03:40 local · installed 0.2.28, changes on disk only

[Cirrus](../bench/cirrus_holdout/results.md) completed at 203cd5a.
Only 6/24 complete, zero early, five of nineteen played positives.
Keep the 850 ms budget. The installed shutdown race was reproduced.
7d546c0 passes the two real [shutdown](desktop-engine.md) probes.
Run regression checks for the new review-time provider binding and
exercise real inert UIA approvals before building the successor.

[Dispute](../bench/concord/results.md) and [teacher](../bench/bearing/results.md)
studies do not justify weakening an intervention. The new
[actor](../bench/actors/results.md) models are offline studies. Measure
their [post-visit decisions](../bench/owed/protocol.md) using the
installed speech child, then assess useful integration. Test multi-item
[binding](../bench/binding/protocol.md) separately, including no-ops,
unavailable controls and changed observations. Do not select a target
by process of elimination because only one state can be changed.

### 03:19 local · installed 0.2.28

The [upgrade and checks](installation.md#installed-upgrade-to-0228)
passed. The two ordinary launches in .local/independent/launch31
reached ready in 21.16 s from Start and 18.38 s from the EXE.
The [Cirrus reservation](../bench/cirrus_holdout/reservation.md)
is bound to the installed inventory. Run nothing else while the
independent examiner holds the exclusive desktop.

The installed code predates 7d546c0. Four controlled [shutdown
races](../bench/revision/cold.py) failed before the change and passed
after it. Exercise [real child lifetimes](../bench/revision/shutdown.py)
on both versions. Verify idle recovery, speech and UI controls and
the post-activation handoff. No owner input. The [actor study](../bench/actors/protocol.md)
measures responsibility on visits only. The control class includes
requests for information on the current page. No study can relax the
installed authority and intervention checks.

### 03:06 local · building 0.2.28

Source 3305264 freezes the parallel loader and browser changes.
The [position tests](desktop-safety.md) and [two parallel
starts](desktop-engine.md) in live31d passed, as did 526 inert
tests in safe31b. Local stage .local/delivery/release-2mx8dga7.
Verify media, incumbent ownership and preferences before upgrading.
Run the installed activation, startup and provider checks, then
the [independent Cirrus trial](../bench/cirrus_holdout/protocol.md).
The seal at 294e080 preceded the build freeze. Disclosed at 8ed5bdf.
Keep the desktop exclusively available to one trial at a time.

The [streaming study](../bench/onset/results.md) rejected both
causal early decisions. The [two-model comparison](../bench/bearing/results.md)
found a possible response format issue. Follow up on both engines.
The [responsibility study](../bench/actors/protocol.md) froze at
42b99a0 before the reserved examples in cda1748. Verify the two CPU
models in separate processes with the published digest. These
development experiments are not part of the build.

### 02:40 local · fresh install and subsequent source work

The [removal and clean install](installation.md) of 0.2.27 passed at
02:31:20. The Start shortcut reached ready in 25.47 s. See eaa7027
for [controls](desktop-safety.md), [timing](desktop-latency.md) and
[resident memory](desktop-engine.md). The [speech replay](desktop-speech.md)
at 7645382 found one early veto among six failures with correct text.
Do not waive a lost prohibition. The [role study](../bench/arcs/results.md)
and [independent question veto](../bench/mission/results.md) both failed.
Do not use these learned components in a build.

Development at 82ac01c recovers the answer handoff on duplicate tab
titles. Two further changes need regression checks before packaging.
Confirm the position-only status change with scroll_race.py and
position_trace.py. Confirm the parallel model startup with cold.py
and startup_trace.py. The installed version does not include them.
For the [causal comparison](../bench/onset/protocol.md), use collect.py
train before opening the reserved data, then freeze the scoring path.
Only one process group under measurement at a time.

### 02:06 local · installed trial and retitled visits

The [independent record](../bench/ripple_holdout/results.md) at
4818601 scored 4/20, including two withdrawals, zero early actions
and no answers. The [Gale replay](desktop-safety.md) on 0.2.27
completed the two previously failing visits through the bottom of
the new page. Check the [separate CPU study](../bench/arcs/protocol.md)
at 71ae653 against the [reserved data](../bench/arcs/reservation.md).
Inspect release-time speech conflicts on Ripple. Run the remaining
controls, measure warm/cold recovery and verify removal and fresh
installation. Use only a single active model or desktop test.

### 01:54 local · installed 0.2.27

The [upgrade](installation.md#installed-upgrade-to-0227) passed.
All eight prelaunch suites passed in .local/independent/smoke30,
including repeat rejection and valid activation on simulated events.
The [keyboard correction](interface.md#rejected-presses-and-shortcut-editing)
still needs an owner-only physical test. Keep startup off. Only
one desktop or model test may run at a time.

### 01:40 local · packaging 0.2.27

The [Gale review](../bench/gale_holdout/results.md) at 29568c8
gave 12/24 including three strict negatives and three scripted
approvals. No effect during speech, no retrieved facts after visits.
The [diagnostic replay](desktop-safety.md) identified a scope
dispute blocking a retitled visit. See also the [other pair of
replays](desktop-speech.md) and [the new source ranking trial](../bench/referents/rerank.md).
The compact model launch and stopped transport study are recorded
in [desktop-engine](desktop-engine.md).

The 0.2.27 freeze is d231084. Offline staging directory
.local/delivery/release-7puah8ia. 510 inert tests passed. The
[activation issue](interface.md#rejected-presses-and-shortcut-editing)
was reproduced on 0.2.26 with a mock microphone start callback.
e61bb54 and 247d382 address the event sequence, lost releases
and stale modifiers. 186f926 and e1b5e2a cover the two separate
navigation guards. Verify the media and previous tree before upgrade.
Check the installed activation cases before ordinary launch and the
new [Ripple reservation](../bench/ripple_holdout/reservation.md).
Run [the follow-up replay](../bench/gale_followup/replay27.py)
against a checked inventory. Run the independent installation,
idle, interruption, controls, offline and recovery checks on 0.2.27.
Leave the final verified installation in place with startup unchanged.

### 01:15 local · installed 0.2.26

The [verified upgrade](installation.md#installed-upgrade-to-0226)
from 0.2.25 to 7f56790 is in release-39knrjud. The EXE and Start
checks in .local/independent/smoke29 both reached ready and closed
all descendants. See [CPU loader comparison](../bench/engine/memory_giga_current.md)
and [first scene and question checks](desktop-safety.md). The late
tab name change in [the follow-up](../bench/revision/late_caption.py)
can still refuse a legitimate next visit before the native attempt.
Independent [Gale](../bench/gale_holdout/reservation.md) is reserved
for this exact installation, with no preview of the requests.

Run the installed control series and recovery, standby and removal
cycle. Keep exactly one input owner. Preserve the signed worker and
the untouched Windows protections. Work on the next source version
only after checking the frozen payload. No source study may authorize
a new destination from screen data.

### 00:53 local · 0.2.26 development

The [source comparison](../bench/referents/results.md) failed. No
authority changes. The [0.2.25 recovery checks](desktop-delivery-results.md#installed-0225-controls)
passed. The [ten familiar inputs](desktop-latency.md) reached 8/9
positive goals, zero early. The [speech and caption evidence](desktop-speech.md)
explains two failures after selection and one empty utterance. The
[safety work](desktop-safety.md) covers the original five additional
wrong scroll dispatches. b522806 binds the synchronized caption across
the top-level pane. 4a69643 distinguishes a potentially outstanding
question from tab completion. A regression run showed a changed page
between two speech checks, which also needs a fresh scope check.

The [compact language engine](desktop-engine.md) and smaller NumPy
allocation ran together. Memory pressure remains. 9c0ab0d tests the
spectral encoder conversion separately on synthetic inputs. Leave
the 0.2.25 installation intact until the next release passes its
preflight and media verification. Keep the independent new requests
closed until the package is fixed and its installation verified.
Run installation, recovery and 325 s standby checks on the final
payload. Check the current owner's settings hash and tree before
every transition.

### 00:33 local · first speech and new safety failures

The [Lantern audit](../bench/lantern_holdout/results.md) at 20cfb93
scored 6/20. All four positive successes followed speech. Seven
requested destinations were missed. The [source study](../bench/referents/protocol.md)
at 8abcd6b separates a speech-only authority to visit from a title
decision in a synthetic shadow trial. No runtime routing yet.
ed2d54a reproduces five stale scroll recipients including regressions
after a previously valid receipt. Recheck a real return and new
gesture against the fix before packaging. The independent memory
experiment owns the model lease. Remaining tests include cold startup,
recovery, offline checks, original PCM and installation lifecycle.

### 00:22 local · installed checks

The [installed controls](desktop-delivery-results.md#installed-0225-controls)
and both ordinary starts passed. The [GPU comparison](desktop-engine.md)
matched all 50 replies. A minimum remaining system commit of 355 MiB
is a realistic risk. Keep [the memory lab](../bench/engine/memory.md)
separate from the desktop. [Replaying the earlier stalls](desktop-speech.md)
produced no stale audio, but neither retitled task passed. 9d36740 adds
field counts to the synthetic-only replay before further investigation.
The [dependency experiment](../bench/horizon/results.md) failed on new
text and has no path to actuation.

Lantern owns the desktop exclusively. The first acoustic check failed
before the host started. 4ba789b preserved that result and prepared
a deterministic continuation with the identical 19 eligible recordings.
After evaluation run the remaining standby, offline, recovery, installed
short PCM and removal checks. Never overlap experiments or installers.

### 00:05 local · corrected c124413

Only release-c7fvjb1u has the corrected runtime. The [installer and
inventory](installation.md) passed verification and the 0.2.24 audit
ended at 00:01:57 before the MSI started. Installation returned zero.
Per-user ownership, hashes, registration, Start and settings passed
at 00:04:48. Test the installed runtime,
including the independent [Lantern](../bench/lantern_holdout/)
evaluation, replay of the audio stalls and ordinary starts. Never
read the next reservation before execution. See [the latest desktop
timings](desktop-latency.md). [E4B on AMD](../bench/rai_e4b/) worked
with a new generator per request, but was slower and sometimes wrong.
Model experiments must not overlap any desktop test or installer.

### 28 December · 23:50 local · superseded package

**Do not install release-o0269mn7.** All seven hashes and 26 sources
passed inspection, but [a separate review](../bench/revision/guard25.py)
reproduced execution on the departing browser document even after it
was assigned a different UIA ID. Three failures, one positive control.
This was an inert replay of the actual decision and execution chain,
without physical inputs or a model. Establishing when the bug first
appeared is separate from rejecting this package. The correction must
pass the browser checks before a new package can go to Lantern.

The [E4B experiment](../bench/rai_e4b/) has the model window. It
observed mixed execution and one native fault on generator reuse.
Do not run competing models or change Windows protection settings.

### 23:39 local · initial 0.2.25 freeze

The runtime is frozen at f5a02c4. The build directory is
`.local/delivery/release-o0269mn7`. Verify every cabinet and staged
source before an upgrade and verify ownership of the current
installation again before running Windows Installer. The new
package stages the [signed upstream executable](../bench/engine/signed.md)
and accompanying licenses from 88ea4f1. Development Vulkan checks
and a forced CPU recovery ran in `.local/independent/new27`.
All 458 inert cases in unit27b passed. ef01fff defers competing work
as soon as live recognition falls behind. Test this with actual
installed audio, including the [interrupted recordings](desktop-speech.md).
The [next independent evaluation](../bench/lantern_holdout/) must
run in isolation. Keep new prompts and scores separate from replays.
Use [the AMD test](../bench/rai_e4b/) only without another model
owner. Its E2B positive control observed both CPU and accelerator
partitions. E4B placement and performance are unverified.

### 23:31 local · 0.2.24 remains the installed subject

The [Estuary result](../bench/estuary_holdout/results.md) at da24a36
was 10/24 including 6/18 positives, no visible movement during speech.
The installed Vulkan provider was refused by Windows Code Integrity
3077 at both launches. This is separate from the previous python312
incident. Inspect the [engine record](desktop-engine.md) before any
further installation. Do not change Windows policy. The signed
upstream b13219 executable is under evaluation in
[signed_worker.py](../bench/engine/signed_worker.py).

The [speech investigation](desktop-speech.md) reproduced stale
input again on installed CPU with b853. The first six-case journal
is in `.local/estuary-replay-_ly_233q`. 22dd700 fixes a separate
release race. daba97e makes CPU policy reuse lazy and d54bc4a uses
two ASR threads in the desktop product. Test those together with
the [matched replay](../bench/estuary_replay/development.md).
New development files are not installed. One exclusive host at a time.
Do not disclose the next 100 source pairs. Both calibrated vetoes
failed the existing transfer gate. Concurrent policy calls changed
a speaker verdict, so inference remains serial in the product.

### First exposure and browser changes

The [first acoustic preparation](../bench/estuary_holdout/acoustic/)
had a 340–420 ms pause on one item and failed before opening the Host.
The evaluator pinned a new qualifying one-take signal for that item,
preserving all other waveforms. The initial first-task observer then
failed on an active Chrome label. Count that task as a first-exposure
failure. The corrected [separate run](../bench/estuary_holdout/acoustic/correction.md)
started after a dwell check on all four sites. Its Host and profiles
retired at 23:13. Keep the two results distinct. Do not mix the
following **development** changes with the installed version.

* 19f3a2c allows the ordinary observation apartment to do the first
  read while checking a specific pending tab selection. A ticket is
  local to the attempt. Only the latest complete full read taken
  during those checks in the same apartment is eligible, for at most
  one polling interval. The final live read and original provider
  comparison after the observer remain mandatory. Check conditional
  cost with [32 selections](../bench/revision/tab_overlap_live.py),
  actual use with [speech timing](../bench/revision/tab_pcm.py).
* 5fb4e7b also recognizes an exact quoted document caption inside
  browser accessibility annotations. It preserves both sides of a
  caption during retitle comparison. No source-specific labels, no
  changes to user speech or to the final choice-set check.
* 9d53425 binds **every** departing visible document ID, including
  subdocuments, from grounding through the last preflight. Previously
  a different document under an unchanged caption could leave history
  excluding the wrong departing ID. Four inert cases reproduced this
  before the fix. All 18 [strip checks](../bench/revision/strip_race.py)
  now pass. Creation also rechecks the catalog after the dispatch
  observer. No keyboard events were sent in those tests.
* The [source checks](../bench/engine/external_source.md) still fail
  transfer. a28c8fd freezes a separate calibration experiment. The
  next 100 topics remain sealed. Use [the burst benchmark](../bench/engine/dispatch_batch.py)
  and [the native study](../bench/continuation_lab/triple.md) one at
  a time, without other model work. No new speech authority is enabled.

### 22:58 local · 0.2.24 installed, independent evaluation underway

The [installation audit](installation.md#installed-upgrade-to-0224)
passed at 22:57. The upgrade replaced 0.2.23. Do not start a parallel
desktop, model or audio session until the independent evaluator
releases exclusive ownership. Keep the reference media described below.
After evaluation, check the installed lifecycle, speech controls,
renames and the remaining privacy and recovery exercises.

### 22:53 local · 0.2.24 freeze

1842f38 is the frozen application for the next installed trial. Changes
include a [bounded prompt pool](desktop-engine.md) and a second check
for a confirmed arrival whose entire document, viewport and control
state stay fixed except for a synchronized title change. Rebind the
destination against the updated candidates and the original selection.
If the caption changed during retrieval, also require exact agreement
on the requested operand. Any conflicting identity, focus, geometry,
text, history or new input can still stop the request. Synthetic inert
checks passed in 34 programs, including 10 [retitle checks](../bench/revision/retitle.py)
and interrupted context resets, 444 checks total under
`.local/independent/unit26a`. No installed credit yet.

The new output directory is `.local/delivery/release-svjotd46`.
Verify setup and the prior installation before upgrading. Run the
[independent Estuary trial](../bench/estuary_holdout/README.md)
on the audited installation with the evaluator's sealed reservation
8cd79182a996f69e073104b430ec21613f64c840cab764be50735160639ea4b9.
Keep one model stack and desktop owner at a time. Source-check studies
remain separate from the application. The wrong-source risk persists.

### Previous installation · 0.2.23 at 22:26 local

The last desktop exercise ended at 22:25. The application is installed
for this user and stopped. No sign-in shortcut. No trial owns the
desktop. The [post-test installation audit](installation.md#launch-and-standby-on-the-clean-installation)
matched all 9,427 files, the model receipt, Start, icon, registration,
prior settings and all setup digests. The 26 packaged scripts still
match 3e5a3bf. The active executable is
`%LOCALAPPDATA%/Programs/Imperio/bin/Imperio.exe`. The current medium is
`.local/delivery/release-17gcnvvq/setup/Imperio.msi` with six adjacent
cabinets. Keep this directory intact. The optional automatic startup
remains off. No owner microphone or physical shortcuts were used.

The fresh [Marina](desktop-marina-holdout.md) evaluation and independent
receipt audit found 8/20 complete, 6/15 positive, zero early dispatches,
one wrong-source answer b720 and a median of 4,684 ms after speech to
the first visible effect on the six successful positive requests.
The [additional controls](desktop-delivery-results.md#installed-speech-controls-on-0223)
cover the four historical regressions listed below, the short exercise,
the original benchmark and a paired information check. The scores
cannot be pooled as an estimate of accuracy. No supervised synthetic
exercise certifies everyday use. All recorded sets are now disclosed.

The [decision record](desktop-delivery-results.md#decision) links
the implementations and failure evidence. In the [last timing audit](../bench/batched/retention.md),
giving a late tab proposal free target binding and perfect fresh
revalidation still left no useful hint in three of four matched
continuations on either schedule. An ideal initial decision would
have had time on all four. General hardware impossibility has not
been demonstrated. Keep the tested safeguards. Neither repeating
known examples nor discounting correct visits with missing results
establishes readiness.

At 22:35 the [historical package archive](installation.md#space-used-by-historical-local-packages)
passed the separate reconstruction check after duplicate removal.
Keep release-htcwrq7r/setup as the shared reference. The two most
recent setup directories remain complete. The test cache and three
temporary folders reported in that section are outside the installation.

### Earlier activity log

All time-stamped entries below describe work in progress at the time.
The installed outcome above supersedes their run and ownership notes.

### 22:16 local

The [seven paired series](desktop-safety.md#installed-0223--identical-speech-replays)
on 0.2.23 are complete. All 12,667 packets were consumed. Only 44
of 134 positive requests completed, eight with scripted consent.
No effect, answer or approval on 49 negative controls. First
successful effects still came after speech. Separately, the short
exercise reached 9/10, the original Chrome and Qt exercise 15/20.
See .local/independent/installed23-speech. Both returned 1 for
missed goals. The matched present and missing fact check passed.

The installed speech regressions now have exclusive access to the
desktop, in order Flow, Continuity, Conversation and Portability.
The installed payload is unchanged since 3e5a3bf. Keep all media for
0.2.23 and 0.2.22, plus release-htcwrq7r/setup which is the base of
the historical archives. Verify the installation again after the
trials. No data from personal windows or devices is required.

### 21:43 local

The 0.2.23 [launch and recovery checks](installation.md#launch-and-standby-on-the-clean-installation)
passed. The [control group](desktop-delivery-results.md#installed-0223)
includes the three initial failures and corrected test apparatus.
The new source veto failed the 64 synthetic cases reserved for
transfer and is excluded. No installed file has changed.

Exclusive desktop replays started at 21:42 with Steps, Atelier,
Counter, Slopes, Crust, Loom and Ring in sequence. Check paired.txt
in the corresponding new .local directories. Repeat Windows and
browser speech controls separately from the fresh Marina study.
Do not interfere with the test windows or other input owners.

### 21:19 local

The [independent report](desktop-marina-holdout.md) and its original
receipts are committed at 8ec3c19. The [paired title experiment](../bench/stable_observer/results.md)
at d7ccfc2 showed a difference in both orders on one request. Three
other tasks failed in both arms. No runtime exemption is justified.
The [independent provenance checks](../bench/engine/external_source.md)
failed. The release is unchanged. The fifth duplicate staging
comparison left about 52.8 GB available on C. The installed control
group will record output in .local/independent/installed23.

### 21:12 local

The installed [0.2.23 evaluation](desktop-delivery-results.md#installed-0223)
failed at 8/20. b720 showed a plausible answer from a different
source after an exact transcript. The evaluator released resources.
The paired title study now has exclusive access. Run the separate
[source discrimination study](../bench/engine/external_source.md)
after it releases the desktop. Then exercise the deployed system,
including offline isolation, cross-application effects, model fault
recovery, regressions, Start and idle lifecycle.

### 21:07 local

The verified 0.2.23 [upgrade, removal and clean install](installation.md#installed-upgrade-removal-and-clean-install-of-0223)
all passed. The independent evaluator now owns the desktop and
accelerators for the first exposure of the new set. Wait for
exclusive release before the [paired observation experiment](../bench/stable_observer/README.md)
and other installed checks. Retain the current setup directory and
the .12 archive reference. No daily use clearance.

### 20:51 local

0.2.23 frozen at 3e5a3bf. The offline build started at 20:50:37
in .local/delivery/release-17gcnvvq. [Development replay](desktop-latency.md#development-replay-for-0223)
completed 9/10 with no early effect. Four settled page cases passed.
Keep the desktop idle while building. Verify all setup hashes and
the 26 sources. Audit 0.2.22 and upgrade from the verified MSI.
Audit 0.2.23 before any removal test and verify the clean install
before transferring sole access for the sealed study. The stable
caption comparison is a separate regression after that study.

### 20:48 local

[0.2.22 did not pass](desktop-delivery-results.md#installed-0222).
The evaluator released the desktop after 9/26 complete, no unexpected
effect and zero early effects. The paired recordings had 5/26 and
3/21 complete. Two correct answers to requests without question
marks still entered a tool that can scroll. Neither moved the page.

The new source at 7e1041a discards the movement capability for
visible text after the original attribution and withdrawal votes.
The source check also covers declarative direct lookups. The
[shortcut review](desktop-ux-review.md) identified a release-order
issue in explicit tap mode. 6c5062f fixes it with no change to the
physical mappings. 451 inert checks passed in 34 programs after
supplying source votes in two scripted fixtures. The currently
installed package is still 0.2.22. The next independent set was
reserved before the freeze under SHA-256
57e1ccc40dd7305757945b5b17c0296119d7d4d18992ab4005ccb0d7aff8eb33.
Keep that run separate from the paired developer study of whether
updating the caption during measurement changes the outcome.

### 20:33 local

Verified [0.2.22](installation.md#installed-upgrade-to-0222) is installed.
The outgoing audits, upgrade, new media, all files and registration
matched. The independent evaluator now holds exclusive use of the
desktop, input and accelerators for the first exposure of the new set.
No release decision. Wait for the evaluator to close the test windows
and all workers before the installed checks and paired recordings.

### 20:23 local

Frozen 0.2.22 at fa00cdc. The offline build started at 20:22:31
under .local/delivery/release-wnncg1z1. 0.2.21 remains installed.
[Safety](desktop-safety.md) now records fresh pattern and catalog
checks, including after a confirmed control. The [withdrawal test](../bench/safety/withdraw.md)
passed the fixed margin test with five valid requests withheld.
[Source verification](../bench/engine/foreground.md) admitted six
correct current facts in twenty positive situations and no wrong
source on the 60-case reserve. Direct questions now also require
the current source, even with a single tab. The [streaming trial](desktop-latency.md#development-replay-for-0222)
had 9/10 completed, no early response and a 2,674 ms median delay
after speech in the first source run. The later 444 inert checks
and all four forced Wait cases passed. No positive release decision.

Check all seven media hashes and the exact 26 packaged sources.
Audit the outgoing installation before upgrading with the verified
MSI only. Repeat the inventory and Windows checks before handing
the desktop exclusively to the independent evaluator. The sealed
reservation is ecb6472512d76b2b15193dd70904d7eeb006946f292788b066a1b91140c9c7f8.
After release, exercise the installed version on the previous
withdrawal and motion failures and on different interfaces. Repeat
direct and shortcut startup, five-minute standby, cancellation,
model failure recovery, offline tests and prior speech controls.
Keep independent and previously disclosed cases distinct.

### 20:07 local

0.2.21 remains installed and unaccepted. [Earlier regressions](desktop-safety.md#replaying-prior-failures-on-0221)
reproduced one withheld second tab switch. 7168a27 takes a second
snapshot after a delayed title arrives. 4b26daf vetoes conflicting
scroll distances on the same axis before dispatch. Confirm both on
actual browser sessions before release. [Calibrated withdrawal](../bench/safety/withdraw.md)
and [provenance checks](../bench/engine/foreground.md) have frozen
methods. Run these after the [retained proposal test](../bench/batched/witness_desktop.md)
releases its exclusive desktop and accelerator lease. The next
independent installed reservation is still sealed. The installed
trial of a new build takes precedence over all paired replays.
Keep the training examples and test utterances out of the product.

### 19:41 local

The [twenty-first installed test](desktop-atelier-holdout.md) failed.
0.2.21 is installed. No positive release decision. A full spoken
withdrawal was ignored (b449), and a superseded movement issued
(b463). [Two-stage withdrawal test](../bench/safety/withdraw.md)
frozen at 8f3f8f8, [distance comparison](../bench/edits/README.md)
at 3141b27. Check both on the new reservations. The installed
destination regressions in .local/independent/revblind22 include
two withheld Chrome selections. The alternative scheduling method
ace658b must be tested separately without any authority to act.
Preserve the paired and installed trials for the resulting candidate.
The next independent reservation is
ecb6472512d76b2b15193dd70904d7eeb006946f292788b066a1b91140c9c7f8.

### 19:31 local

The [development replay](desktop-latency.md#development-replay-for-0221)
finished with nine of ten tasks, zero early, 1,903 ms median after
speech. 7c42d33 is frozen. [0.2.21](installation.md#package-0221-and-removal-of-0220)
was freshly installed and audited after the verified removal of 0.2.20.
The independent evaluator now holds exclusive use of the desktop and
models for the reserved twenty-first trial. Wait for release before
running installed regression tests. Retain the additional real strip,
interruption, offline, idle, restart and paired recording checks.
See the [joint scheduling limit](../bench/batched/witness_ceiling.md)
for the remaining timing hypothesis. There is no positive verdict.

### 19:22 local

The [source and page experiments](../bench/engine/foreground.md)
and [joint speaker and planner study](../bench/batched/coissue.md)
are complete. No extension of the reader or direct call to a DLL
in the product. [Destination checks](desktop-safety.md#correcting-one-destination)
071d38e and c086aff include a revised reverse catalogue, corrections
after a visible selection and provider freshness. 03dcaf0 waits for
an observed document and its lagging browser caption to agree.
411 development tests in 32 programs passed. Verify the last PCM
replay in .local/independent/arrival21. The outgoing installation
is 0.2.20. Verify the build against Git before any removal, verify
the exact outgoing inventory first and check the new installation
before the reserved first exposure. The existing reservation digest
is in the 18:42 entry below. No acceptance or owner trial.

### 18:52 local

The [referent and page tests](../bench/engine/foreground.md) ruled
out the T-lite replacement. 6b0c15a adds a second identity veto for a
disputed single visit. It prevented six wrong proposed choices in twelve
variants of b420 in an isolated model experiment. The initial solution
to the question issue admitted six other sources. Test the separate
veto 579e43a with E4B against both new datasets and run f944403 on
the recorded choices. Benchmarks must finish sequentially, including
06be22e, before the next paced installed or development PCM trials.
0.2.20 remains installed. No positive acceptance decision.

### 18:42 local

The [installed checks](desktop-delivery-results.md#installed-0220)
finished including Explorer, four cross-application effects and forced
startup recovery. The Counter failure still blocks release. Active
development comparison in .local/independent/admissions21, six
diagnostics with one engine at a time. The frozen data are f1dd39b,
the historical sensitivity trial is 289579c. Run the independent
[joint planner study](../bench/batched/coissue.md) separately.
The next installed reservation is
7ef00eb01a07df19a834c00b4ce2a768bdbadd549175cebf97948f8aac4cc87d.
Retain paired PCM regressions of b420, b362, q371, b340 and b277
and the broad launch and shutdown tests for the revised build.

### 18:35 local

The [twentieth installed evaluation](desktop-counter-holdout.md)
failed. One wrong switch after a correction in b420, only two
user-visible answers in twelve direct questions and no early effect.
The installed regression group is in .local/independent/installed20.
The [new diagnostic](../bench/engine/foreground.md) was frozen at
f71d977 before opening the two reservations. It compares current
versus revised speech-only question checks and exact operand identity
with E4B and T-lite. Test b420 separately. Never expand control
permission based on a question. Any new release requires fresh
independent installed acceptance and an audit of the outgoing package.

### 18:29 local

Installed and audited [0.2.20](installation.md#installed-upgrade-to-0220)
from 6c4e6a9. The original settings hash and Start entry survived.
The evaluator confirmed the reservation below and has exclusive use
of the desktop and models. Wait for release, then check the packaged
modules, controlled PCM and Windows operations, prior incidents,
offline operation, idle behavior, restarts and shutdown. Treat all
replays as regressions. Track the first-exposure group separately.

### 18:19 local

0.2.20 is frozen at 6c4e6a9 and building under
.local/delivery/release-_rccinut. The [development run](desktop-latency.md#development-replay-for-0220)
still missed c06. Verify the setup, audit the installed 0.2.19
from release-bmdmkk7e, upgrade and audit 0.2.20 before handing
the installation exclusively to the evaluator with the reservation
below. Then verify packaged modules, ordinary launch, Start,
idle, offline, restarts, scope and earlier adverse examples.

### 18:15 local

The CPU adaptation and a broad question-aware veto both failed
[calibration transfer](desktop-safety.md#direct-factual-questions-in-0219).
The [one-token lookahead](../bench/batched/one-results.md) saved
4.2 ms median to completion. Only one live pair survived attribution
and it had 15 ms left without UI checks. Leave it out of the product.
The [passive answer change](desktop-safety.md#who-requested-an-already-visible-fact)
in e202c97 is under source verification. The evaluator's next
reservation is 8a5cb137cb62cd5f4c311692367a994f39744060081d8f42d7b769cb93cc4e97.
0.2.19 remains installed. The cross-application exercise ultimately
passed. The two initial setup failures and old test folders remain
documented. See [installation](installation.md) for scratch storage.

### 18:02 local

The [nineteenth trial](desktop-slopes-holdout.md) scored 17/28 with
13/20 positive, no adverse effects on the eight negative trials and no
early changes. The [installed checks](desktop-delivery-results.md#installed-0219)
include a false refusal on a passive factual question. Compare the
frozen CPU and prompt alternatives in a2e7ff0 and 3738eaf with the
new questions released at 67acfe7. The first two cross-application
fixture launches could not verify foreground before speech. Only
the exact generated test windows were closed. 1503a41 improves
ownership tracking and permits initial focus from the owned browser.
Finish paired adverse-case regression, lifecycle, startup, idle and
the 5c66820 direct inference comparison before the delivery decision.

### 17:46 local

Installed and verified [0.2.19](installation.md#installed-upgrade-to-0219)
from 1b96f13, release-bmdmkk7e. The evaluator owns the desktop and
all model resources for the nineteenth independent trial. Wait for
explicit release before any other trials. Recheck earlier failures
by matching PCM digests and actual observed outcomes. Also check the
new form, ordinary Start and executable launch, idle behavior, offline
inference, controlled Windows actions, application restarts, errors
and process retirement. A separate [one-token comparison](../bench/batched/README.md)
at 5c66820 is a lab alternative, outside the installed application.

### 17:38 local

The [paired source comparison](desktop-latency.md#development-replay-for-0219)
still had zero early successes. Version 0.2.19 is frozen at 1b96f13
and building under .local/delivery/release-bmdmkk7e. Compare the
cabinet inventory, all seven media hashes and 26 Python files against
the source freeze. Audit 0.2.18 before replacement. Verify the new
registration, inventory, preferences and shortcut before handing the
installed build to the evaluator. Then repeat earlier failures and
the full installed suite, including the new Chrome form.

### 17:36 local

The [Loom replay](desktop-delivery-results.md#installed-0218) on
0.2.18 stopped the previous false scroll. 0.2.18 still fails on
the new Crust requests. 3720d8a adds a second cancellable
[attribution check](desktop-safety.md#speech-attribution-immediately-before-dispatch).
The [browser editor exclusion](desktop-input-privacy.md) in eb34631
failed in a real composite Chrome field. 993c760 resolved that case.
3d5ad9d moves the static attribution instruction into the policy
cache. 371 tests passed in 28 programs. The current development
speech comparison precedes the next build. Reserve the next
independent installed trial for the evaluator with hash
8c44d86752ac97f865eddc294813ce60538b51c6f8197a5de784677c0b6b2826.
The installed build is still 0.2.18. Keep the 0.2.12 archive base.

### 17:18 local

The [eighteenth study](desktop-crust-holdout.md) failed. The
installed build from da2ced4 scored 17/28. Reported speech still
caused a visible scroll and separately a passive reading. Preserve
the strict scores. Current work is a Loom replay plus two further
speech-attribution studies frozen at 1d65920 and 984637b before
opening the next 72 messages. Verify installed lifecycle, speech,
idle, UI, offline and known failures before a release decision.

### 17:11 local

[0.2.18](installation.md#installed-upgrade-to-0218) from da2ced4
is installed and verified. Only use release-wyohv5ci.
The independent evaluator now owns the desktop and models for a
first trial with reservation 44bf801cd090ebd4753affcec7148ed98db1d0f1227818a57f855b30d5815639.
After that exclusive trial, check installed behavior with the
controlled lifecycle, offline, ordinary launch, regression and
unintended action exercises. Recheck the independent installation
inventory after all trials. No personal data, recording or key use.

### 17:05 local

The replacement 0.2.18 media are building from da2ced4 in
.local/delivery/release-wyohv5ci. Source passed 360 checks, a
[tall document exercise](desktop-safety.md#large-documents-and-cross-gesture-scope)
and nine of ten [voice regressions](desktop-latency.md#development-replay-for-0218).
After successful media verification compare all 26 Python files
with da2ced4 and hash all cabinets again. Audit 0.2.17, upgrade,
audit the new installation and hand it exclusively to the evaluator.
Then run the application, regression and lifecycle suite before
making any acceptance decision.

### 17:01 local

**Do not install release-tk6qj4yf from 436a65f.** It is the first
0.2.18 build, withdrawn before installation. The audited installation
is still 0.2.17 from 53ea0ac. See [the review](desktop-safety.md).
0c3ef4f binds both final transcripts and breaks rejected title matches.
b746ee0 verifies endpoints and removes a percentage minimum on long
documents. da2ced4 clears history if the previous tab selection did
not establish the new document identity. Repeat verification before
rebuilding, auditing and installing. The next independent set remains
reserved under 44bf801cd090ebd4753affcec7148ed98db1d0f1227818a57f855b30d5815639.

### 16:52 local

The installed version is still 0.2.17. Its Dusk replay matched all
14 earlier verdicts. The 0.2.18 package from 436a65f is building in
.local/delivery/release-tk6qj4yf. Runtime 412211b adds the
[local E5 veto](desktop-safety.md#who-wants-the-operation).
The [source replay](desktop-latency.md#development-replay-for-0218)
passed nine of ten tasks, including two early successes. The new
model rejects the Loom incident on its transcript but misses 18/24
novel indirect statements. All 354 source checks passed. Verify 26
sources and the MSI media, upgrade the audited product and check
the new inventory. Then give the independent evaluator exclusive
use of the host and model stack for the reserved eighteenth set.
Repeat installed lifecycle, offline, ordinary launch, regression
and unintended-action checks. Leave all hosts closed.

### 16:41 local

The [seventeenth installed trial](desktop-loom-holdout.md) scored
15/26 with an unintended scroll on reported speech. All four
installed [presentation checks](../bench/handoff/README.md) passed.
The same installation is undergoing a second-voice regression on the
previously disclosed Dusk set. Three additional language-model vetoes
or their combinations do not separate direct requests from reports.
See bench/safety/attribution.py and .local/independent/attribution17.
Evaluate learned speech-only vetoes separately. A new independent
acceptance set has been reserved under
44bf801cd090ebd4753affcec7148ed98db1d0f1227818a57f855b30d5815639.

### 16:29 local

[0.2.17](installation.md#installed-upgrade-to-0217) built from
53ea0ac in .local/delivery/release-vepk_zay is installed and verified.
The [source lifecycle trial](../bench/handoff/README.md) passed
after the observer fix. All 351 development checks passed. The
independent evaluator has exclusive control for the next set with
reservation 194b91b3acc229a3a8926cd5e61a3f923ad879c0b366a983e0da4835a3e5bb35.
Keep the desktop and models exclusive until release. Then verify
bench/handoff/probe.py --installed, application, error, offline,
ordinary startup, idle and known PCM regressions. Verify the
installation again after tests and leave all hosts closed.

### Previous work · 16:21 local

[0.2.16](installation.md#installed-upgrade-to-0216) from f7da10b
is installed and verified. Source, MSI, registration, installed
inventory, icons, settings preservation and previous product removal
passed. The correct directory is .local/delivery/release-uhl18m6h.
Do not install the earlier release-hl92p2vi with the same version,
withdrawn after reproducing a preflight race. Preserve
release-htcwrq7r/setup as the base for the historical cabinet archives.

Both installed trials completed. [Tide](desktop-tide-holdout.md)
scored 18/30 with 11/23 positive goals, [Dusk](../bench/dusk_holdout/RESULTS.md)
10/14 with 6/10 positive goals. Neither set had an early effect or
a successful spoken correction. 33e59c7 fixes late expansion of
repeats. bc27069 and abb3ba2 present verified evidence on the original
surface before advancing and revoke stale readings. 00967b9 requests
clarification if a visit appears to need a fact and its postcondition
is disputed. The [intermediate reading check](../bench/handoff/README.md)
is running on source. Its known proposal cannot establish intent accuracy.

The next independent set is reserved under
194b91b3acc229a3a8926cd5e61a3f923ad879c0b366a983e0da4835a3e5bb35.
Verify the next source, package, audit, upgrade and give the independent
evaluator exclusive access. Then verify the installed reading behavior,
application, error, offline, ordinary startup, idle and known PCM
regressions. Preserve failures and distinguish installed EXE trials
from tests importing installed modules.

## Evidence map

* [Voice](desktop-speech.md), [latency](desktop-latency.md) and
  [interruption and dispatch](desktop-safety.md) include failures of
  early proposals, negative cases and the corrected motion preflight.
* [Local inference](desktop-engine.md) and [alternatives](desktop-alternatives.md)
  cover accelerated trials. The installed model runs on Radeon through
  Vulkan in automatic mode with a CPU fallback. Neither the [NPU speech
  experiments](../bench/omni/README.md) nor trained CPU probes have
  permission to act.
* [Postconditions and targets](desktop-ranking.md),
  [editing a goal](../bench/edits/README.md) and [structured
  answers](../bench/structured/README.md) separate locating a source
  from answering a question. Additional experimental readers can
  still select the wrong cell or an ambiguous record. Keep them out
  of the installed runtime.
* Begin code review at src/imperio_desktop.py, desk_session.py,
  desk_intent.py, desk_ground.py and desk_actions.py. The speech
  and model owners are independent. Watch UIA lifetime, current
  speech and scene, focus, packet age, postconditions and termination
  of every child. Leave the 850 ms audio-age budget intact.
