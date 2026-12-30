# Reviewed inline disclosure

`src/desk_expand.py` handles one explicit `expand` or `collapse` operation on
an inline native UIA TreeItem or Group. The planner and the speech checks are
upstream. The dispatch surface accepts an immutable Action with an Item whose
observed ExpandCollapse state is exactly 0 for expand or 1 for collapse.
Partial states, leaves, toggle hybrids, combo boxes, menus and browsers are
outside this surface. There is no invocation, pointer or keyboard fallback.

## Integration boundary

* Keep `Action.review` true. Pass the approved Action by identity, the original
  Scene and the observing apartment's live ReviewWatch to `execute_expand`.
  The watch must pin this same Action and Scene. An approval boolean, an
  equivalent object or a consumed watch cannot authorize another request.
* The observer must cache ExpandCollapse state in Item and compare it on
  revalidation, including the review interval. Include the pattern in label
  uniqueness and the state in the control fingerprint. Review the exact app,
  operation and complete label. Use the existing revocation and focus guards.
* The observer notification precedes a second full preflight. Compare native
  root and provider identity, label, geometry, client ownership, current live
  pattern state, all alternatives and the active HWND. A branch to collapse
  must have visible verified descendants and no selected or focused raw
  descendant, including offscreen and unpublished rows. A branch to expand
  must have no visible descendants.
* Call the UIA pattern once. After a send the result can be uncertain. Never
  replay or infer a rollback. A successful result requires two consistent
  full observations, the requested state on the same live provider and
  evidence of children appearing or disappearing. A changed state bit alone
  is insufficient. Verify raw membership, current raw ancestry back to the
  parent, same native window and process, and intact providers between reads.
  An enabled owned popup, different foreground, unexpected outside change,
  child window boundary or conflicting label fails the check.
* A successful expansion returns the sorted UID tuple of visible verified
  descendants in `Result.disclosed`. Collapse returns the empty tuple. The
  tuple is a scope constraint only. A later action requires its own speech
  authorization, review and revalidation of the live parent relationship.
  COM references stay on the observing apartment.

## Inert checks

Run from the repository root in native PowerShell with the development
interpreter.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\revision\expand_checks.py -v
```

All 11 tests passed through `desk_actions.execute` in the integrated working
tree. They use in-memory providers, a real ReviewWatch and mocked window
queries. Coverage includes copied consent, replay, revoked permission, loss
of focus, stale states, conflicting labels, popup and provider changes,
missing or foreign children, selection safety, nested reparenting, late
replacement and the exact sorted visible descendant set. These checks do
not validate a Windows provider, speech recognition or a desktop release.

## Separate live fixture

Run just one command at a time in an exclusive desktop test window with the
application and other input owners closed. Each command opts in to displaying
one generated native window in a private child. Its only controls are synthetic
Win32 tree rows. Start with the untraced development check.

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\revision\expand_window.py --live
```

Once a release containing the dispatcher has been installed, run the same
fixture from the checkout with that release's private interpreter.

```powershell
& "$env:LOCALAPPDATA\Programs\Imperio\.local\py\python.exe" -I -B -X utf8 bench\revision\expand_window.py --live --installed
```

In installed mode both the controller and child require a canonical private
interpreter below the installed host and an isolated search path. The parent
checks the real module paths and loader origins, records their SHA-256 hashes
and rechecks them on completion. The checkout supplies the test driver.
This tests installed code with a scripted approval channel. It does not test
Start launch, physical consent or the voice planner.

The frame test can reuse `runtime_root(args.installed)`, `module_hashes(root)`
and `with owned() as (token, window, focused, observe)`. Remove any temporary
bench import directory from `sys.path` before validating the interpreter.
The child inherits the private runtime through `sys.executable` and checks
the corresponding mode again before showing a window.

The fixture locks the input-owner mutex, pins a local child to a job object,
checks its PID, HWND, synthetic caption and foreground, and prints source
hashes. The host starts only the Session observation worker. It submits
synthetic pre-bound Actions through `Session._dispatch`, scripts only exact
fixture review replies and tests a decline, withdrawal at dispatch notice,
approval to expand, decline to collapse and approval to collapse. The child
reports its native tree state, visible row sequence, hierarchy, selected
handle and notifications independently of UIA. No microphone, models,
activation keys or pointer input are involved. Add `--diagnose` for dispatcher
exception locations, owner counters, read durations, state and shown-row
counts. The diagnostic trace skips per-line events.
Do not use the diagnostic mode for latency claims.

