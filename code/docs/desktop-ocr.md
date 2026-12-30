# One-shot Windows OCR experiment

## Result on the development laptop, 28 December 2026

**Useful for locating a candidate passage in a simple, readable region.**
Confidence is insufficient to dispatch an action, associate a table value
with its row, or certify an exact identifier, date or amount. The same
recognition errors recurred in all three repetitions. Repetition alone
cannot corroborate the result.

The local [Windows.Media.Ocr](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr?view=winrt-26100)
service exposed `ru`, `en-US` and `en-GB`. A `ru-RU` request resolved to `ru`.
Both English requests resolved to their respective locales. The reported
maximum dimension was 10,000 pixels. This worked in the development
interpreter without an MSIX identity. Microsoft specifies package identity
for supported desktop use. Treat availability in an unpackaged process as
an observation on this system. It cannot be assumed on other installations.
The adapter remains in the benchmark and is absent from the shipped runtime.

| Synthetic layout | Exact text | Same numbers in order |
|---|---:|---:|
| Russian, 11 and 14 px | 0/4 | 2/4 |
| Russian, same pixels doubled | 4/4 | 4/4 |
| Russian, 18, 24 and 32 px | 6/6 | 6/6 |
| US English, 11 and 14 px | 4/4 | 4/4 |
| US English, same pixels doubled | 3/4 | 3/4 |
| US English, 18, 24 and 32 px | 6/6 | 6/6 |
| British English, Calibri | 1/1 | 1/1 |
| Mixed Russian and English, Arial, one pass per language | 0/2 | 1/2 |
| Two-column schedules, one per language | 0/2 | 2/2 |
| Russian, 1,920 × 1,080, twelve lines | 1/1 | 1/1 |
| Blank, light and dark | 2/2 | — |

At 14 px the Russian recognizer misread the day 16 as two letters and a
preposition as 8. At 11 px an amount retained its digits but the currency
word changed. Lanczos enlargement helped these Russian samples, yet it
removed the colon from 12:45 in a dark English card. Both table reads gave
all the labels followed by all the values. The order of the numbers looked
right even though the row relationships were lost. Mixed-script recognition
substituted visually similar Cyrillic letters for Latin ones in Russian mode.
English mode distorted Russian words and introduced digits.

The [probe](../bench/ocr/probe.py) generates RGB images in memory using
Pillow and Windows fonts. Each main language uses one four-line passage
repeated at five sizes on two backgrounds in Segoe UI. Small-card resizing
is a benchmark comparison only. The 36 conditions are correlated, not 36
independent examples of language understanding. Each ran three times at
the same resolution. All three readings matched in every condition.
The first reading is scored after case folding and collapsing whitespace.
Character edits count Levenshtein distance over the entire passage in
expected reading order. Numeric comparison preserves internal punctuation.
Neither test can measure semantic correctness.

In the final run the first Russian call took 118 ms, including initial
WinRT imports and worker startup. The first US English call in that same
process took 25 ms. Per-card medians over three warm calls ranged from
15 to 31 ms on the small fixtures and reached 62 ms on the full-HD card
(72 ms maximum). The clock includes worker submission, initialization,
RGB conversion, copying, recognition, result extraction and disposal.
It excludes synthetic image preparation and resizing. There was no screen
capture, audio or user interaction. This is neither application latency
nor a measurement of native OCR under a controlled system load.

## Boundary and lifetime

[reader.py](../bench/ocr/reader.py) accepts immutable packed RGB24 bytes,
dimensions, one requested locale, a revocation event and an absolute
`time.monotonic()` deadline. It creates no host process, file, model
download or screen capture. Each call initializes an MTA on the caller's
worker thread, converts the pixels to BGRA and creates an owned
[SoftwareBitmap copy](https://learn.microsoft.com/en-us/uwp/api/windows.graphics.imaging.softwarebitmap.createcopyfrombuffer?view=winrt-26100).
It polls [RecognizeAsync](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr.ocrengine?view=winrt-26100)
without registering Python callbacks. A cancellation request discards
the result and requests native cancellation. The worker waits for terminal
status before closing the operation and bitmap and releasing its apartment.
The deadline rejects stale output. It cannot force a hung native operation
to return, so this code must stay off input and UI threads.

The limit is 3,840 × 2,160 pixels by area, up to 128 lines and 8,192
characters. Overflow discards the entire response. Only status, locale
and plain text leave the adapter. No coordinates are exposed. A future
caller would still have to restrict any source image to an authorized,
unprotected active surface, revoke on physical input, focus or speech
changes, recheck the revision before display and keep the result transient.
The text remains untrusted. It cannot authorize action or replace a missing
postcondition. Missing packages or locales must permit a safe refusal.

## Reproduce in isolation

Only the separate wheel directory and target library under `.local/ocr`
are needed. No Windows language package was installed and the development
interpreter's packages were left intact. The
[pinned wheels](../bench/ocr/requirements.txt) include the
[PyWinRT OCR projection](https://pypi.org/project/winrt-Windows.Media.Ocr/).
Pillow is used only for synthetic rendering. Run on CPython 3.12 x64 for
Windows from the repository root. Skip the first two commands if the
isolated library is already prepared.

```powershell
.local\py\python.exe -I -B -X utf8 -m pip --isolated --disable-pip-version-check --no-cache-dir download --require-hashes --only-binary=:all: --dest .local\ocr\wheels --index-url https://pypi.org/simple -r bench\ocr\requirements.txt
.local\py\python.exe -I -B -X utf8 -m pip --isolated --disable-pip-version-check --no-cache-dir install --require-hashes --only-binary=:all: --no-index --find-links .local\ocr\wheels --target .local\ocr\lib --no-compile -r bench\ocr\requirements.txt
.local\py\python.exe -I -B -X utf8 -X faulthandler bench\ocr\test_reader.py -v
.local\py\python.exe -I -B -X utf8 -X faulthandler bench\ocr\probe.py --show-synthetic
```

Seven checks passed on this laptop. They cover invalid input, bounded text,
missing dependencies, deadline and revocation before submission, an
existing STA, cancellation during a real asynchronous read with subsequent
recovery, and revocation after completion across repeated MTA lifetimes.
