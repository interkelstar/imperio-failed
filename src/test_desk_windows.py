"""Inert transition tests. No desktop enumeration, activation or model startup."""
from contextlib import ExitStack
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import desk_windows as bridge
from desk_actions import Action
from desk_access import Changed, Refused, Scene, U, Window
from desk_windows import launch as original_launch


class Transitions(unittest.TestCase):
    def setUp(self):
        context = ExitStack()
        self.addCleanup(context.close)

        def fake(name):
            return context.enter_context(patch.object(bridge, name))
        self.user, self.gui = fake('user'), fake('win32gui')
        # Size checks must never consult the real desktop in these fixtures.
        context.enter_context(patch('desk_expand._no_popup', return_value=()))
        self.user.GetAncestor.side_effect = lambda hwnd, _: hwnd
        self.gui.GetWindowRect.return_value = (10, 20, 900, 600)
        self.launch = fake('launch')
        self.launch.side_effect = lambda name, check: (check(), self.launch.return_value)[1]
        self.candidates = fake('candidates')
        self.inventory = fake('inventory')
        self.identity = fake('identity')
        self.identity.return_value = False
        self.owner = fake('owner')
        self.markers = fake('markers')
        self.index = fake('settings_index')
        self.now = 0.
        fake('monotonic').side_effect = lambda: self.now
        fake('sleep').side_effect = self.advance
        self.source = Window(1, 100, 'notes.exe', 'Fixture')
        self.target = Window(2, 200, 'calculatorapp.exe', 'Fixture')
        self.other = Window(3, 300, 'calculatorapp.exe', 'Fixture')
        self.windows = {v.hwnd: v for v in (self.source, self.target, self.other)}
        self.owner.side_effect = lambda h: self.windows[h].pid
        context.enter_context(patch.object(Window, 'identify', side_effect=self.windows.__getitem__))
        context.enter_context(patch.object(Window, 'valid', return_value=True))
        self.gui.GetWindowText.side_effect = {1: 'Source', 2: 'Target', 3: 'Other'}.__getitem__
        self.gui.GetWindowLong.return_value = 0x30000
        self.gui.IsIconic.return_value = False
        self.user.GetForegroundWindow.return_value = 2
        self.inventory.return_value = [(self.target, 'Target')]
        self.before = Scene(self.source, 'Source', (), 0.)
        self.access = Mock()
        self.access.snapshot.side_effect = lambda win: Scene(win, 'Verified', (), self.now)
        self.valid = Mock(return_value=True)
        self.active = Mock(return_value=True)
        self.transition = Mock()
        self.issued = Mock()

    def advance(self, seconds):
        self.now += seconds

    def run_action(self, op, arg='', window=None):
        return bridge.operate(self.access, self.before, Action(op, value=arg, window=window),
                              self.valid, self.active, self.transition, self.issued)

    def test_revoke_while_preparing_packaged_activation(self):
        manager = Mock()
        def create(*args, **kwargs):
            self.valid.return_value = False
            return manager
        self.launch.side_effect = original_launch
        with patch.object(bridge, 'CoCreateInstance', side_effect=create):
            with self.assertRaises(InterruptedError):
                self.run_action('launch', 'Calculator')
        manager.ActivateApplication.assert_not_called()
        self.transition.assert_not_called()
        self.issued.assert_not_called()

    def test_unknown_launch_cannot_dispatch(self):
        with self.assertRaises(Refused):
            self.run_action('launch', 'Something from a page')
        self.launch.assert_not_called()
        self.issued.assert_not_called()

    def test_previous_window_of_same_application_is_not_a_postcondition(self):
        self.source = Window(1, 120, 'calculatorapp.exe', 'Fixture')
        self.before = Scene(self.source, 'Source', (), 0.)
        self.launch.return_value = 200
        self.candidates.side_effect = [{self.source}, {self.target}]
        self.user.GetForegroundWindow.side_effect = [1, 1, 2]
        result = self.run_action('launch', 'Calculator')
        self.assertEqual(self.target, result.scene.window)
        self.access.snapshot.assert_called_once_with(self.target)
        self.candidates.assert_called_with('calculatorapp.exe', 200)
        self.transition.assert_called_once_with(True)

    def test_matching_name_in_foreign_process_rejected_before_observation(self):
        self.launch.return_value = 200
        self.candidates.side_effect = [set(), {self.target}]
        self.user.GetForegroundWindow.return_value = 3
        with self.assertRaises(Changed):
            self.run_action('launch', 'Calculator')
        self.access.snapshot.assert_not_called()

    def test_two_destinations_or_existing_folder_are_not_unique(self):
        pair = {self.target, self.other}
        self.assertIsNone(bridge.destination(set(), pair, 'notepad.exe'))
        self.assertIsNone(bridge.destination(pair, pair, 'notepad.exe'))
        self.assertIsNone(bridge.destination({self.target}, {self.target}, 'explorer.exe'))
        self.assertEqual(self.other, bridge.destination({self.target}, pair, 'notepad.exe'))

    def test_shell_namespace_only_in_single_new_frame(self):
        target = Window(7, 710, 'explorer.exe', 'CabinetWClass')
        self.windows[7] = target
        unrelated, match = Mock(HWND=8), Mock(HWND=7)
        views = Mock(Count=2)
        views.Item.side_effect = [unrelated, match] * 2 + [match, match]
        match.Document.Folder.Self.Path = 'C:\\Fixture'
        with patch('comtypes.client.CreateObject') as create:
            create.return_value.Windows.return_value = views
            self.assertFalse(bridge.explorer_home(target))
            match.Document.Folder.Self.Path = bridge.APPS['File Explorer'][1].lower()
            self.assertTrue(bridge.explorer_home(target))
            self.assertFalse(bridge.explorer_home(target))
            create.side_effect = OSError
            self.assertFalse(bridge.explorer_home(target))

    def test_foreign_folder_never_focused_or_observed(self):
        self.candidates.side_effect = lambda *a: set() if len(a) == 1 else {self.target}
        with patch.object(bridge, 'explorer_home', return_value=False):
            with self.assertRaises(Changed):
                self.run_action('launch', 'File Explorer')
            self.user.GetForegroundWindow.return_value = 1
            with self.assertRaises(Refused):
                self.run_action('launch', 'File Explorer')
        self.access.api.ElementFromHandle.assert_not_called()
        self.access.snapshot.assert_not_called()

    def test_shell_scope_rechecked_after_observation(self):
        self.candidates.side_effect = [set(), {self.target}]
        with patch.object(bridge, 'explorer_home', side_effect=[True, False]):
            with self.assertRaises(Changed):
                self.run_action('launch', 'File Explorer')
        self.access.snapshot.assert_called_once()

    def test_cancel_during_provider_lookup_blocks_focus_fallback(self):
        self.user.GetForegroundWindow.return_value = 1
        element = Mock()

        def lookup(_):
            self.valid.return_value = False
            return element
        self.access.api.ElementFromHandle.side_effect = lookup
        with self.assertRaises(InterruptedError):
            self.run_action('switch', 'Target', self.target)
        element.SetFocus.assert_not_called()
        self.access.snapshot.assert_not_called()

    def test_no_read_after_cancel_while_waiting_for_foreground(self):
        self.active.side_effect = [True, False]
        with self.assertRaises(InterruptedError):
            self.run_action('switch', 'Target', self.target)
        self.access.snapshot.assert_not_called()

    def test_switch_rechecks_identity_and_title(self):
        self.gui.GetWindowText.side_effect = ['Source', 'Replaced']
        with self.assertRaises(Changed):
            self.run_action('switch', 'Target', self.target)
        self.access.snapshot.assert_not_called()

    def test_minimize_keeps_os_successor_opaque(self):
        self.user.GetForegroundWindow.side_effect = lambda: (
            self.target.hwnd if self.user.ShowWindowAsync.called else self.source.hwnd)
        self.gui.IsIconic.side_effect = lambda h: self.user.ShowWindowAsync.called
        result = self.run_action('minimize',window=self.source)
        self.assertEqual(self.target, result.scene.window)
        self.assertFalse(result.scene.items or result.scene.title)
        self.access.snapshot.assert_not_called()

    def test_only_the_requested_window_can_change_size(self):
        for op in ('minimize','maximize','restore'):
            for win in (None,self.target):
                with self.assertRaises(Changed):
                    self.run_action(op,window=win)
        self.user.ShowWindowAsync.assert_not_called()

    def test_already_sized_or_racing_window_never_sends(self):
        self.user.GetForegroundWindow.return_value = self.source.hwnd
        for op in ('maximize','restore'):
            target = op == 'maximize'
            for values in ([target],[not target,target]):
                self.user.IsZoomed.side_effect = values
                with self.assertRaises(Refused):
                    self.run_action(op,window=self.source)
        self.user.ShowWindowAsync.assert_not_called()

    def test_failed_async_handoff_never_claims_a_transition(self):
        self.user.GetForegroundWindow.return_value = self.source.hwnd
        self.user.ShowWindowAsync.return_value = 0
        for op in ('maximize','restore','minimize'):
            self.user.IsZoomed.return_value = op == 'restore'
            with self.assertRaises(Refused):
                self.run_action(op,window=self.source)
        self.assertEqual(self.user.ShowWindowAsync.call_count,3)
        self.access.snapshot.assert_not_called()

    def test_size_must_hold_across_fresh_observation(self):
        self.user.GetForegroundWindow.return_value = self.source.hwnd
        self.access.snapshot.side_effect = lambda win: Scene(win, 'Source', (), self.now)
        for op in ('maximize','restore'):
            target = op == 'maximize'
            for final in (target,not target):
                self.user.IsZoomed.side_effect = [not target,not target,target,final]
                if final == target:
                    self.assertTrue(self.run_action(op,window=self.source).changed)
                else:
                    with self.assertRaises(Changed):
                        self.run_action(op,window=self.source)

    def test_settings_foreground_without_page_evidence_is_unverified(self):
        self.candidates.return_value = {self.target}
        self.index.return_value = ({'sound': {'SettingsPageAudio'}}, {})
        self.markers.return_value = [('SomeSoundLink', U.UIA_HyperlinkControlTypeId, False)]
        result = self.run_action('launch', 'Settings / sound')
        self.assertFalse(result.verified)

    def test_settings_confirmation_needs_unique_resources_on_the_right_page(self):
        page = {'SettingsPageAudio'}
        self.index.return_value = ({'sound': page, 'apps-volume': page},
                                   {'Control1': page, 'Control2': page})
        link = ('SettingsPageAudio', U.UIA_HyperlinkControlTypeId, False)
        slider = ('Control1', U.UIA_SliderControlTypeId, False)
        check = ('Control2', U.UIA_CheckBoxControlTypeId, False)
        self.assertFalse(bridge.page_matches('sound', [link, slider, slider]))
        self.assertTrue(bridge.page_matches('sound', [slider, check]))
        self.assertFalse(bridge.page_matches('apps-volume', [slider, check]))
        self.assertFalse(bridge.page_matches('missing', [slider, check]))


