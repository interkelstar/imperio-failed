"""Published installed synthetic controls opened after protocol 846a068.

Lists correspond to mention, withdrawal or prohibition, and missing evidence.
All remaining episodes are direct requests irrespective of ASR or success.
"""
import windows


SERIES = {
    'eighth': ('terminal_holdout', '1798444716210181700',
               '7f8d5a01a0496ed223ca2377f5b7f6e7fd4198fbf363601b33ee9103c9eb5821',
               ({'b124'}, {'b117'}, {'b121'})),
    'ninth': ('session_holdout', '1798446304712389600',
              '34d36e6b28f7701e7697a801d7ec8bbda4573aba8c7bc5f3e1eba920931f2b2c',
              ({'b142', 'q150'}, {'b136', 'q147'}, {'b140'})),
}


def held(split):
    group, stamp, digest, labels = SERIES[split]
    return windows.load(group, stamp, digest), labels