## Fixture diagnostics

The first live attempt after 71da268 stopped during the first private child
sample, before the observation worker, approval or executor. The branch33b
log recorded only "Fixture changed". It cannot distinguish a foreground
transition, window mismatch, unexpected native selection, row order or
ancestry. This was an invalid fixture trial with no product result.

The fixture now sets up the selection and top visible row once after showing
the native control, before handing it to the observer. It uses the Win32
constants in the private pywin32 package and explicitly masks the expanded
bit. It compares two native state reads, both root and child sibling links,
row count, caret, parent links and the full visible sequence. On failure it
emits the failing checks and synthetic row positions without handles or
labels. No repair or retry is permitted after the initial handshake. Two
additional in-memory oracle tests passed, including selected but closed,
previously expanded and partial states, a scrolled viewport, disagreements
between state reads and a foreign parent. All 13 inert tests passed. A live
rerun is needed to determine which failure, if any, remains.

## Collapse scope regression

The original visible-row-only check let all eight synthetic counterexamples
reach the fake Collapse call. A selected or focused descendant can be missing
from the published rows. Focus can also change during review or a new raw
provider can reuse an existing identifier. The dispatcher now compares all
raw descendant providers before and after the notice and again after the
last review check. It requires explicit, consistent negative focus and
selection evidence. It also checks the independent focused element against
the subtree. Unknown state, a selected offscreen row or a changed set of
providers blocks dispatch. These checks read identities, flags and patterns
without requesting hidden names or values.

All 18 inert tests passed after this change. The new cases include a stale
selected snapshot of an offscreen row and a stable, unselected hidden
provider that can safely remain in the branch. This does not establish
support for a native provider that omits the required state properties.

## Tree33c owner check

The second live fixture passed the initial native oracle and the declined
review. Withdrawal returned a refusal before the dispatch observer could
revoke the request. The dispatcher trace at c55b97e points to line 43
in the first geometry check. The enabled-popup lookup differed from the
original window. The trace did not record whether it was a null result or
an actual other HWND. No pattern operation was attempted and no native
change was observed. This does not test the provider's expansion behavior.

At 596af78 the dispatcher checked the native lookup and its error separately,
verified an enabled visible top-level owner and demanded that its last
active popup was itself. A null lookup with no error led to an independent
owner check. That version rejected any additional owned surface.
The live fixture now emits dispatch notices
and, with `--diagnose`, a separate owner sample after the request. This
later sample is diagnostic only and never grants dispatch permission.

## Tree33d and Tree33e

Tree33d confirmed a null lookup and a refusal during the independent scan.
Tree33e added anonymous counters. The dispatch scan found the original
window, zero unresolved roots and two other windows rooted at the owner.
The separate fixture sample found two hidden, disabled, zero-area windows
inside the fixture process, one directly owned and one indirectly owned.
Neither had the no-activation extended style. Both trials stopped before
the withdrawal observer. No provider operation was attempted.

The current check retains the native error, enabled-popup, last-active
popup and foreground guards. It requires a complete ownership scan even
when the enabled-popup lookup returns the original HWND. Only previously
observed inert surfaces may coexist with the original owner through the
operation. The first executor preflight records an in-memory baseline.

* Each additional top-level surface rooted at the owner must share its
  process. Every direct owner link must reach the original window through
  the enumerated set. Missing links, repeated handles and cycles fail.
* Both Win32 flags and live queries must prove the surface hidden and
  disabled. Its window and client rectangles must have zero area. Its
  thread must be known and readable. Active, focused, capturing, menu,
  move/resize and caret windows must not belong to an inert surface.
* The scan checks each descriptor twice and retains the ownership edges,
  handles, thread identifiers, styles and rectangles only on the observing
  apartment. The baseline must match after the dispatch notice, immediately
  before the call, in each postcondition sample and at handoff. No new
  window can inherit authorization. An ordinary popup remains blocked.
