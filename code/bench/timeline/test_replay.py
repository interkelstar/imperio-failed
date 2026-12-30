"""Inert tests. No runtime, devices, optional dependencies or journal discovery."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay


def sample(events, goal='a'):
    return dict(case=dict(key='fixture', transitions=[goal] if goal else []),
                before=dict(order=['a','b']), events=events+[(1010,'speech',['hello there now',True])],
                speech_end=1000, full_audio=True, times=[], early=False, ok=False, route=[])


class Timing(unittest.TestCase):
    def test_deadlines_and_repeated_text(self):
        r = replay.profile(sample([(80,'speech',['hello',False]), (200,'plan',['tab']),
                                   (350,'speech',['hello',False]), (360,'plan',['tab']),
                                   (550,'speech',['hello there',False]), (900,'plan',['tab']),
                                   (1000,'plan',['tab'])]))
        self.assertEqual((r['matches'],r['pairs'],r['paired']), (3,1,100))
        self.assertEqual((r['gap'],r['extension'],r['two_slots']), (470,450,450))
        self.assertFalse(r['paired'] > 100)
        self.assertTrue(r['later'])

    def test_revision_and_negative(self):
        events = [(100,'speech',['hello now',False]), (120,'plan',['tab']),
                  (250,'speech',['hello no',False]), (270,'plan',['tab']),
                  (300,'plan',['wait'])]
        r = replay.profile(sample(events, None))
        self.assertEqual((r['matches'],r['pairs'],r['ext_pairs'],r['paired']), (2,1,0,30))
        self.assertEqual(r['settled'],0)
        self.assertIsNone(r['first_match'])

    def test_external_reference(self):
        value = sample([], 'end')
        self.assertEqual(replay.expected(value), 'bottom')
        value['before']['order'].append('end')
        self.assertEqual(replay.expected(value), 'tab')
        value['before'] = dict(route='x',checked=[])
        self.assertEqual(replay.expected(value), 'select')
        value['case']['transitions'] = ['x-']
        self.assertEqual(replay.expected(value), 'uncheck')

    def test_published_journals(self):
        data = [r for spec in replay.RUNS for r in replay.read(*spec)]
        self.assertEqual((len(data), sum('events' not in r for r in data)), (91,1))
        rows = [replay.profile(r) for r in data if 'events' in r]
        pos = [r for r in rows if r['goal']]
        self.assertEqual((len(pos), sum(r['early'] for r in rows)), (68,0))
        self.assertEqual([sum(r[k] > 0 for r in pos) for k in ('matches','pairs','whole')], [5,2,0])
        self.assertEqual([sum(r['current'] > t for r in pos) for t in (100,300,500)], [4,1,0])


if __name__ == '__main__':
    unittest.main()