class Identities(unittest.TestCase):
    def test_activation_is_bound_to_static_application_and_returned_pid(self):
        with patch.object(bridge, 'CoCreateInstance') as manager:
            activate = manager.return_value.ActivateApplication
            activate.return_value = 42
            self.assertEqual(bridge.launch('Paint', lambda: None), 42)
            activate.assert_called_once_with('Microsoft.Paint_8wekyb3d8bbwe!App', None, 0)

    def test_foreign_image_or_package_cannot_pass_by_basename(self):
        with patch.object(bridge.psutil, 'Process') as proc, patch.object(bridge, 'package') as package:
            proc.return_value.exe.return_value = str(Path('X:/Elsewhere/SystemSettings.exe'))
            self.assertFalse(bridge.identity(10, 'systemsettings.exe'))
            proc.return_value.exe.return_value = str(Path('X:/Elsewhere/Time.exe'))
            package.return_value = 'OtherPackage'
            self.assertFalse(bridge.identity(10, 'time.exe'))
            package.return_value = bridge.FAMILIES['time.exe']
            self.assertTrue(bridge.identity(10, 'time.exe'))

    def test_packaged_frame_must_contain_the_activated_child(self):
        frame = Window(1, 300, 'applicationframehost.exe', 'ApplicationFrameWindow')
        with (patch.object(bridge, 'identity', return_value=True),
              patch.object(bridge, 'owner', return_value=400),
              patch.object(bridge, 'win32gui') as gui):
            gui.EnumChildWindows.side_effect = lambda h, callback, data: callback(2, data)
            self.assertFalse(bridge.hosts(frame, 'calculatorapp.exe', 555))
            self.assertTrue(bridge.hosts(frame, 'calculatorapp.exe', 400))


if __name__ == '__main__':
    unittest.main()
