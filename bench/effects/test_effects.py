"""Inert protocol checks. No application imports, subprocesses or external data."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import study as s
    import runtime
finally:
    sys.path.pop(0)


class Replies:
    def __init__(self, *values):
        self.values = iter(values)
        self.calls = []

    def ask(self, prompt, limit, *, grammar, slot, current):
        assert current() and grammar.startswith('root ::= ') and 1 <= limit <= 64
        self.calls.append((prompt, slot))
        return next(self.values)


panel = s.Scene('Enable air and disable soil leave time', ('Fan', 'Ground', 'Clock', 'Wind'), (0, 1, 1, 0))
intent = 'ASSIST ON 2-2;OFF 5-5;KEEP 7-7'
pair = s.Goal(((0, 1), (1, 0)), (2,))
live = lambda: True
permit = lambda engine, current, scene, proposal: proposal


class Effects(unittest.TestCase):
    def test_contract(self):
        row = dict(id=1, kind='pair', speech=panel.speech, labels=list(panel.labels),
                   states=list(panel.states), targets=[[0, 1], [1, 0]], keep=[2])
        self.assertEqual(s.validate(row), (1, 'pair', panel, pair))
        for diff in (dict(keep=[1]), dict(keep=[2, 2]), dict(labels=['x']*4),
                     dict(kind='none'), dict(states=[True, 1, 1, 0]), dict(extra=0)):
            with self.assertRaises(ValueError):
                s.validate(row | diff)

    def test_wall_stages_and_prompt_boundaries(self):
        fake = Replies(intent, '1,2,3,0', 'x,keep,off2,on1', '1,3,0')
        with patch.object(s, 'clock', side_effect=range(5)):
            samples = s.compare(fake, live, panel, s.proposed, permit)
        self.assertEqual(list(samples.values()), [(pair, i*1000) for i in range(1, 5)])
        self.assertEqual([slot for _, slot in fake.calls], [0, 1, 1, 1])
        self.assertNotIn('Fan', fake.calls[0][0])
        self.assertNotIn('requests', fake.calls[2][0])
        self.assertIn('["Wind","Clock","Ground","Fan"]', fake.calls[2][0])
        self.assertNotIn('Ground', fake.calls[3][0])
        for prompt, _ in fake.calls:
            self.assertNotIn('[0,1,1,0]', prompt)

    def test_malformed_and_retracted(self):
        for reply in ('NONE', 'ASSIST ON 2-10', 'ASSIST KEEP 4-5', 'ASSIST ON 3-5;OFF 4-4',
                      'ASSIST ON 1-2;ON 3-3;OFF 4-5', 'ASSIST ON 3-2'):
            self.assertEqual(s.outcomes(Replies(reply), live, panel.speech), ())

    def test_no_substitution_or_silent_agreement(self):
        for votes in (('1,1,3,2',), ('1,0,3,0',), ('1,2,?,0',), ('1,2,3,0', 'x,keep,on2,on1'),
                      ('1,2,3,0', 'x,keep,off2,on1', '1,3,2'),
                      ('1,2,3,0', 'x,keep,off2,on1', '1,?,0'),
                      ('1,2,3,0', 'x,keep,off2,on1', '1,3')):
            result = s.compare(Replies(intent, *votes), live, panel, s.proposed, permit)
            self.assertEqual(result['screened'][0], s.Goal())

    def test_veto_and_elapsed(self):
        fake = Replies('ASSIST ON 2-2', '1,0,0,0', 'x,x,x,on1', '0,0,0')
        checks = SimpleNamespace(attribution_conflict=lambda *a: False, withdrawal_conflict=lambda *a: True)
        with patch.dict(sys.modules, desk_intent=checks):
            samples = s.compare(fake, live, panel, s.proposed)
        self.assertEqual(samples['proposal'][0].targets, ((0, 1),))
        self.assertFalse(samples['screened'][0].targets)

    def test_score(self):
        for targets, name in (((), 'miss'), (((0, 1),), 'partial'), (((0, 1), (2, 0)), 'wrong_tail'),
                              (((1, 0), (0, 1)), 'wrong_first'), (pair.targets, 'full')):
            scored = s.score(panel, pair, s.Goal(targets))
            self.assertEqual(scored['result'], name)
            self.assertFalse(scored['keep'])
        self.assertEqual(s.score(panel, s.Goal(), pair)['result'], 'wrong_first')
        self.assertEqual(s.score(panel, s.Goal(), s.Goal())['result'], 'blocked')
        noop = s.score(panel, s.Goal(), s.Goal(((2, 1),)))
        self.assertTrue(noop['changes'])
        self.assertFalse(noop['flipped'])
        self.assertEqual(noop['result'], 'wrong_first')

    def test_pairs_by_key(self):
        def result(key, arm, elapsed, goal):
            record = s.score(panel, pair, goal) | dict(ms=elapsed)
            return dict(id=key, arm=arm, kind='pair', stages=dict(screened=record))
        observed = [result('a', 'planner', 100, pair), result('a', 'proposed', 220, pair),
                    result('b', 'proposed', 21, pair), result('b', 'planner', 31, s.Goal())]
        self.assertEqual(s.summarize(observed)['paired'],
                         dict(both=1, gained=1, lost=0, median_delta_ms=120))

    def test_guard_doubles(self):
        checks = SimpleNamespace(memory=lambda: dict(headroom=10000, available=12000))
        budget = runtime.Budget(checks)
        budget.child = SimpleNamespace(memory_info=lambda: SimpleNamespace(private=1024),
                                       children=lambda: [], net_connections=lambda k: [])
        budget.sample()
        budget.child.net_connections = lambda k: [SimpleNamespace(laddr=SimpleNamespace(ip='192.0.2.1'),
                                                                  raddr=None)]
        with self.assertRaises(RuntimeError):
            budget.sample()
        budget.abort.set()
        with self.assertRaises(InterruptedError):
            budget.current()
        with self.assertRaises(RuntimeError):
            runtime.launch(['other'], {}, Path('worker.exe'), Path('weights'))


if __name__ == '__main__':
    unittest.main()
