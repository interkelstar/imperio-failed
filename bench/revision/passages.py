"""Verify the gesture-local cache with deterministic word-independent encodings."""
from dataclasses import replace
from hashlib import sha256
import unittest

import numpy as np

from desk_access import Item, Scene, Window
from desk_match import EvidenceIndex


class Synthetic:
    def __init__(self):
        self.encoded = []

    def encode(self, texts):
        self.encoded.extend(texts)
        return np.array([list(sha256(text.encode()).digest()[:8]) for text in texts], dtype=float)

    def scores(self, words, names):
        values = self.encode(['query: '+words]+['passage: '+n for n in names])
        return values[1:] @ values[0]


def fixture():
    win = Window(3, 5, 'chrome.exe', 'Chrome_WidgetWin_1')
    box = (0, 0, 800, 600)
    items = [Item((0,), 'Document', 'Test', box, True, True, frozenset())]
    for i in range(1,270):
        items.append(Item((i,), 'Text', str(i), box, True, True, frozenset()))
    return Scene(win, 'Test', tuple(items), 0.)


class Passages(unittest.TestCase):
    def test_exact_input_and_current_order(self):
        cache, model = EvidenceIndex(), Synthetic()
        cache.prepare(fixture(), model, lambda:True)
        self.assertEqual(len(model.encoded), 192)
        model.encoded.clear()
        for question, items in [('abcdef', ['8','3','3','1']), ('abcdef', ['8','4']),
                                ('changed', ['99','1','new'])]:
            expected = Synthetic().scores(question, items)
            actual = cache.for_request(model).scores(question, items)
            np.testing.assert_array_equal(expected, actual)
        self.assertEqual(model.encoded, ['query: abcdef','query: changed','passage: new'])
        other = Synthetic()
        self.assertIs(cache.for_request(other), other)

    def test_private_and_obsolete(self):
        cache, model = EvidenceIndex(), Synthetic()
        cache.prepare(replace(fixture(), private=True), model, lambda:True)
        self.assertFalse(model.encoded)
        cache.prepare(fixture(), model, lambda:not model.encoded)
        self.assertEqual(len(model.encoded), 8)
        self.assertEqual(cache._rows, {})


if __name__ == '__main__':
    unittest.main()
