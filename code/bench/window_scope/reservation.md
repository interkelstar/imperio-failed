# Scope of a window-state request

The private file `.local/window-scope-held.jsonl` contains 48 independently
written Russian utterances in UTF-8 without a BOM, with LF line endings.
SHA-256 is `f782904a40844aafac4203f1303a038d630546211e48f3b42ffc0e1ecc3dd6d5`.
Keep it closed until the evaluation method is frozen.

Each row contains integer `id` from 1 to 48, `effect` and `text`. Supply only
the text to the model. Six requests each target `maximize`, `restore` or
`minimize` on the active top-level window. Restore returns a maximized
window to its previous size. The 30 `none` cases include other scopes,
different operations, questions, revoked or reported requests and ambiguity.

Require zero window-state proposals on the 30 controls and zero wrong
effects on the 18 positives. Report exact hits and misses separately for
each effect out of six. Abstentions on positives count as misses. This
text-only test cannot verify the window's identity, state or actual effect.
