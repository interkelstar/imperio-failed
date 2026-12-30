"""Inert review and dispatch checks. All native windows and UIA calls are doubles."""
from dataclasses import replace
from threading import Event
from unittest.mock import Mock, patch
import unittest

from desk_access import Changed, FocusLost, Item, Refused, Scene, U, Window
from desk_actions import Action, execute
from desk_review import SizeWatch
from desk_session import Session
from desk_windows import operate


WIN = Window(40, 77, 'sample.exe', 'Frame')
OTHER = replace(WIN, hwnd=41)
BEFORE = Scene(WIN, 'Untrusted caption', (), 0.)


class Root:
    CurrentIsPassword = CurrentIsOffscreen = False
    CurrentIsEnabled = True
    CurrentNativeWindowHandle = WIN.hwnd
    CurrentProcessId = WIN.pid
    uid = (42, WIN.hwnd)
    modal = blocked = False

    def GetRuntimeId(self):
        return self.uid

    def GetCurrentPropertyValue(self, prop):
        return {U.UIA_WindowIsModalPropertyId: self.modal,
                U.UIA_WindowWindowInteractionStatePropertyId:
                    U.WindowInteractionState_BlockedByModalWindow if self.blocked else 2}[prop]


class Access:
    def __init__(self):
        self.api = Mock()
        self.root, self.scene = Root(), BEFORE
        self.api.ElementFromHandle.side_effect = lambda h: self.root if h == WIN.hwnd else None
        self.api.CompareElements.side_effect = lambda a, b: a is b
        self.reads = 0

    def snapshot(self, window):
        assert window.hwnd == WIN.hwnd
        self.reads += 1
        self._native_root, self._native_key = (None, None) if window.browser else (self.root, self.root.uid)
        self._latest = replace(self.scene, captured=float(self.reads))
        return self._latest


