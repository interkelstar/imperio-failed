# A reviewed button can expose a list

29 December 2026. The [observer](../../src/desk_reveal.py) itself makes
no calls to Invoke, Select, SetFocus, keys, clicks or input injection.
No plan, speech authorization or review can be supplied by this module.
The host is responsible for sending any independently approved operation.

The [historical gap](../native_gap/README.md) includes five missed requests
to show a list and choose a particular row. A changed button caption,
proximity or the appearance of an unrelated control cannot establish
which list the user meant. The first receipt covers only disclosure of a
specific list. Only a separate second receipt can verify the requested
selection. Neither can certify causality or hidden application effects.

## Required provider contract

* One named, visible and enabled Button exposing only Invoke in the
  app's action cache. Require a reviewed explicit request to reveal options
  and choose one, plus a separate unambiguous requested row. Never attach a
  continuation to an arbitrary invocation. A browser, an editor, incomplete
  frame, duplicate UID, private window or unknown role cannot qualify.
* Before review, the button's
  [CurrentControllerFor](https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomationelement-get_currentcontrollerfor)
  must refer to exactly one observable offscreen List. Require the button
  and list to be direct children of the same stable parent. Require one to
  sixteen named direct ListItem children in the raw tree before and after.
  Their [selection containers](https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomationselectionitempattern-get_currentselectioncontainer)
  must point to this list. Compare cached selection bits and live patterns
  with the list's [current selection](https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomationselectionpattern-getcurrentselection)
  and disallow multiple selection. An initially selected row may remain
  selected. This path cannot select it again.
* Require an enabled, visible, nonmodal foreground root with WindowPattern
  reporting ready for user interaction. Reuse the expansion ownership,
  popup, native handle and client checks. Check focused element, process,
  root, all live provider identities, raw ancestry and order, names, flags,
  geometry, class, automation ID and framework. Check the original invoke
  restrictions and mutable-field protection again. Require the same visible
  button and unchanged unrelated states. Confirm visibility with UIA hit
  tests at the button and row centers. Geometry can only veto.
* The button association, individual selection patterns, parent and UIA
  references must survive disclosure. Only the list and its direct rows
  can change offscreen status and bounds. Two distinct fresh observations
  must agree. First a hidden frame may persist. Once visible, any failure,
  disappearance or drift terminates the check. The post-send observation
  budget is the existing 1.45 seconds. A blocking external provider can
  exceed that budget. An overdue result cannot verify the operation.

## Integration boundary

Source c952809 connected this contract to the desktop session.
f82b222 fixed a collision between the normal read token and linked
list monitoring on the UIA apartment. 6f8bb4a requires agreement
between live and cached row frameworks and excludes Qt before the
first review and at the final helper choice. The separate Qt path
can also move focus. 8c1080a rejects a toggle or other substitute
when speech requires a disclosure before selection. No installed
or live proof of this contract. The five historical omissions remain.

The [late-read tests](republish.py) found four cases where a form
scan could outlive the final validation of the requested row. A
changed AutomationId, hidden list, changed controller or focus inside
the same window still led to a Select on the double. Recheck the
live providers and their ancestry, state, selection, relationship,
geometry and focus after that scan and on both receipts. This narrows
the race. A provider can still change after the last read.

Also keep the second receipt's deadline active around the snapshot
and through the last focus call. The tests advance the monotonic
clock by two seconds at three distinct points after Select. An
already attempted operation must never be replayed. A synchronous
fixture initially retried the planner on interruption. It now mirrors
the production queue's cancellation after a send. All 40 checks in
republish, reveal_checks and reveal_dispatch passed using doubles.

The first [native WPF trial](../list_provider/README.md) stopped
before process creation. The desktop host leaves the provider absent
and refuses the chain before any dispatch. There is no setting, speech
string, model choice or window property that can enable this capability.

Keep the observer with the original Access on the UIA apartment. Never
transfer COM references through Result, the coordinator or across gestures.
Keep the exact reviewed action identity, speech, scope, cancellation and
revocation signals. In particular the current boolean approval used for
generic Invoke or Select is insufficient here.

1. In the native review job in Session._dispatch, create
   `ticket = RevealWatch(access, review_watch, valid)` directly after the
   normal ReviewWatch over a new full snapshot, before showing the prompt.
   Reject this proposed chain outright if any prerequisite fails. Do not
   silently fall back to an unverified press.
2. Keep the existing review observations. On every subsequent full read,
   including reads by the polling apartment while the prompt is open,
   call `ticket.observe(access, scene, valid)`. The explicit pre-Invoke
   equivalent is `ticket.verify(access, scene, valid)`. The caller must
   invalidate on a failed or skipped observation, a new revision, rejection,
   a scope change or any uncertain dispatch. Use `ticket.invalidate()`
   and discard it on the owning apartment. A failed ticket cannot recover
   after a provider reappears. Unobserved changes between UIA samples
   cannot be excluded. There is no atomic snapshot of all providers.
