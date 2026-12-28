"""Synthetic tab tracker scheduling tests with fixed mock encoder outputs."""
from dataclasses import replace
from threading import Event, Thread
import unittest
from unittest.mock import Mock, patch

import numpy as np

from desk_access import Item, Scene, Window
from desk_match import Agreement, TabIndex, TabTracker, Titles


def tab(n, name):
    return Item((n,), 'TabItem', name, (80*n, 0, 80*n+75, 20), True, True,
                frozenset({'SelectionItem'}), selected=n == 0)


TABS = (tab(0, 'Index'), tab(1, 'Garden'), tab(2, 'Cabin'))
SCENE = Scene(Window(1, 2, 'fixture.exe', 'Fixture'), 'Fixture', TABS, 0.)
FIRST = 'Покажи участок'
LAST = FIRST+', потом дальше'


class Retention(unittest.TestCase):
    def test_only_extend_the_same_initial_evidence(self):
        state = Agreement()
        item = TABS[1]
        self.assertIsNone(state.update('A', None, item))
        self.assertEqual(state.update('A B', item, None), item)
        self.assertEqual(state.update('A B C', None, item), item)
        self.assertIsNone(state.update('A B C D', None, TABS[2]))
        self.assertIsNone(state.update('A B C D E', None, item))

    def test_incomplete_word_and_correction(self):
        state = Agreement()
        item = TABS[1]
        state.update('A', item, None)
        self.assertIsNone(state.update('AA', None, item))
        self.assertIsNone(state.update('AA B', None, item))
        state.update('AA B C', item, None)
        self.assertIsNone(state.update('AA D', None, item))
        self.assertIsNone(state.update('AA D E', None, item))

    def test_strong_subword_does_not_replace_completed_observation(self):
        state = Agreement()
        item = TABS[1]
        state.update('A', item, None)
        state.update('A B', item, None)
        self.assertEqual(state.update('A BC', None, item), item)

    def test_bound_and_abstention(self):
        state = Agreement()
        item = TABS[1]
        state.update('A', item, None)
        for i in range(1,8):
            self.assertEqual(state.update('A'+' B'*i, None, item), item)
        self.assertIsNone(state.update('A'+' B'*8, None, item))
        state.update('C', item, None)
        self.assertIsNone(state.update('C D', None, None))
        self.assertIsNone(state.update('C D E', None, item))

    def test_both_contrasts_and_maxima_required(self):
        unit = np.eye(3)
        tokens = [unit[i:i+1] for i in range(3)]
        left, right = Titles(tokens), Titles(tokens)
        class Encoder:
            def __init__(self):
                self.token = 1
            def features(self, names):
                return np.array([[.2, .5, .47]]), [tokens[self.token]]
        index = TabIndex(TABS, Encoder(), Encoder(), unit, unit, (left,right))
        state = Agreement()
        state.update('A', TABS[1], None)
        self.assertIsNone(index.rank(['A B'], lambda:True)['A B'])
        self.assertEqual(index.rank(['A B'], lambda:True, state)['A B'], TABS[1])
        index.retrieval.token = 2
        self.assertIsNone(index.rank(['A B C'], lambda:True, state)['A B C'])
        index.retrieval.token = 1
        self.assertIsNone(index.rank(['A B C D'], lambda:True, state)['A B C D'])


