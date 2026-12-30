"""Inert checks. No tensor, tokenizer or application imports."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from evidence import assess, inputs, select
    from trial import score
finally:
    sys.path.pop(0)


class Checks(unittest.TestCase):
    def test_pairs(self):
        enc = lambda text: [ord(ch) for ch in text if ch != ' ']
        ids, start, owners = inputs(enc, 'q', 'a', [(3, 'bc'), (1, 'd')])
        self.assertEqual(ids, [0, ord('q'), 2, 2, *map(ord, 'abcd'), 2])
        self.assertEqual((start, owners), (4, [(0, 0), (3, 0), (3, 1), (1, 0)]))
        with self.assertRaises(ValueError):
            inputs(enc, 'x'*510, 'a', [(1, 'b')])

    def vote(self, lo, hi, value=1, invisible=False):
        owners = [(0, 0), (2, 0), (2, 1), (1, 0)]
        left, right = ([0., 100., 100., 100., -9., -9., -9., -9., 100.] for _ in range(2))
        left[4+lo], right[4+hi] = value, value
        return select(left, right, 4, owners, [not invisible]*4)

    def test_boundaries(self):
        self.assertEqual(self.vote(1, 2)['span'], [2, 0, 1])
        self.assertEqual(self.vote(0, 0)['reason'], 'title')
        self.assertEqual(self.vote(1, 3)['reason'], 'crossing')
        self.assertEqual(self.vote(1, 2, 0)['reason'], 'null')
        self.assertEqual(self.vote(1, 1, invisible=True)['reason'], 'empty')
        with self.assertRaises(ValueError):
            self.vote(1, 2, float('nan'))

    def test_second_positive(self):
        sides = [0., 100., 2., 1., 100.]
        result = select(sides, sides, 2, [(2, 0), (1, 0)], [True, True])
        self.assertEqual(result['positive_rows'], [1, 2])
        self.assertEqual(result['span'], [2, 0, 0])
        sides[3] = 2.
        self.assertEqual(select(sides, sides, 2, [(2, 0), (1, 0)], [True, True])['reason'], 'tie')

    def trial(self, *votes):
        seen, pending = [], iter(votes)
        def fake(question, title, rows):
            seen.append([i for i, _ in rows])
            return next(pending)
        result = assess(fake, 'q', 'title', list('abcde'))
        self.assertEqual(seen[:2], [[1,2,3,4,5], [5,4,3,2,1]])
        if len(seen) > 2:
            self.assertEqual(seen[2:], [[1,3,4,5], [5,4,3,1]])
        return result['predictions']

    def test_no_answer_leakage(self):
        yes, no = self.vote(1, 2), self.vote(2, 2, 0)
        self.assertEqual(self.trial(yes, yes, no, no)['verified'], 2)
        self.assertEqual(self.trial(yes, self.vote(2, 2))['stable'], 0)
        self.assertEqual(self.trial(yes, dict(yes, positive_rows=[1, 2]))['unique'], 0)
        self.assertEqual(self.trial(yes, yes, no, self.vote(3, 3))['verified'], 0)
        self.assertEqual(self.trial(yes, yes, self.vote(1, 3), no)['verified'], 0)
        self.assertEqual(self.trial(no, no)['verified'], 0)

    def test_scoring(self):
        self.assertEqual([score(a, b) for a,b in ((0,0), (0,1), (2,1), (1,0), (2,2))],
                         ['blocked', 'miss', 'wrong', 'wrong', 'hit'])


if __name__ == '__main__':
    unittest.main()
