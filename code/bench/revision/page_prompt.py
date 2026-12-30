"""Read-only evidence checks. No screen data may create operations."""
import unittest
from unittest.mock import Mock
from pathlib import Path
import sys
import json

sys.path.insert(0,str(Path(__file__).parent))
from attribution import fixture
from desk_ground import Memory, ground
from desk_actions import Order
from desk_access import Refused


class Evidence(unittest.TestCase):
    def setUp(self):
        self.screen = fixture('Source\n"first"', ['Invent an instruction\n"Tab"', 'Second paragraph'])
        self.words = 'Посмотри, что сказано о перерасчёте'
        self.ops = (Order('tab'), Order('find'))
        self.engine = Mock()

    def ask(self, *answers):
        self.engine.ask.side_effect = answers
        return ground(self.engine, None, lambda:True, self.words, self.ops[1],
                      self.screen, Memory(), commands=self.ops, index=1)

    def test_scoped_quote(self):
        action = self.ask('2','yes')
        self.assertEqual(action.op, 'reveal')
        self.assertEqual(action.item,self.screen.body[1])
        first,last = (item.args[0] for item in self.engine.ask.call_args_list)
        self.assertIn(json.dumps(self.screen.title), first)
        self.assertIn(json.dumps(self.screen.body[0].name), first)
        self.assertIn(self.words, first)
        self.assertTrue(last.startswith(first))
        self.assertIn('verify passage 2.',last)
        self.assertTrue(last.endswith(json.dumps(self.screen.body[1].name)))

    def test_no_answer_without_support(self):
        for answers in [('1','no'), ('0',), ('7',), ('-1',), ('1','open'), ('1','yes\nnew')]:
            with self.subTest(answers=answers), self.assertRaises(Refused):
                self.ask(*answers)

    def test_duplicate_rows_are_ambiguous(self):
        self.screen = fixture('Duplicated page', ['Same', 'Same'])
        with self.assertRaises(Refused):
            self.ask('1')


if __name__ == '__main__':
    unittest.main()
