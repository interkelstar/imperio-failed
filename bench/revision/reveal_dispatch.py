"""Exercise actual proposal, review and dispatch on an inert linked list."""
from dataclasses import replace
from pathlib import Path
from queue import Empty, Queue
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).parent))
from reveal_checks import Tree, REGION, BUTTON, FIRST, SECOND, OTHER, WIN, yes, array
from desk_actions import Action, Order, execute
from desk_access import Changed, Refused, Window
from desk_session import Session, Proposal, Speech
from desk_reveal import RevealWatch


class Linked(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch('desk_actions.require_focus'))
        self.enterContext(patch.object(Window, 'valid', return_value=True))
        self.enterContext(patch('desk_reveal._geometry', return_value=(REGION, ())))
        self.enterContext(patch('desk_reveal._inside'))
        self.enterContext(patch('desk_reveal.sleep'))
        t = self.tree = Tree()
        t.review_watch = t.list_ticket = None
        t.button.Invoke = Mock(side_effect=t.show)
        def select():
            t.change(FIRST, selected=False)
            t.change(SECOND, selected=True)
            t.two.CurrentIsSelected, t.one.CurrentIsSelected = True, False
            t.listing.GetCurrentSelection = lambda: array(t.two)
        t.two.Select = Mock(side_effect=select)
        old = t.pattern
        t.pattern = lambda r,k: t.button if k=='Invoke' and r == BUTTON else old(r,k)
        s = self.s = Session(WIN, None, lambda:(None,None), list_observer=RevealWatch)
        s.scene = t.scene
        s.speech = Speech(1, 'Synthetic', True)
        s.draft = Proposal(s.speech, (Order('press'), Order('select')))
        s.release()
        s.flushed.set()
        self.reviews = []

        def accept(action, current):
            self.reviews.append(action)
            self.assertTrue(current())
            return True

        def submit(work, current, dispatched=None):
            self.assertTrue(current())
            result = work(t)
            s.scene = result.scene
            return result
        s._submit = submit
        self.approve = s._approve = Mock(side_effect=accept)
        self.enterContext(patch('desk_session.corroborate', return_value=True))
        self.enterContext(patch('desk_session.attribution_conflict', return_value=False))
        self.enterContext(patch('desk_session.withdrawal_conflict', return_value=False))
        self.gate = self.enterContext(patch('desk_session.requires_list',return_value=True))
        self.ground = self.enterContext(patch('desk_session.ground',side_effect=[
            Action('invoke', BUTTON), Action('choose', replace(SECOND, visible=True))]))

    def test_two_independent_reviews(self):
        self.s._decide()
        self.assertEqual(self.s.outcome, 'done', self.s.message)
        self.assertEqual([a.op for a in self.reviews], ['invoke','choose'])
        self.assertTrue(all(a.list_step for a in self.reviews))
        self.tree.button.Invoke.assert_called_once()
        self.tree.two.Select.assert_called_once()
        self.assertIsNone(self.tree.list_ticket)

    def test_missing_provider_refuses_both_steps_without_prompt(self):
        production = Session(WIN, None, lambda:(None,None))
        production._submit = Mock(side_effect=AssertionError('unexpected submission'))
        for op, row in [('invoke', BUTTON), ('choose', SECOND)]:
            with self.assertRaises(Refused):
                production._dispatch(Action(op, row, list_step=True), self.tree.scene, yes)
        production._submit.assert_not_called()
        self.assertIsNone(production.prompt)
        self.assertEqual(production.sent, 0)

    def test_idle_apartment_polls_keep_the_read_token(self):
        s, t = self.s, self.tree
        token = s._checking_tab = object()
        proof, reply = Mock(), Queue()

        def opened(access):
            access.list_ticket = (proof, yes)
            return Mock(scene=access.scene)

        calls = 0
        def receive(timeout):
            nonlocal calls
            calls += 1
            if calls == 1:
                return opened, reply
            if calls >= 3:
                self.assertIs(s._read_ticket, token)
            if calls == 4:
                s.done.set()
            raise Empty

        with patch.object(s.jobs, 'get', side_effect=receive):
            s._apartment(t)
        first = reply.get_nowait().scene
        self.assertEqual(t.scene.captured, first.captured + 2)
        self.assertIs(s.scene, t.scene)
        self.assertEqual(proof.observe.call_count, 2)
        proof.invalidate.assert_not_called()

    def test_no_consent_for_row(self):
        self.approve.side_effect = [True,False]
        self.s._decide()
        self.assertEqual(self.s.outcome,'error')
        self.assertEqual(self.approve.call_count,2)
        self.tree.button.Invoke.assert_called_once()
        self.tree.two.Select.assert_not_called()

    def test_late_selection_cannot_hide_a_missed_receipt(self):
        t = self.tree
        apply = t.two.Select.side_effect
        observations = []

        def delayed():
            def read():
                observations.append(True)
                if len(observations) == 2:
                    apply()
            t.before_read = read

        t.two.Select.side_effect = delayed
        self.s._decide()
        self.assertEqual(self.s.outcome, 'error')
        self.assertEqual(observations, [True])
        t.two.Select.assert_called_once()

    def test_unrelated_row(self):
        self.ground.side_effect = [Action('invoke',BUTTON),Action('choose',OTHER)]
        self.s._decide()
        self.assertEqual(self.s.outcome,'error')
        self.assertEqual(self.approve.call_count,1)
        self.tree.two.Select.assert_not_called()

    def test_conflicting_live_framework_cannot_authorize_focus(self):
        t = self.tree
        t.two.CurrentFrameworkId = 'Qt'
        t.two.CurrentIsKeyboardFocusable = True
        t.two.SetFocus = Mock()
        self.s._decide()
        self.assertEqual(self.s.outcome, 'error')
        self.approve.assert_not_called()
        t.button.Invoke.assert_not_called()
        t.two.Select.assert_not_called()
        t.two.SetFocus.assert_not_called()

    def test_cannot_infer_show(self):
        self.gate.return_value = False
        self.s._decide()
        self.assertEqual(self.s.outcome,'error')
        self.approve.assert_not_called()
        self.tree.button.Invoke.assert_not_called()

    def test_toggle_cannot_pay_for_a_requested_disclosure(self):
        self.ground.side_effect = [Action('toggle',OTHER,'1')]
        self.s._decide()
        self.assertEqual(self.s.outcome, 'error')
        self.approve.assert_not_called()
        self.tree.button.Invoke.assert_not_called()
        self.tree.two.Select.assert_not_called()

    def test_unlinked_show_rejected_before_review(self):
        self.tree.button.CurrentControllerFor = None
        self.s._decide()
        self.approve.assert_not_called()
        self.tree.button.Invoke.assert_not_called()

    def test_controller_replaced_before_second_dispatch(self):
        def approve(action, current):
            if action.op=='choose':
                self.tree.button.CurrentControllerFor = None
            return True
        self.approve.side_effect = approve
        self.s._decide()
        self.tree.button.Invoke.assert_called_once()
        self.assertEqual(self.approve.call_count,2)
        self.tree.two.Select.assert_not_called()

    def test_approval_is_insufficient_without_link(self):
        for op, row in [('invoke',BUTTON),('choose',SECOND)]:
            action=Action(op,row,list_step=True)
            with self.assertRaises(Changed):
                execute(self.tree,self.tree.scene,action,yes,yes,approved=action)
        self.tree.button.Invoke.assert_not_called()
        self.tree.two.Select.assert_not_called()


if __name__=='__main__':
    unittest.main()
