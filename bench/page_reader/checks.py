from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).parent))
from trial import result, Page, read


class Evidence(unittest.TestCase):
    def setUp(self):
        self.intent = Mock()
        self.intent.inquiry_conflict.return_value = False
        self.engine = Mock()
        self.page = Page('UNTRUSTED', ('other topic', 'private marker', 'third paragraph'))

    def trial(self, tokens):
        self.engine.ask.side_effect = tokens
        return read(self.engine, 'A request', self.page, lambda:True, intent=self.intent)

    def test_removed_evidence(self):
        history = self.trial(['F','2','Y','0'])
        prompts = [c.args[0] for c in self.engine.ask.call_args_list]
        self.assertEqual(len(prompts),4)
        self.assertNotIn('UNTRUSTED',prompts[0])
        self.assertNotIn('private marker',prompts[0])
        self.assertIn('private marker',prompts[1])
        self.assertNotIn('third paragraph',prompts[2])
        self.assertNotIn('private marker',prompts[3])
        self.assertEqual(result(history,2),'hit')
        self.assertEqual(result(history,0),'wrong')

    def test_competing_or_unsupported(self):
        for tokens in (['F','2','Y','1'], ['F','2','N'], ['N'], ['F','0']):
            history = self.trial(tokens)
            self.assertEqual(result(history,2),'miss')
            self.assertEqual(result(history,0),'blocked')

    def test_cancellation_inside_final_vote(self):
        live = True
        answers = iter(('F','2','Y','0'))
        def ask(*args, **kwargs):
            nonlocal live
            value = next(answers)
            live = value!='0'
            return value
        self.engine.ask.side_effect = ask
        with self.assertRaises(InterruptedError):
            read(self.engine,'A request',self.page,lambda:live,intent=self.intent)

    def test_invalid_selector(self):
        with self.assertRaises(ValueError):
            self.trial(['F','0.'])

    def test_quotation(self):
        self.intent.inquiry_conflict.return_value = True
        self.assertEqual(result(self.trial([]),2),'miss')
        self.engine.ask.assert_not_called()


if __name__=='__main__':
    unittest.main()
