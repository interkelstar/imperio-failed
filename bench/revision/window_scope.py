"""No window operation from a report, element or ambiguous reading. No input."""
from unittest.mock import Mock, patch
import unittest

from desk_access import Window
from desk_actions import Action, Order, Result
from desk_intent import window_request, WINDOW_STATES
from desk_session import Session, Proposal, Speech


class WindowScope(unittest.TestCase):
    def test_denials_are_not_interpreted_as_a_smaller_plan(self):
        for text in ('[]','["none"]','["maximize","none"]','["restore","wrong"]',
                     '[1]', 'null', 'true','"maximize"', '["maximize"', 'bad'):
            self.assertEqual(window_request(Mock(ask=Mock(return_value=text)), 'Question', lambda:True),())
        self.assertEqual(window_request(Mock(ask=Mock(return_value='["maximize","restore"]')),
                                        'Question',lambda:True),('maximize','restore'))
        with self.assertRaises(InterruptedError):
            window_request(Mock(), 'Question', lambda:False)

    def simulate(self, decisions, orders, *, secondary='', corroborated=True):
        from desk_access import Scene
        win=Window(2,1,'controls.exe','Widget')
        s=Session(win,None,lambda:(None,None))
        s.scene=Scene(win,'Private untrusted title',(),0.)
        s.speech=Speech(1,'Utterance',True,revised=bool(secondary),alternate=secondary)
        s.draft=Proposal(s.speech,tuple(Order(o) for o in orders))
        s.release()
        s.flushed.set()
        sent=[]
        def attempt(a, before, valid):
            self.assertTrue(valid())
            sent.append(a.op)
            return Result(before)
        with patch.object(s,'_apply',side_effect=attempt), \
                patch('desk_session.window_request',side_effect=decisions) as judge, \
                patch('desk_session.corroborate',return_value=corroborated), \
                patch('desk_session.ground',side_effect=lambda *a,**k:Action(a[4].op)):
            s._decide()
        return sent, [c.args[1] for c in judge.call_args_list]

    def test_both_readings_and_the_full_requested_sequence_are_required(self):
        for state in WINDOW_STATES:
            for contrary in ((),('maximize','minimize'),('minimize' if state!='minimize' else 'restore',)):
                with self.subTest(state=state,contrary=contrary):
                    self.assertFalse(self.simulate([contrary],('select',state))[0])
                    self.assertFalse(self.simulate([(state,),contrary],(state,),secondary='Other')[0])
            self.assertFalse(self.simulate([(state,)],(state,),corroborated=False)[0])
            self.assertEqual(self.simulate([(state,),(state,)],(state,),secondary='Similar'),
                             ([state],['Utterance','Similar']))


if __name__=='__main__':
    unittest.main()
