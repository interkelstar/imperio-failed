"""Provider continuity around a visible approval, without real Windows input."""
from dataclasses import replace
from threading import Event
import time
import unittest
from unittest.mock import Mock,patch

from desk_access import Changed, FocusLost, Item, Scene, Window, Refused
from desk_actions import Action
from desk_session import Session


def target():
    return Item((9,), 'CheckBox', 'Visible panel', (0,0,120,24),
                True, True, frozenset(['Toggle']), toggle=0)


class Providers:
    class Ref:
        CurrentIsPassword = False

    def __init__(self,window):
        self.api = Mock()
        self.api.CompareElements.side_effect = lambda x,y: x is y
        self.scene = Scene(window,'Panel',(target(),),time.monotonic())
        self.base = self.Ref()
        self.refs = {}
        self.review_watch = None
        self.control = Mock(CurrentToggleState=0)
        self.control.Toggle.side_effect = self.flip
        self.original = self.base
        self.document = self.Ref()
        self.mismatch = False
        self.reads = 0

    def snapshot(self,win,**kw):
        self.reads+=1
        self.refs = {(9,):self.base, (10,):self.document}
        return self.scene

    def revalidate(self,row,provider):
        if row not in self.scene.items or provider is not self.refs[(9,)]:
            raise Changed()

    def pattern(self,row,kind):
        if kind!='Toggle':
            raise AssertionError
        return self.control

    def flip(self):
        if not self.mismatch:
            self.control.CurrentToggleState = 1
        self.scene = replace(self.scene,items=(replace(target(),toggle=1),))


class Approval(unittest.TestCase):
    def setUp(self):
        win = Window(3,8,'inert.exe','Test')
        self.p = Providers(win)
        self.session = Session(win,None,None)
        self.session.scene = self.p.scene
        self.session._approve = Mock(return_value=True)
        self.action = Action('toggle',target(),'1')
        def submit(work,current,dispatched=None):
            if not current():
                raise InterruptedError
            return work(self.p)
        self.session._submit = submit
        self.enterContext(patch('desk_actions.require_focus'))
        self.enterContext(patch.object(Window,'valid',return_value=True))

    def issue(self,current=lambda:True):
        return self.session._dispatch(self.action,self.session.scene,current)

    def test_explicit_approval_with_pinned_provider(self):
        self.assertTrue(self.issue().verified)
        self.p.control.Toggle.assert_called_once()
        self.session._approve.assert_called_once()
        self.assertIsNone(self.p.review_watch)

    def test_same_id_and_label_cannot_acquire_a_review(self):
        def confirm(action,current):
            self.p.base = self.p.Ref()
            return True
        self.session._approve.side_effect = confirm
        with self.assertRaises(Changed):
            self.issue()
        self.p.control.Toggle.assert_not_called()

    def test_transient_replacement_and_return_during_review(self):
        def confirm(action,current):
            self.p.base = self.p.Ref()
            watch = self.p.review_watch
            watch.observe(self.p,self.p.snapshot(None))
            self.p.base = self.p.original
            watch.observe(self.p,self.p.snapshot(None))
            self.assertFalse(current())
            return True
        self.session._approve.side_effect = confirm
        with self.assertRaises(Changed):
            self.issue()
        self.p.control.Toggle.assert_not_called()

    def test_conflicting_control_cancels_pending_review(self):
        def confirm(action,current):
            rival = replace(target(),uid=(12,))
            self.p.review_watch.observe(self.p,replace(self.p.scene,items=(target(),rival)))
            return current()
        self.session._approve.side_effect = confirm
        with self.assertRaises(Changed):
            self.issue()
        self.p.control.Toggle.assert_not_called()

    def test_missing_identity_during_open_withholds_prompt(self):
        self.p.scene = replace(self.p.scene,duplicates=frozenset({target().uid}))
        with self.assertRaises(Changed):
            self.issue()
        self.session._approve.assert_not_called()
        self.p.control.Toggle.assert_not_called()

    def test_no_consent_no_attempt(self):
        self.session._approve.return_value=False
        with self.assertRaises(Refused):
            self.issue()
        self.assertTrue(self.p.review_watch.revoked.is_set())
        self.p.control.Toggle.assert_not_called()

    def test_internal_dispatch_without_review_is_rejected(self):
        with self.assertRaises(Changed):
            self.session._issue(self.action,self.p.scene,lambda:True)
        self.p.control.Toggle.assert_not_called()

    def test_document_provider_replaced_after_dispatch_notification(self):
        doc = replace(target(),role='Document',uid=(10,),ops=frozenset(),toggle=-1)
        self.p.scene = self.session.scene = replace(self.p.scene,items=(doc,target()))
        self.session.report = lambda *_: setattr(self.p,'document',self.p.Ref())
        self.session._approve.return_value=True
        with self.assertRaises(Changed):
            self.issue()
        self.p.control.Toggle.assert_not_called()

    def test_live_state_disagrees_at_dispatch_boundary(self):
        self.session.report = lambda *_: setattr(self.p.control,'CurrentToggleState',1)
        with self.assertRaises(Changed):
            self.issue()
        self.p.control.Toggle.assert_not_called()

    def test_visible_invoke_review_cannot_survive_a_form_change_or_focus_loss(self):
        button = replace(target(),role='Button',ops=frozenset({'Invoke'}),toggle=-1)
        self.p.scene = self.session.scene = replace(self.p.scene,items=(button,))
        self.action = Action('invoke',button)
        def confirm(action,current):
            self.p.review_watch.observe(self.p,self.p.snapshot(None))
            return current()
        self.session._approve.side_effect = confirm
        for error,expected in ((Refused(),Changed),(FocusLost(),FocusLost),(InterruptedError(),InterruptedError)):
            self.p.require_invoke = Mock(side_effect=[None,error])
            with self.assertRaises(expected):
                self.issue()
            self.assertTrue(self.p.review_watch.revoked.is_set())
            self.assertEqual(self.p.require_invoke.call_count,2)
        self.p.control.Invoke.assert_not_called()

    def test_new_speech_after_consent_wins(self):
        stop=Event()
        self.session._approve.side_effect=lambda *args: stop.set() or True
        with self.assertRaises(InterruptedError):
            self.issue(lambda:not stop.is_set())
        self.p.control.Toggle.assert_not_called()

    def test_stale_pattern_state_does_not_verify_new_cache(self):
        self.p.mismatch=True
        with self.assertRaises(Refused):
            self.issue()
        self.p.control.Toggle.assert_called_once()


if __name__=='__main__':
    unittest.main()
