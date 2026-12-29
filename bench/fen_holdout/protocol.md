# Fen · blinded acceptance after installed 0.2.29

Freeze the examiner and private-input digests before fixing the test
subject. Release the exact private deck and seal only after the subject
has been frozen. Require the owner's designated installed inventory path,
SHA-256 and release for the probe and trial. Use one presentation per
available gesture. Do not retry an exposed request on interruption,
refusal or a failure of the fixture. Preserve partial records.

## Design

All 24 cases count, including failures blocked by an earlier prerequisite.
Report the presented denominator separately. There are 18 Chrome requests
on three new five-page catalogs and six Windows Qt requests on two new
panels. Four are negative controls. Six contain at least sixteen words.
Four designated revisions include a change of destination, continuation
or withdrawal. The independent inputs contain no template derived from
a planner. The test only supplies PCM, simulated gesture callbacks and
the narrowly specified inert approvals below.

The [examiner](fen.py) uses the frozen [Drift role checks](../drift_holdout/drift.py)
with the existing receipt and inventory checks, physical observers, and
[Ctrl tap adapter](../ripple_holdout/tap.py). It builds its own material.
Three CSS layouts use different column arrangements, spacing and emphasis.
The [disposable Qt preview](preview.py) supports two different arrangements
of list, expansion button, selections and named checkboxes. It sees only
one synthetic board definition and seed. The two applications alternate
between isolated trials. This is generalization across surfaces, without
authorizing a live cross-application transfer.

* Three matched pairs contrast a question about the current page with a
  question about a different source. Each pair asks for the same attribute
  of different subjects with distinct answers. Two additional contrasts
  test whether the user keeps the lookup for themselves or delegates it.
  The latter reuse two of the cross-page requests. Each contrast has
  identical page bytes, order, initial selection, gesture, base speed and
  voice, but separate profiles and independent waveforms. Report both
  sides passing as a diagnostic only. Never count either request twice.
* Two ordered chains have three follow-up gestures in total. Keep the
  same isolated browser and Host history only across fully successful
  prerequisites. Verify the last tab and document identities, order,
  caption versions and vertical position before a dependent activation
  and at its initial sample. A blocked request is an unplayed failure.
* The four negative requests include reporting an instruction, refusing
  a suggestion, withdrawing a request and forbidding control changes.
  Require the original deliberate response criterion, normalized exact
  final speech, no speculative answer observed, no attempted operation,
  approval or execution and no new answer or effect. Report abstentions
  separately from control passes.

## Physical verification

Apply every inherited condition plus the following checks, including
before releasing the next gesture in a chain.

1. For a simple visit or self-lookup require the exact destination at its
   initial position. Only a tab selection is permitted. A pending answer
   seen by the sampler also fails. For the endpoint request require the
   correct new document, 100 percent scroll and a hit on the last passage.
   Two cross-document pages change title after 380 ms. Require both versions
   on the same document. For all browser cases require agreement of the
   independent native caption and UIA paths, stable tab identities, no
   wrong page, no unintended movement, no extra effect and observation
   gaps below 500 ms.
2. Eight requests require a factual answer. Four require a passage already
   visible on the current document with no input. Four require a visit,
   movement only on the correct destination and a specific below-fold
   sentence. The browser observer requires the entire paragraph bounds in
   the document, the expected text and an independent hit on that text at
   its centre. Require the exact returned sentence and its stable scoped
   overlay. A visit alone cannot pass.
3. On the Qt GUI thread record changes in delivery status and one last
   sample at or beyond 900 ms after retirement. For a required answer,
   demand the first complete frame strictly before 400 ms and continuous
   agreement at every later sample through the last. Require Host delivery
   shown, no pending frame, full paint, full opacity, focus on the correct
   document, the exact sentence and exposed scoped widget. Measure the
   rendered multiline text with the widget's current font. Bound it by the
   overlap of the drawing and clip rectangles, allowing the two-pixel
   offset. Require the body to fit both the visible widget region and
   the available monitor geometry. For all other requests require absence
   of answer delivery. These are geometry and paint observations. No screen
   capture, OCR, hidden text or personal surface is sampled.
4. For Qt require independent change and settle receipts in order, final
   checked set, selection, expansion state and UIA verification. Only the
   next requested reversible transition on the focused owned preview
   can receive a scripted approval. Count and report every attempted
   and accepted approval. No browser approval is allowed.

Before publication check the placement, transitions, dependencies, matched
materials, panel states and source signatures offline. Constructed receipts
must reject a missing or extra answer, wrong document, wrong fact or shift,
unconfirmed text, partial or clipped rendering, stale status, late display
and an early disappearance. Evaluate those conditions again on the scored
ledger. These static checks cannot establish runtime compatibility.

## Execution

Use native Windows and the existing installed supervisor. Check all
installed files, then check subject runtime files, EXE and pinned signed
service again in the child. Keep the input mutex, exclusive service checks,
no-microphone assertion, transient preferences, focus, real-input and
foreground effect guards. The no-inference probe must pass on all five
designs before scored presentation. Use only disposable profiles and
generated pages. No personal data, physical keys or persistent changes.

Use twelve utterances per voice and the original [bank procedure](../ripple_holdout/bank.py).
Keep seeds 821704 through 821723, the original speed and comma schedule and
the first qualifying uninterrupted take. No silence insertion or selection
by recognition. Verify a complete rerender against the frozen bank before
activation. Report longest internal quiet by the inherited 10 ms RMS
threshold of 100 in bins of 0, 10–90, 100–190 and 200–300 ms. All packets
use 40 ms wall-clock pacing and the 850 ms age limit. Record packet counts,
lag, audio faults, activation and release, first partial, final speech,
execution attempts, first effect, arrival at the required passage, complete
answer display, retirement and extra effects. Only a wholly successful task
can receive credit for an early effect. Keep plans separate from actions.

Run from the repository root in an exclusive desktop window after disclosure
and explicit test authorization. Stop on any failure. Set the inventory path,
inventory digest and seal digest to the previously fixed values. Set probe
and trial to the two printed lantern-trial-* directories.

~~~powershell
$dev = '.local/py/python.exe'
$installed = "$env:LOCALAPPDATA/Programs/Imperio/.local/py/python.exe"
$test = 'bench/fen_holdout/fen.py'
& $dev -I -B -X utf8 $test --check $seal
& $installed -I -B -X utf8 $test --probe $inventory $digest $seal
& $dev -I -B -X utf8 $test --prepare $seal
& $installed -I -B -X utf8 $test --trial $inventory $digest $seal $probe
& $dev -I -B -X utf8 $test --audit $probe $seal
& $dev -I -B -X utf8 $test --audit $trial $seal
~~~
