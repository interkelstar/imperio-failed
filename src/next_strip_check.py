"""Withhold real UIA reads on a disposable window. Never supply a successful result."""
from unittest.mock import patch

import next_browser
from next_accept import score, trial
from next_core import Models
from next_scenes import Request
from next_trial import trial_owner


def exercise(models, mode):
    browser = next_browser.Browser()
    try:
        original = next_browser._strip
        withheld = 0

        def drop(*args):
            nonlocal withheld
            rows = original(*args)
            if (isinstance(rows, list) and rows and
                    (mode == 'persistent' or mode == 'once' and not withheld
                     or mode == 'pending' and models.busy.is_set())):
                withheld += 1
                return []
            return rows

        request = Request(('Переключись на другую вкладку',), (1,))
        row = dict(titles=browser.observe().titles, disabled=False)
        browser._next_strip = 0
        with patch.object(next_browser, '_strip', drop):
            row.update(trial(browser, models, request))
        score(row, request)
        retries = [t for t, k, _ in row['events'] if k == 'strip_retry']
        errors = [d for _, k, d in row['events'] if k == 'error']
        print(mode, dict(withheld=withheld, retries=retries, errors=errors,
                         actions=row['actions'], visits=row['visits'],
                         visible=row['latency_ms'], age=row['audio']['max_age_ms']), flush=True)
        assert not row['faults'] and not row['timed_out']
        if mode == 'once':
            assert row['ok'] and withheld == len(retries) == 1
            assert row['actions'] == ['select'] and not errors
        else:
            assert withheld == (2 if mode == 'persistent' else 1)
            assert len(retries) == (1 if mode == 'persistent' else 0)
            assert row['error'] and errors[0][1] == 'StripUnavailable'
            assert not row['actions'] and not row['visits'] and not row['changes_ms']
    finally:
        browser.close()


if __name__ == '__main__':
    with trial_owner():
        models = Models()
        try:
            for mode in ('once', 'persistent', 'pending'):
                exercise(models, mode)
        finally:
            models.close()