class Tracking(unittest.TestCase):
    def setUp(self):
        self.tracker = TabTracker()
        self.stop, self.woken = Event(), Event()
        self.mini, self.e5 = Mock(), Mock()
        self.e5.comparison = self.mini
        self.left, self.right = {}, {}
        self.errors = []

        def encode(values, texts):
            names = [name.removeprefix('passage: ') for name in texts]
            if names == [item.name for item in TABS]:
                return np.eye(3)
            return np.array([values.get(name.removeprefix('query: '), [0., 1., 0.])
                             for name in names])

        for model in (self.mini, self.e5):
            model.features.side_effect = lambda texts, encoder=model: (encoder.encode(texts), ())
        self.mini.encode.side_effect = lambda texts: encode(self.left, texts)
        self.e5.encode.side_effect = lambda texts: encode(self.right, texts)

    def start(self):
        def worker():
            try:
                self.tracker.run(SCENE, self.e5, lambda: not self.stop.is_set(), self.woken.set)
            except BaseException as error:
                self.errors.append(error)
                self.woken.set()

        self.thread = Thread(target=worker, daemon=True)
        self.thread.start()
        self.addCleanup(self.close)

    def close(self):
        self.stop.set()
        self.thread.join(2)
        self.assertFalse(self.thread.is_alive())
        self.assertFalse(self.errors, self.errors)

    def submit(self, text):
        self.woken.clear()
        self.tracker.offer(text)
        self.assertTrue(self.woken.wait(2))
        self.assertFalse(self.errors, self.errors)

    def test_latest_pair_survives_slow_index_and_match_never_encodes(self):
        entered, resume = Event(), Event()
        original = self.mini.encode.side_effect

        def blocked(texts):
            entered.set()
            self.assertTrue(resume.wait(2))
            return original(texts)

        self.mini.encode.side_effect = blocked
        self.start()
        self.addCleanup(resume.set)
        self.assertTrue(entered.wait(2))
        for words in ('Пок', 'Покажи', FIRST, LAST):
            self.tracker.offer(words)
        self.assertIsNone(self.tracker.match(SCENE, FIRST, LAST))
        resume.set()
        self.assertTrue(self.woken.wait(2))
        self.assertEqual(self.tracker.match(SCENE, FIRST, LAST), TABS[1])
        self.assertEqual(self.mini.encode.call_count, 2)
        self.assertEqual(self.e5.encode.call_count, 2)
        self.mini.encode.assert_called_with([FIRST, LAST])
        self.e5.encode.assert_called_with(['query: '+FIRST, 'query: '+LAST])

    def test_requires_distinct_whole_word_extensions(self):
        self.start()
        fragment = FIRST[:-2]
        self.submit(fragment)
        self.submit(FIRST)
        self.submit(FIRST+',')
        self.assertIsNone(self.tracker.match(SCENE, FIRST, FIRST+','))
        self.submit(LAST)
        self.assertIsNone(self.tracker.match(SCENE, LAST, LAST))
        self.assertIsNone(self.tracker.match(SCENE, fragment, LAST))
        self.assertEqual(self.tracker.match(SCENE, FIRST, LAST), TABS[1])

    def test_replacement_does_not_inherit_results(self):
        self.start()
        self.submit(FIRST)
        self.submit(LAST)
        changed = FIRST+' теперь ближе'
        self.submit(changed)
        self.assertIsNone(self.tracker.match(SCENE, FIRST, LAST))
        self.assertIsNone(self.tracker.match(SCENE, FIRST, changed))
        self.submit(changed+' ещё')
        self.assertEqual(self.tracker.match(SCENE, changed, changed+' ещё'), TABS[1])
        self.close()
        self.assertIsNone(self.tracker.match(SCENE, changed, changed+' ещё'))

    def test_match_does_not_bridge_disagreement(self):
        self.start()
        self.left[LAST] = [0., 0., 1.]
        self.submit(FIRST)
        self.submit(LAST)
        self.submit(LAST+' ещё')
        self.assertIsNone(self.tracker.match(SCENE, FIRST, LAST+' ещё'))

    def test_denied_revision_cannot_seed_or_bridge_a_title_match(self):
        self.tracker = TabTracker(deny=lambda model, phrase: phrase == LAST)
        self.start()
        self.submit(FIRST)
        self.submit(LAST)
        later = LAST+' снова'
        self.submit(later)
        self.assertIsNone(self.tracker.match(SCENE, FIRST, later))
        self.assertIsNone(self.tracker.match(SCENE, LAST, later))
        self.submit(later+' дальше')
        self.assertEqual(self.tracker.match(SCENE, later, later+' дальше'), TABS[1])

    def test_requires_encoder_and_revision_agreement_and_unique_inactive_winner(self):
        self.start()
        for i, (left, right) in enumerate((
                ([0., 1., 0.], [0., 0., 1.]),
                ([0., 0., 1.], [0., 0., 1.]),
                ([0., 1., .99], [0., 1., 0.]),
                ([1., 0., 0.], [1., 0., 0.]))):
            phrase = str(i)+' '+FIRST
            latest = phrase+' далее'
            self.left[latest], self.right[latest] = left, right
            self.submit(phrase)
            self.submit(latest)
            self.assertIsNone(self.tracker.match(SCENE, phrase, latest))

    def test_changed_observation_or_scope_invalidates_result(self):
        self.start()
        self.submit(FIRST)
        self.submit(LAST)
        self.assertEqual(self.tracker.match(replace(SCENE, captured=5.), FIRST, LAST), TABS[1])
        for scene in (replace(SCENE, private=True), replace(SCENE, incomplete=True),
                      replace(SCENE, window=replace(SCENE.window, pid=3)),
                      replace(SCENE, items=(*TABS[:2], tab(2, 'Replacement')))):
            self.assertIsNone(self.tracker.match(scene, FIRST, LAST))

    def test_unavailable_catalog_skips_both_encoders(self):
        for scene in (replace(SCENE, private=True), replace(SCENE, incomplete=True),
                      replace(SCENE, items=TABS[:1]),
                      replace(SCENE, items=(*TABS[:2], tab(2, 'GARDEN!')))):
            self.tracker.run(scene, self.e5, lambda: True, self.woken.set)
        self.mini.encode.assert_not_called()
        self.e5.encode.assert_not_called()

    def test_cancellation_between_encoders(self):
        original = self.mini.encode.side_effect

        def revoked(texts):
            self.stop.set()
            return original(texts)

        self.mini.encode.side_effect = revoked
        self.tracker.run(SCENE, self.e5, lambda: not self.stop.is_set(), self.woken.set)
        self.e5.encode.assert_not_called()
        self.assertFalse(self.woken.is_set())

    def test_clipped_candidates_or_request_cannot_supply_a_match(self):
        partial = replace(SCENE, items=(*TABS[:2], replace(TABS[2], complete_name=False)))
        self.assertIsNone(TabIndex.create(partial, self.e5, lambda: True))
        index = TabIndex.create(SCENE, self.e5, lambda: True)
        first = Agreement()
        first.update(FIRST, TABS[1], None)
        self.mini.features.side_effect = lambda texts: (self.mini.encode(texts), None)
        self.assertIsNone(index.rank([LAST], lambda: True, first)[LAST])
        self.assertIsNone(first.item)
        self.assertIsNone(TabIndex.create(SCENE, self.e5, lambda: True))

    def test_comparison_initialized_once_if_missing(self):
        del self.e5.comparison
        with patch('desk_match.Encoder', return_value=self.mini) as encoder:
            for _ in range(2):
                index = TabIndex.create(SCENE, self.e5, lambda: True)
                self.assertIs(index.mini, self.mini)
            self.assertIs(self.e5.comparison, self.mini)
            encoder.assert_called_once_with()

    def test_history_is_bounded(self):
        self.start()
        words = FIRST
        self.submit(words)
        for _ in range(10):
            previous, words = words, words+' далее'
            self.submit(words)
        self.assertIsNone(self.tracker.match(SCENE, FIRST, words))
        self.assertEqual(self.tracker.match(SCENE, previous, words), TABS[1])
        self.tracker.offer(words+' '*600)
        self.assertIsNone(self.tracker.match(SCENE, previous, words))


if __name__ == '__main__':
    unittest.main()