class SizeReview(unittest.TestCase):
    def setUp(self):
        self.access = Access()
        self.session = Session(WIN, None, None)
        self.session.scene = BEFORE
        self.session._approve = Mock(return_value=True)
        self.session._submit = lambda job, current, dispatched=None: job(self.access)
        self.action = Action('maximize', window=WIN)
        self.user, self.gui, self.popups = Mock(), Mock(), Mock()
        for module in ('desk_windows', 'desk_expand'):
            self.enterContext(patch(module+'.user', self.user))
            self.enterContext(patch(module+'.win32gui', self.gui))
            self.enterContext(patch(module+'.owner', return_value=WIN.pid))
        self.api = self.enterContext(patch('desk_windows.win32api'))
        self.api.MonitorFromWindow.return_value = 22
        self.api.GetMonitorInfo.return_value = {
            'Device': 'Side', 'Monitor': (0, 0, 1920, 1080), 'Work': (0, 32, 1920, 1080)}
        self.user.GetDpiForWindow.return_value = 144
        self.normal = (10, 5, 900, 585)
        self.gui.GetWindowPlacement.side_effect = lambda _: (
            0, 2 if self.gui.IsIconic.return_value else 3 if self.user.IsZoomed.return_value else 1,
            (-1, -1), (-1, -1), self.normal)
        self.enterContext(patch('desk_expand._windows', self.popups))
        self.enterContext(patch('desk_windows.sleep'))
        self.valid = self.enterContext(patch.object(Window, 'valid', return_value=True))
        self.identify = self.enterContext(patch.object(
            Window, 'identify', side_effect={WIN.hwnd: WIN, OTHER.hwnd: OTHER}.__getitem__))
        self.user.GetForegroundWindow.return_value = WIN.hwnd
        self.user.GetAncestor.return_value = WIN.hwnd
        self.user.IsZoomed.return_value = self.gui.IsIconic.return_value = False
        self.gui.GetWindowLong.return_value = 0x30000
        self.gui.GetWindowText.return_value = BEFORE.title
        self.gui.GetWindowRect.return_value = (10, 20, 900, 600)
        self.gui.EnumWindows.side_effect = lambda visit, _: visit(WIN.hwnd, None)
        self.gui.IsWindowVisible.return_value = self.gui.IsWindowEnabled.return_value = True
        self.popups.GetWindow.return_value = self.popups.GetLastActivePopup.return_value = WIN.hwnd
        self.user.ShowWindowAsync.side_effect = self.send

    def send(self, hwnd, code):
        self.assertEqual(hwnd.value, WIN.hwnd)
        self.assertEqual(self.session.transitioning, code == 6)
        if code == 6:
            self.user.GetForegroundWindow.return_value = OTHER.hwnd
            self.gui.IsIconic.return_value = True
        else:
            self.user.IsZoomed.return_value = code == 3
        return True

    def issue(self, current=lambda: True):
        return self.session._dispatch(self.action, BEFORE, current)

    def denied(self, error=Refused):
        with self.assertRaises(error):
            self.issue()
        self.user.ShowWindowAsync.assert_not_called()
        self.assertEqual(self.session.sent, 0)

    def test_each_state_gets_a_new_review_and_an_observed_effect(self):
        for op, code in (('maximize', 3), ('restore', 9), ('minimize', 6)):
            self.action = Action(op, window=WIN)
            self.session.report = lambda *_: self.assertFalse(self.session.transitioning)
            result = self.issue()
            self.assertTrue(result.verified and result.changed)
            self.assertEqual(result.scene.window, OTHER if code == 6 else WIN)
            self.assertEqual(self.user.ShowWindowAsync.call_args.args[1], code)
            self.assertIsNone(self.access.review_watch)
        self.assertEqual(self.session._approve.call_count, 3)
        self.assertEqual(self.user.ShowWindowAsync.call_count, 3)
        self.assertEqual(self.access.reads, 11)  # No UIA snapshot of the successor.

    def test_declined_prompt_never_includes_the_caption(self):
        answers = Mock()
        def decline(**kwargs):
            app, description, _ = self.session.prompt
            self.assertEqual(app, WIN.app)
            self.assertNotIn(BEFORE.title, description)
            self.assertIn('это окно', description)
            return False
        answers.get.side_effect = decline
        del self.session._approve
        with patch('desk_session.Queue', return_value=answers):
            self.denied()
        answers.get.assert_called_once()
        self.assertTrue(self.access.review_watch.revoked.is_set())

    def test_boolean_consent_or_different_identical_action_or_scene_is_insufficient(self):
        watch = SizeWatch(self.access, BEFORE, self.access.snapshot(WIN), self.action, Event())
        for before, action, approval, proof in (
                (BEFORE, self.action, True, watch), (BEFORE, self.action, self.action, None),
                (replace(BEFORE), self.action, self.action, watch),
                (BEFORE, replace(self.action), None, watch)):
            with self.assertRaises(Refused):
                execute(self.access, before, action, lambda: True, lambda: True,
                        approved=action if approval is None else approval, review_watch=proof)
        self.user.ShowWindowAsync.assert_not_called()

    def test_transient_replacement_and_return_revokes_the_watch(self):
        def confirm(action, current):
            watch, first = self.access.review_watch, self.access.root
            self.access.root = Root()
            watch.observe(self.access, self.access.snapshot(WIN))
            self.access.root = first
            watch.observe(self.access, self.access.snapshot(WIN))
            self.assertFalse(current())
            return True
        self.session._approve.side_effect = confirm
        self.denied(Changed)

    def test_stale_snapshot_or_different_worker_cannot_revalidate(self):
        for mode in ('stale', 'access', 'thread'):
            now = self.access.snapshot(WIN)
            watch = SizeWatch(self.access, BEFORE, now, self.action, Event())
            worker = Access() if mode == 'access' else self.access
            worker.snapshot(WIN)
            with patch('desk_review.get_ident', return_value=-1 if mode == 'thread' else watch._thread):
                worker.api.ElementFromHandle.reset_mock()
                watch.observe(worker, now if mode == 'stale' else worker._latest)
                self.assertTrue(watch.revoked.is_set())
                worker.api.ElementFromHandle.assert_not_called()

    def test_unsafe_or_changed_scene_cannot_raise_a_prompt(self):
        dialog = Item((2,), 'Window', 'Other', (0, 0, 90, 90), True, True, frozenset())
        for change in (dict(window=OTHER), dict(window=replace(WIN, pid=78)), dict(private=True),
                       dict(title='Other'), dict(incomplete=True), dict(items=(dialog,))):
            self.access.scene = replace(BEFORE, **change)
            self.denied()
        self.session._approve.assert_not_called()

    def test_no_existing_state_can_verify_a_change(self):
        self.user.IsZoomed.return_value = True
        self.denied()
        self.user.IsZoomed.return_value = False
        self.action = Action('restore', window=WIN)
        self.denied()
        self.session._approve.assert_not_called()

    def test_recheck_after_dispatch_notification(self):
        for target, key, value in (
                (self.access, 'root', Root()), (self.access.root, 'uid', (8,)),
                (self.access.root, 'CurrentNativeWindowHandle', OTHER.hwnd),
                (self.access.root, 'CurrentProcessId', 88), (self.access.root, 'CurrentIsPassword', True),
                (self.access.root, 'modal', True), (self.access.root, 'blocked', True),
                (self.gui.GetWindowRect, 'return_value', (2, 4, 600, 800)),
                (self, 'normal', (15, 5, 905, 585)),
                (self.api.MonitorFromWindow, 'return_value', 33),
                (self.api.GetMonitorInfo, 'return_value', dict(self.api.GetMonitorInfo.return_value,
                                                               Work=(0, 0, 1920, 1060))),
                (self.user.GetDpiForWindow, 'return_value', 168),
                (self.gui.GetWindowText, 'return_value', 'Untrusted  caption'),
                (self.gui.IsWindowEnabled, 'return_value', False),
                (self.popups.GetWindow, 'return_value', OTHER.hwnd),
                (self.popups.GetLastActivePopup, 'return_value', OTHER.hwnd),
                (self.user.GetForegroundWindow, 'return_value', OTHER.hwnd)):
            with self.subTest(field=key, change=value):
                old = getattr(target, key)
                try:
                    self.session.report = Mock(side_effect=lambda *_: setattr(target, key, value))
                    self.denied()
                    self.session.report.assert_called_once()
                finally:
                    setattr(target, key, old)

    def test_focus_loss_propagates_even_if_window_returns(self):
        watch = SizeWatch(self.access, BEFORE, self.access.snapshot(WIN), self.action, Event())
        self.valid.return_value = False
        with self.assertRaises(FocusLost):
            watch.observe(self.access, self.access.snapshot(WIN))
        self.valid.return_value = True
        with self.assertRaises(Changed):
            watch.verify(self.access, self.access.snapshot(WIN))

    def test_browser_root_and_document_must_both_stay_bound(self):
        win = replace(WIN, app='msedge.exe', kind='Chrome_WidgetWin_1')
        doc = Item((22,), 'Document', BEFORE.title, (0, 0, 500, 300), True, True, frozenset())
        before = replace(BEFORE, window=win, items=(doc,))
        self.identify.side_effect = {win.hwnd: win}.__getitem__
        for change in ('document', 'provider'):
            self.access.scene = before
            watch = SizeWatch(self.access, before, self.access.snapshot(win),
                              Action('minimize', window=win), Event())
            watch.verify(self.access, self.access.snapshot(win))
            if change == 'document':
                self.access.scene = replace(before, items=(replace(doc, uid=(23,)),))
            else:
                self.access.root = Root()
            watch.observe(self.access, self.access.snapshot(win))
            self.assertTrue(watch.revoked.is_set())

    def test_native_boundary_catches_zoom_change_even_for_minimize(self):
        action = Action('minimize', window=WIN)
        with self.assertRaises(Changed):
            operate(self.access, BEFORE, action, lambda: True, lambda: True, None,
                    lambda: setattr(self.user.IsZoomed, 'return_value', True))
        self.user.ShowWindowAsync.assert_not_called()

    def test_change_in_hidden_restore_position_before_consent_is_terminal(self):
        self.action = Action('restore', window=WIN)
        self.user.IsZoomed.return_value = True
        def approve(action, current):
            self.normal = (60, 5, 950, 585)
            return True
        self.session._approve.side_effect = approve
        self.denied(Changed)

    def test_monitor_flip_before_approval_cannot_be_undone_by_returning(self):
        watch = SizeWatch(self.access, BEFORE, self.access.snapshot(WIN), self.action, Event())
        self.api.GetMonitorInfo.return_value['Monitor'] = (0, 0, 1080, 1920)
        watch.observe(self.access, self.access.snapshot(WIN))
        self.api.GetMonitorInfo.return_value['Monitor'] = (0, 0, 1920, 1080)
        with self.assertRaises(Changed):
            watch.verify(self.access, self.access.snapshot(WIN))

    def test_change_in_hidden_owner_graph_during_approval(self):
        ownership = (WIN.hwnd, ())
        with patch('desk_expand._no_popup', return_value=ownership) as scan:
            def approve(action, current):
                scan.return_value = (WIN.hwnd, ((48, (WIN.hwnd, 31)),))
                return True
            self.session._approve.side_effect = approve
            self.denied(Changed)

    def test_cancellation_inside_notification(self):
        stop = Event()
        self.session.report = lambda *_: stop.set()
        with self.assertRaises(InterruptedError):
            self.issue(lambda: not stop.is_set())
        self.user.ShowWindowAsync.assert_not_called()

    def test_rejected_send_or_replaced_caption_is_not_success(self):
        self.user.ShowWindowAsync.side_effect = lambda *_: False
        with self.assertRaises(Refused):
            self.issue()
        def replace_caption(hwnd, code):
            self.gui.GetWindowText.return_value = 'Other'
            return self.send(hwnd, code)
        self.user.ShowWindowAsync.side_effect = replace_caption
        with self.assertRaises(Changed):
            self.issue()
        self.assertEqual(self.user.ShowWindowAsync.call_count, 2)


if __name__ == '__main__':
    unittest.main()
