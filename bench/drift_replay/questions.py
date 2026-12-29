"""Replay both disclosed current questions and both role pairs on the working desktop.

Run with the same isolated interpreter, flags and exclusivity as working.py.
This adapter is a development diagnostic only. It never replaces a verdict.
The follow-up starts from the same home page without the prior visit history,
so its outcome is a single-turn counterfactual, not a chain reproduction.
"""
import json
from pathlib import Path
import sys
from unittest.mock import patch

SCRIPT = Path(__file__).resolve()
sys.path.insert(0, str(SCRIPT.parent))
try:
    import working
finally:
    sys.path.pop(0)
from working import replay, check, digest

CASES = ('b2703', 'b2718', 'b2705', 'b2709', 'b2711', 'b2717')
VISITS = replay.CASES
original = replay.baseline
delivery = working.delivered


def baseline():
    with patch.object(replay, 'CASES', VISITS):
        suite, _ = original()
    records = {r['key']: r for r in map(json.loads, (replay.ARCHIVE/'receipts.jsonl').read_bytes().splitlines())}
    rows = {key: records[key] for key in CASES}
    check(all(not r['ok'] and not r['sent'] and r['before']['key'] == 'home' for r in rows.values()))
    check([k for k in rows if suite.fixture(k)['follows']] == ['b2703'])
    check(suite.fixture('b2703')['follows'] == 'b2702' and records['b2702']['ok']
          and records['b2702']['after']['key'] == 'home')
    check([r['role'] for r in rows.values()] == ['ask', 'ask', 'self', 'ask', 'self', 'ask'])
    return suite, rows


def delivered(result, samples):
    if result['role'] in ('ask', 'self'):
        # The same requirements as an explicit show and an end without an answer.
        # The original physical judge still checks the exact role and operations.
        result = dict(result, role='show' if result['role'] == 'ask' else 'end')
    return delivery(result, samples)


class Questions(replay.Visits):
    def attach(self, stack, record):
        import desk_session
        super().attach(stack, record)
        original_publish = desk_session.Session._publish

        def publish(instance,*args,**kwargs):
            result = original_publish(instance,*args,**kwargs)
            bound = instance.speech
            if bound.sealed:
                # Only state bits, no extra speech or UIA work.
                self.mark('release_flags').update(
                    changed=bound.revised, question_mark=bound.question_mark_only,
                    guarded=bound.lost_guard, quoted=bound.quoted, alternate=bool(bound.alternate))
            return result

        stack.enter_context(patch.object(desk_session.Session, '_publish', publish))
        for name in ('passive_request', 'requests_evidence', 'source_permits', 'line_permits',
                     'research_scope', 'inquiry_conflict', 'reported', 'corroborate',
                     'attribution_conflict', 'withdrawal_conflict', 'indirect'):
            self.wrap(stack, desk_session, name)


if __name__ == '__main__':
    check(digest(working.SCRIPT) == '1ccfb3c3060483b3268c72d59138bf3195025a60a4ba6d8eccc413a3a17571ca')
    with (patch.object(working.common, 'version', working.drift.version),
          patch.object(working.bank, 'BANK', replay.STUDY/'audio.json'),
          patch.object(working, 'SCRIPT', SCRIPT),
          patch.object(working, 'delivered', delivered),
          patch.object(replay, 'Visits', Questions),
          patch.object(replay, 'CASES', CASES),
          patch.object(replay, 'baseline', baseline)):
        working.main(sys.argv[1:])
