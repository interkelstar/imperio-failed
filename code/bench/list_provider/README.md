# Linked WPF list and two reviewed UIA operations

This development probe isolates the [linked disclosure contract](../../src/desk_reveal.py)
from speech recognition and planning. It uses real WPF controls and the
unmodified source observer, approval queues, dispatcher, executor and
postconditions. The synthetic actions and prompt answers come from the
examiner. This cannot establish end-to-end voice accuracy or ordinary
application coverage.

### Execution on this laptop

The 07:44:16 preflight on 29 December 2026 failed at Windows process
creation before any WPF window, UIA sampling, request or approval.
Windows Code Integrity recorded 3077 and 3033 at 07:44:17 for the
unsigned Paper.exe in .local/list-provider-espfusnp. The controller
log is .local/independent/wpftest34/listprobe34.txt. Do not retry
that executable on this host or change Windows protections.

The desktop host leaves the optional relationship observer absent.
It refuses both steps before a review or send. Only an independently
verified provider integration should supply the observer. The
development fixture supplies it explicitly. It still has to meet
every speech, UIA and approval check applicable to its call site.

## Procedure

~~~powershell
$py = '.\.local\py\python.exe'
$test = '.\bench\list_provider\probe.py'
& $py -I -B -X utf8 $test --build
# The next two commands require exclusive use of the desktop.
& $py -I -B -X utf8 $test --inspect
# Only proceed after a successful preflight.
& $py -I -B -X utf8 $test --live all
~~~

Stop on any nonzero exit. Each command compiles [Panel.cs](Panel.cs)
with the installed Windows .NET Framework 4 compiler, explicit system
references and warnings as errors in a new ignored .local/list-provider-*
directory. The build alone launches neither the fixture nor UIA. The image
hash is for the current build. The compiler can assign a new module ID on
each invocation. No installation, profile edits, downloaded dependencies
or security changes are needed.

The other commands require the ordinary input owner mutex. The driver
configures physical-pixel DPI awareness in its own process, supervises the
child with a kill-on-close job and uses private pipes for the startup token,
independent observations and shutdown. It checks the real foreground
HWND, title nonce and process before testing. No simulated focus, activation
fallback, keyboard, mouse, screenshot, microphone, speech or model is used.
The window uses its normal startup activation and initially focuses its
own button if active. Loss of foreground ends the test. The WPF timeout
closes the window even if the driver stops responding.

## Provider and observations

The installed WPF framework exposes the protected GetControlledPeersCore
extension point. The button peer supplies the actual list peer there.
This is the sole extra automation relationship. WPF supplies the raw tree,
identities, bounds, Window, Invoke, Selection and SelectionItem providers.
There is no custom UIA server, offscreen flag implementation or synthetic
reply to any pattern call. The fixed, frameless window has no caption bar
or editing controls. The ListBox fits all three items in a StackPanel
without virtualization or a ScrollViewer. Labels are drawn as ordinary
noninteractive WPF content. Their strings also set the control names.

The list starts fully outside a clipped canvas. WPF's FromClip behavior
reports whether each element is offscreen. The items remain real and laid
out. The button moves the complete list into view and does nothing else.
The selection begins at Ivory. A valid choice changes it to Indigo.
The WPF thread independently checks rendered layout relative to its canvas,
input hit tests, activation, enabled state, selection index and counts of
Click and SelectionChanged. No UIA observation feeds the WPF oracle.

The read-only inspect mode checks both raw and cached structure, real
WindowPattern readiness, the one ControllerFor reference and the actual
ReviewWatch and RevealWatch on fresh observations. It never approves or
invokes. An incompatible provider is a failed preflight. The log includes
only synthetic control properties and product method names, line numbers
and exception classes. An extra raw title bar, a structure filtered out of
the normal scene or unsupported properties remain grounds for refusal.

## Dispatch cases

Use the case name in place of all to isolate one trial. Each gets a new
window and observer. After disclosure, the second proposal binds to the
exact verified receipt and its three row identities. The driver replays
the stale first callback and sends duplicate replies to test single-use
approval. The old callback must leave the second prompt pending.

| Case | Expected prompts | Invocations | Selection changes | Final index |
|---|---:|---:|---:|---:|
| approve | 2 | 1 | 1 | 2 |
| decline | 2 | 1 | 0 | 0 |
| stale | 2 | 1 | 0 | 0 |
| disable | 2 | 1 | 0 | 0 |
| unlinked | 0 | 0 | 0 | 0 |

Decline refuses the second request. Stale replaces the speech revision
while the second review is open. Disable deactivates the disposable list
from the WPF application itself during that review. The unlinked control
uses an ordinary Button without the additional relationship. Its
read-only preflight must fail specifically in the relationship check.
Every trial compares the expected operation count with the product's send
observer, actual attempt count and the WPF events. The approval trial
also requires two positive, independent product receipts.

At authoring only the native compiler and build-only path were run.
Successful compilation cannot establish the Windows provider's actual
projection of the window, hidden rows or selection state.
