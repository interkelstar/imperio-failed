"""Negative controls for scoring only. These rows never enter a live session."""
from copy import deepcopy
from unittest import TestCase, main

from next_accept import score
from next_scenes import Request


class ObservationTests(TestCase):
    def setUp(self):
        question = 'когда наступает весна'
        sentence = 'Здесь снег сходит в мае.'
        self.request = Request((question,), (1,), 'passage', sentence)
        first = dict(ms=0, selected=0, count=2, y=0, max_y=890, visible=[])
        decision = dict(speech=question, options=['absent', 'match'], choice='match',
                        status='proposal')
        self.row = dict(words=question, titles=['A', 'B'], status='act', notice='',
                        timed_out=False, disabled=False, error='', first_voiced_end=300,
                        voiced_end=300, captions=[(0, 'A'), (490, 'B')],
                        observations=[first, dict(first, selected=1, ms=540),
                                      dict(first, selected=1, ms=880, y=650, visible=[sentence])],
                        history=[dict(op='select'), dict(op='reveal', target='node', source='page')],
                        events=[(400, 'decision', dict(decision, stage='destination')),
                                (500, 'effect', 'select'),
                                (780, 'decision', dict(decision, stage='evidence', scene='page',
                                                       evidence=('node', sentence))),
                                (820, 'effect', 'reveal')])

    def test_exact_fact_and_observed_target(self):
        score(self.row, self.request)
        self.assertTrue(self.row['ok'])
        self.assertEqual(self.row['latency_ms'], 240)
        self.assertEqual(self.row['goal_latency_ms'], 580)

    def test_same_visible_text_with_invalid_proof(self):
        for change in (dict(status='stale'), dict(speech='другая речь'),
                       dict(scene='old'), dict(choice='absent'), dict(stage='check'),
                       dict(evidence=('wrong', self.request.heading)),
                       dict(evidence=('node', 'Другой ответ.'))):
            with self.subTest(change=change):
                row = deepcopy(self.row)
                row['events'][2][2].update(change)
                score(row, self.request)
                self.assertFalse(row['ok'])

    def test_tab_alone_cannot_satisfy_passage(self):
        self.row['observations'].pop()
        self.row['events'] = self.row['events'][:2]
        self.row['history'].pop()
        score(self.row, self.request)
        self.assertFalse(self.row['ok'])
        self.assertIsNone(self.row['goal_latency_ms'])

    def test_caption_alone_does_not_establish_early_change(self):
        self.row['voiced_end'] = 520
        self.row['events'][-1] = (820, 'effect', 'bottom')
        self.row['observations'][-1].update(y=890, percent=100)
        score(self.row, Request(self.request.parts, (1,), 'chain', early=True))
        self.assertFalse(self.row['ok'])
        self.assertEqual(self.row['first_caption_ms'], 490)
        self.assertFalse(self.row['early'])


if __name__ == '__main__':
    main()