* The scan reads no window labels or content. For unrelated top-level
  windows it checks only root ownership. It neither activates any helper
  nor queries its UIA content. There are no exemptions based on class,
  process name, number of windows or specific fixture identifiers.

All 28 in-memory tests passed on the integrated working tree. New coverage
includes a stable indirect chain in both directions, conflicting flags,
nonempty bounds, cross-process and cyclic links, active input state,
changes within a scan and after the notice, and a new inert window
after dispatch. These tests do not establish native provider behavior.

## Tree33f and the child message loop

The real decline and withdrawal passed. The approved expansion made one
native attempt, the child reported an open branch and one notification,
and the product refused to verify completion. The trace reached the
1.45-second timeout with four ownership scans. Three precede the native
call, leaving a single postcondition scan. The log does not show whether
that first read saw both children.

The original child slept for six milliseconds between message polls.
A series of synchronous native provider calls can repeatedly wait for the
next poll. The fixture now wakes for window work or a private auto-reset
event via `MsgWaitForMultipleObjectsEx`. Pipe commands are framed and
queued before signaling. A combined wakeup cannot discard requests and
an incomplete final command is an error. The native oracle, required
approval, postcondition count and production deadline are unchanged.
Tracing may also contribute latency. The previous run alone cannot
separate those costs.

All 32 inert tests passed. New coverage checks split and combined pipe
messages, queue publication before signaling, native and pipe wakeups,
early commands, invalid waits and rejection of foreign interpreter or
import origins. A live test is still needed to verify the event-driven
child with the actual Win32 provider.

## Tree33g and Tree33h foreground readiness

Both the tree and frame trials in each run stopped at the shared foreground
handoff. Neither reached an approval or a product operation. No flags of
the fixture's window thread were recorded, so the four setup failures
cannot establish whether Windows refused activation, another foreground
appeared or the handoff was still pending.

The existing Chrome and Qt setup in `bench/acceptance/controller.py` waits
for an owned window and limits UIA focus requests to the original foreground.
The Qt child also requests activation after showing its form. The older
tree fixture sampled the result once after a short wait.

The shared Win32 fixture now reports a `foreground` stage for both trials.
It counts missing, unchanged, different and fixture foreground observations
without recording external HWNDs, titles or process information. The child
reports its own activation and focus message counts, visibility, enabled
state, minimization, no-activation style, active window, keyboard focus
and whether its window is foreground.

During setup only, the controller waits up to four seconds. It may make one
UIA focus request and one standard foreground request for the authenticated
visible fixture window if the original non-null foreground is unchanged.
An observed different foreground, a lost fixture foreground or lost
identity stops acquisition. No thread input attachment, simulated input,
permission change or restoring an unrelated window is used. A successful
handoff requires 150 ms of stable foreground and confirmation from the
window's own thread with the original synthetic state still intact.
No focus request is available to the tests once the handoff succeeds.

All 35 in-memory tests passed, including delayed readiness, a missing
foreground, another window becoming foreground, loss after acquisition,
an invalid target and denied activation.

Tree33i then reached the readiness timeout. The child reported a visible,
enabled, active normal window, one activation and one focus notification.
Keyboard focus within its own thread belonged to the window. The tree
was unfocused. The global foreground remained the original window across
all samples. The root UIA focus call returned, the ordinary foreground
request was denied and neither test proceeded to the product. A focused
child alone would still be insufficient evidence of foreground ownership.
No alternative activation was attempted after the refusal.

## Limits

This is deliberately narrow. A changing layout outside the branch,
virtualized providers that cannot prove ancestry, automatically moved
selection, a disclosure represented solely by a button, and a collapsed
provider that still reports visible children can prevent verification.
Observations are capped at 96 scene rows, 128 raw descendants, 24 visible
child rows, 32 raw parent hops and 32 additional owned windows. The postcondition sampling deadline is
1.45 seconds. A blocking provider call can exceed that deadline. UIA
snapshots cannot prove the absence of an unobserved transient change between
reads or prevent application-specific effects of an approved expansion.
