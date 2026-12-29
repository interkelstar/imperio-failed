"""Check late review invalidation on a linked pair, with inert providers only."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


sys.path.insert(0,str(Path(__file__).resolve().parent))
import reveal_dispatch as linked
from reveal_checks import BUTTON, SECOND, array
from desk_access import Refused


class FinalRead(unittest.TestCase):
    def setUp(self):
        helper = linked.Linked()
        self.addCleanup(helper.doCleanups)
        helper.setUp()
        self.s = helper.s
        self.t = helper.tree
        self.approve = helper.approve
        # Like Session._submit, end the session if a dispatched operation
        # was interrupted before a receipt. A synchronous exception alone
        # would allow _decide to try a third ground call on the same input.
        original = self.s._submit
        def guarded(work, current, dispatched=None):
            try:
                return original(work, current, dispatched)
            except (InterruptedError,Refused):
                if dispatched is not None and dispatched.is_set():
                    self.s.cancel('inert unconfirmed operation')
                raise
        self.s._submit = guarded

    def decide(self):
        # Production _submit retires an attempted effect without a receipt.
        # Linked replaces that queue with synchronous work on this double.
        try:
            self.s._decide()
        except (InterruptedError,Refused):
            self.s.cancel('inert refusal')

    def slow(self, place, elapsed):
        clock = [10.]
        actions, reveal = 'desk_actions.monotonic','desk_reveal.monotonic'
        original = self.t.two.Select.side_effect
        advanced = []

        def jump():
            if not advanced:
                advanced.append(True)
                clock[0] += elapsed

        def select():
            original()
            if place=='snapshot':
                self.t.before_read = jump
            elif place=='parent':
                self.t.require_document.side_effect = lambda _,r:jump() if r.uid==SECOND.uid else None
            elif place=='focus':
                previous = self.t.api.GetFocusedElement.return_value
                def focus():
                    if self.t.require_document.call_args.args[1].uid==SECOND.uid:
                        jump()
                    return previous
                self.t.api.GetFocusedElement.side_effect = focus

        self.t.two.Select.side_effect = select
        with patch(actions,lambda:clock[0]),patch(reveal,lambda:clock[0]):
            self.decide()
        self.assertEqual(advanced,[True])
        self.t.two.Select.assert_called_once()

    def test_on_time_terminal_observation(self):
        self.slow('snapshot',.18)
        self.assertEqual(self.s.outcome,'done')

    def test_overdue_first_selection_snapshot(self):
        self.slow('snapshot',2.)
        self.assertNotEqual(self.s.outcome,'done')

    def test_overdue_final_ancestry_read(self):
        self.slow('parent',2.)
        self.assertNotEqual(self.s.outcome,'done')

    def test_overdue_last_focus_lookup(self):
        self.slow('focus',2.)
        self.assertNotEqual(self.s.outcome,'done')

    def during_last_field_scan(self, change):
        # The dispatch notification precedes the final revalidation. During
        # bind_choice, the button's mutable form scan runs once before the
        # descendant walk and once after the association is checked.
        tree, session = self.t, self.s
        checks = []
        fired = []
        def scan(window, item):
            if item!=BUTTON or tree.two.Select.called:
                return
            checks.append(item.uid)
            if len(checks)==2:
                change(tree)
                fired.append(True)
        def sent(kind,data):
            if (kind,data)==('sent','choose'):
                tree.require_invoke.side_effect = scan
        session.report = sent
        self.decide()
        tree.button.Invoke.assert_called_once()
        self.assertEqual(fired,[True])
        self.assertEqual(self.approve.call_count,2)
        tree.two.Select.assert_not_called()
        # A later stop can still acknowledge the already-confirmed opening.
        self.assertEqual(session.count,1)

    def test_selection_container_hidden_during_final_scan(self):
        def hide(t):
            t.show(False)
            for node in (t.listing,t.one,t.two):
                node.CurrentIsOffscreen = True
        self.during_last_field_scan(hide)

    def test_controller_rebound_during_final_scan(self):
        self.during_last_field_scan(lambda t:setattr(t.button,'CurrentControllerFor',array(t.other)))

    def test_automation_id_changed_during_final_scan(self):
        self.during_last_field_scan(lambda t:setattr(t.two,'CurrentAutomationId','Different'))

    def test_focus_moved_inside_window_during_final_scan(self):
        def move(t):
            t.button.CurrentHasKeyboardFocus = False
            t.other.CurrentHasKeyboardFocus = True
            t.api.GetFocusedElement.return_value = t.other
        self.during_last_field_scan(move)

    def test_session_cancelled_during_final_scan(self):
        self.during_last_field_scan(lambda _:self.s.cancel())

    def test_correction_returns_to_identical_text_during_final_scan(self):
        original = self.s.speech
        def replace_and_return(_):
            self.s._publish('Different',False,original.epoch)
            self.s._publish(original.words,True,original.epoch)
            self.assertEqual(original.key,self.s.speech.key)
            self.assertFalse(original.same_input(self.s.speech))
            self.s.draft = replace(self.s.draft,source=self.s.speech,orders=(linked.Order('stop'),))
        self.during_last_field_scan(replace_and_return)


if __name__=='__main__':
    unittest.main()
