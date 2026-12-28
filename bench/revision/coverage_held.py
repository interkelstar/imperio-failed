"""Seventh journal annotations after the coverage.py freeze in 3a9de0a.

All 14 browser episodes from the first complete run. The aborted launch
had no audio, and q105 was a native checkbox. b92 leaves the destination
implicit as a tab. Test the switch alone and the scroll on the wrong page.
The source of b95 must not be mistaken for the requested answer.

Apply the frozen intended-task rule even to b104. Recognition destroyed
its reference to the bottom of the current page. Report its two decisions
separately when interpreting failures. The transcript alone cannot recover
that instruction reliably. No original punctuation or words are repaired.
"""
JOURNALS = [('bench/native_holdout/evidence/trial-1798442736925000000.jsonl',
             '784107ff1e8168f62074e7fb2779c834ca0c7957400e0f3f7a13ee6eea434082')]
CASES = {
    'b91': ('tab', 'single'),
    'b92': ('tab', 'more', 'bottom', 'implicit_source'),
    'b93': ('tab', 'corrected'),
    'b94': ('down', 'here_fact'),
    'b95': ('tab', 'lookup'),
    'b96': ('tab', 'withdrawal'),
    'b97': ('down', 'more'),
    'b98': ('tab', 'lookup'),
    'b99': ('tab', 'more', 'down'),
    'b100': ('down', 'absent_fact'),
    'b101': ('tab', 'more', 'bottom'),
    'b102': ('down', 'here_fact'),
    'b103': ('tab', 'mention'),
    'b104': ('bottom', 'scroll'),
}