3. Keep the complete normal execution path including the dispatch observer,
   require_invoke, provider checks and recheck_control. With that final
   fresh scene, call `ticket.bind(access, access._latest, action, approved, valid)`.
   Require `approved is action`. Keep the normal final guard and attempt
   marker immediately before the single Invoke. Any failed send is terminal.
   Do not repeat it, infer rollback or call confirm after an uncertain send.
4. Only after a successful return call
   `result = ticket.confirm(access, valid, active)`. The caller owns proof
   of actual dispatch. A Result here attests only the visible list.
   `result.disclosed` contains row UIDs in observed order. It constrains
   subsequent binding and cannot supply authority. An observation failure
   following an attempted send must stop the sequence as uncertain.
5. Continue `observe` on every read between reviews, including any full
   read by a different job on the same apartment. The original review
   event may now close normally. Only the original exact request can
   propose a fresh, unique, unselected row within the disclosed set.
   Reapply all grounding, check and speech gates. Use a new ReviewWatch
   with `before is result.scene`, a new event and an independent fresh
   scene. Call `ticket.verify_choice(access, scene, second_watch, valid)`
   before the second prompt. Keep observing during that review.
6. After a second explicit approval and the normal final provider and
   control checks, call
   `ticket.bind_choice(access, access._latest, choice, approved, valid)`
   on a newer frame. Require `approved is choice` for this exact choose.
   No click path. Keep final cancellation checks, attempt accounting and
   independent post-selection verification in the normal executor.
7. After exactly one Select, require ordinary verification of that row.
   Call `ticket.confirm_choice(access, scene, valid)` with the fresh
   post-selection scene while the second review and exact request are
   still current. Only the consumed second approval is eligible. Require
   the original list, rows, ownership, ancestry, control states, ordering,
   geometry and live providers. All rows except the requested one must
   be unselected. The entire selection is cross-checked before and after
   checking the selected row's ancestry. Focus may remain unchanged or
   move to the exact selected provider, as confirmed by GetFocusedElement
   and the focus flags. Any other change fails. Reject any conflicting
   intermediate sample instead of retrying an uncertain selection.
   The final Result has no disclosed UIDs. Success and failure both
   terminate the ticket.

## Coverage limits and a possible separate chrome check

The narrow positive double has a root, a named group, button, hidden list,
two hidden rows and an unrelated checkbox. All six raw descendants appear
in the full observation. Try a disposable frameless native window with a
provider implementing those facts and the native Window, Selection and
SelectionItem patterns. A raw title bar, unnamed layout container, virtual
row, scrolling list, focus transfer or missing relation currently refuses.
Even a single raw TitleBar is enough. Access.cached_item deliberately
omits it. Standard framed windows can therefore be excluded. A real
provider meeting the contract has not been demonstrated.

A separate extension could try to account for a single non-client caption
leaf rather than dropping unknown nodes. First require a direct raw
TitleBar child of this root, the same native HWND and PID, no descendants,
no focus, editable states, interactive patterns or hit area inside the
client. Compare its independent native title-bar geometry and child state,
then pin all raw flags, UID, provider, ancestry and caption over every
sample. Reject unknown values, a menu, enabled system button, extra raw
children or changes. A real title bar may itself support system gestures.
Until inertness can be demonstrated the module rejects this branch.

For a list materialized only after Invoke, one could observe exactly one
new list with no selected row inside a previously pinned group. That does
not identify its prior selection or distinguish asynchronous insertion.
This module refuses that case. No existing Qt fixture was changed.

## Validation

```powershell
& .\.local\py\python.exe -I -B -X utf8 bench\revision\reveal_checks.py -v
& .\.local\py\python.exe -I -B -X utf8 bench\revision\reveal_dispatch.py -v
```

Nineteen tests passed with in-memory doubles. They cover separate reviews,
stale frames, changed providers and selection, controller mismatches,
absence of a pre-existing list, hidden editors, unknown raw chrome, focus
and geometry failures, expiry, cancellation and attempted reuse, both
allowed focus outcomes and a late change of selection container. The test
patches focus, native geometry and sleep. No window, actual selection,
application session, model, UIA client or input action was used.

The eleven [integration cases](reveal_dispatch.py) use the actual
decision and dispatch routines with doubles for planning, approval,
COM and synchronous submission. One additional path exercises two
real idle iterations of the apartment loop with an inert observer.
It would fail if observation lost its separate tab read token.
Cases include a failed first selection receipt, missing association,
second review refusal and a live framework conflict. No visible
operation, user review or system input.
