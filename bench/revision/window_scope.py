"""No window operation from a report, element or ambiguous reading. No input."""
from unittest.mock import Mock, patch
import unittest

from desk_access import Window, Refused, Scene
from desk_actions import Action, Order, Result, execute
from desk_intent import window_request, WINDOW_STATES
from desk_session import Session, Proposal, Speech
from desk_speaker import foreground_only


class WindowScope(unittest.TestCase):
    def test_denials_are_not_interpreted_as_a_smaller_plan(self):
        for text in ('[]','["none"]','["maximize","none"]','["restore","wrong"]',
                     '[1]', 'null', 'true','"maximize"', '["maximize"', 'bad'):
            self.assertEqual(window_request(Mock(ask=Mock(return_value=text)), 'Question', lambda:True),())
        self.assertEqual(window_request(Mock(ask=Mock(return_value='["maximize","restore"]')),
                                        'Question',lambda:True),('maximize','restore'))
        with self.assertRaises(InterruptedError):
            window_request(Mock(), 'Question', lambda:False)

    def simulate(self, decisions, orders, *, secondary='', corroborated=True, targets=(True,True)):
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
            self.assertEqual(a.window,win)
            sent.append(a.op)
            return Result(before)
        with patch.object(s,'_apply',side_effect=attempt), \
                patch('desk_session.window_request',side_effect=decisions) as judge, \
                patch('desk_session.foreground_only',side_effect=targets), \
                patch('desk_session.corroborate',return_value=corroborated), \
                patch('desk_session.ground',side_effect=lambda *a,**k:Action(a[4].op)):
            s._decide()
        return sent, [c.args[1] for c in judge.call_args_list]

    def test_recipient_does_not_depend_on_screen_or_plan(self):
        for verdict in ('','A','A ','B','C','a','AC'):
            engine=Mock()
            engine.ask.return_value=verdict
            self.assertEqual(foreground_only(engine,'Speaker',lambda:True),verdict=='A')
            self.assertIn('Speaker',engine.ask.call_args.args[0])
            self.assertNotIn('Private untrusted title',engine.ask.call_args.args[0])
        with self.assertRaises(InterruptedError):
            foreground_only(engine,'Speaker',Mock(side_effect=[True,False]))

    def test_exact_review_names_only_this_window(self):
        win=Window(2,1,'controls.exe','Widget')
        s=Session(win,None,None)
        s.scene=Scene(win,'Private untrusted title',(),0.)
        for state in WINDOW_STATES:
            action=Action(state,window=win)
            self.assertTrue(action.review)
            answered=[]
            def authorize():
                if not answered:
                    app, message, reply=s.prompt
                    self.assertEqual(app,win.app)
                    self.assertNotIn(s.scene.title,message)
                    answered.append(message)
                    reply(True)
                return True
            self.assertTrue(s._approve(action,authorize))
            self.assertEqual(len(answered),1)
            self.assertIsNone(s.prompt)
        for op in ('tab','next','down','new'):
            self.assertFalse(Action(op).review)

    def test_review_flag_or_an_action_without_live_observation_cannot_resize(self):
        win=Window(2,1,'controls.exe','Widget')
        scene=Scene(win,'Untrusted caption',(),0.)
        with patch.object(Window,'valid',return_value=True), patch('desk_windows.operate') as native:
            for state in WINDOW_STATES:
                action=Action(state,window=win)
                for approval in (False, True, action):
                    with self.assertRaises(Refused):
                        execute(Mock(),scene,action,lambda:True,lambda:True,approved=approval)
        native.assert_not_called()

    def test_a_named_or_competing_recipient_cannot_resize_the_origin(self):
        for scope in ((False,True),(True,False)):
            for state in WINDOW_STATES:
                self.assertFalse(self.simulate([(state,)]*2,(state,),secondary='Other',targets=scope)[0])
                self.assertFalse(self.simulate([(state,)],('switch',state))[0])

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
