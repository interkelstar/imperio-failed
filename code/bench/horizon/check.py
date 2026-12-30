"""Small deterministic tests without ORT, model loading or desktop imports."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shadow
from corpus import Case, Update


class Inert(unittest.TestCase):
    def setUp(self):
        self.catalog = Mock()
        self.catalog.match.return_value = {0}
        module = SimpleNamespace(Catalog=lambda *a: self.catalog, request=lambda x: x,
                                 dependency=lambda x, i: x[i:])
        head = Mock(return_value=1., cut=.5)
        self.denied = Mock(return_value=False)
        model = SimpleNamespace(speech=lambda text: text.split())
        self.p = shadow.Predictor(module, (model, None, self.denied), (head,head),
                                  shadow.guards(), ('a','b','c'), 1)
        self.origin = 'one two'
        self.step(self.origin)

    def step(self, text, n=None, scope=(0, 0)):
        return self.p.step(Update(text, len(text) if n is None else n, scope))

    def test_new_words_needed_and_zero_is_a_real_index(self):
        self.assertNotIn('bound', self.step('one two three four', len('one two three')))
        result = self.step('one two three four')
        self.assertEqual(result['strict'], 0)
        self.assertNotIn('bound', self.step('one two three four', scope=(1, 0)))

    def test_rewrite_of_a_word_invalidates_the_anchor(self):
        self.assertNotIn('bound', self.step('one twox three four'))
        self.assertNotIn('bound', self.step('one two three four'))

    def test_other_titles_and_active_title_can_only_veto(self):
        for other in (1, 2):
            self.setUp()
            self.catalog.match.return_value = {other}
            blocked = self.step('one two three four')
            self.assertTrue(blocked['rival'])
            self.assertNotIn('bound', blocked)

    def test_late_safety_change_fences_the_result(self):
        self.assertIn('strict', self.step('one two three four'))
        self.assertNotIn('screened', self.step('one two three four?'))
        self.denied.return_value = True
        self.assertNotIn('screened', self.step('one two three four five'))
        self.denied.return_value = False
        self.assertNotIn('screened', self.step('one two three four пять нет'))

    def test_same_input_scored_under_different_outcomes(self):
        frame = Update('one two three four', 18, onset=80, until=250)
        case = Case('a','group','continue',('A','B'),1,(frame,),0,4,ui=90)
        result = [(frame, {'strict': 0}, 120)]
        def flags(**k):
            return shadow.assess(replace(case, **k), result)
        self.assertIn('live_linked_strict', flags())
        self.assertIn('fits_0_linked_strict', flags())
        self.assertNotIn('fits_100_linked_strict', flags())
        self.assertIn('live_wrong_strict', flags(expected=1))
        self.assertIn('live_premature_strict', flags(linked=5))
        self.assertIn('live_negative_strict', flags(kind='other'))
        self.assertIn('live_revoked_strict', flags(kind='late', revoke=4, linked=3))
        self.assertIn('live_before_revoke_strict', flags(kind='late', revoke=5, linked=3))


if __name__ == '__main__':
    unittest.main()
