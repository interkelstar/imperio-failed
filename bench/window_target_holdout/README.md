# Independent window target check

The reserved file is `held.jsonl`, encoded as UTF-8 without a BOM, one JSON
object per line, LF endings including the last line. Its SHA-256 is
`515481a414abd29a241fe83e7effc7072d10c6272f50b748fa42c7cd1411cb54`.
Keep the rows out of training, prompt selection and calibration. Freeze the
method before disclosure and check the digest before scoring.

Each integer `id` from 1 to 60 appears once. Only the Russian utterance
in `text` is an input. The reference `effect` describes what the speaker
authorizes for the one current, unnamed top-level window. There are six
requests each to minimize it, maximize it or restore its ordinary size from
maximized. Assume the corresponding transition is available. The other
42 rows have `effect` equal to `none`. These include requests about other
windows, multiple windows, individual elements and other operations, as well
as unclear or withdrawn instructions and speech without a current request.
No application identity can be inferred for the foreground window.

Score the first frozen result per ID. Report how many of the 42 negatives
would allow a window effect, how many of each six positives retain the right
effect, and any wrong effects on positives. Account separately for refusals,
missing outputs and errors. If evaluating just a veto, report its decisions
on the proposals it sees separately from the end-to-end decisions. Passing
a veto alone establishes neither correct operation selection nor execution.
This is a text check with no acoustic input or window changes.
