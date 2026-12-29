"""Foreground revocation at provider boundaries, without a desktop or a model."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from desk_access import Access, Changed, FocusLost, Item, Scene, Window
from desk_actions import Action, execute
import desk_windows


SOURCE = Window(3, 5, 'fixture.exe', 'Fixture')
TAB = Item((1,), 'TabItem', 'A', (0, 0, 40, 20), True, True,
           frozenset({'SelectionItem'}), selected=True)
TARGET = replace(TAB, uid=(2,), name='B', box=(42, 0, 82, 20), selected=False)
VIEW = Scene(SOURCE, 'Source', (TAB, TARGET), 0.)


class FocusChecks(unittest.TestCase):
    def test_loss_during_snapshot_stops_before_reading_names(self):
        access = Access.__new__(Access)
        access.refs, access.api, access.password = {}, Mock(), object()
        root = access.api.ElementFromHandle.return_value
        root.CurrentIsPassword = False
        root.FindFirst.return_value = None
        with patch.object(Window, 'valid', side_effect=[True, False, True]):
            with self.assertRaises(FocusLost) as lost:
                access.snapshot(SOURCE)
            self.assertTrue(SOURCE.valid())
        self.assertEqual(str(lost.exception), str(Changed()))
        root.FindAllBuildCache.assert_not_called()

    def test_loss_before_evidence_or_review(self):
        access = Access.__new__(Access)
        document = replace(TAB, role='Document', box=(0, 40, 200, 200))
        item = replace(TARGET, role='Button', box=(5, 50, 90, 80), ops=frozenset({'Invoke'}))
        browser = replace(SOURCE, app='chrome.exe', kind='Chrome_WidgetWin_1')
        with patch.object(Window, 'valid', return_value=False):
            for win in (SOURCE, browser):
                access._latest = Scene(win, 'Source', (document, item), 0.)
                with self.assertRaises(FocusLost):
                    access.require_document(access._latest, item)
                with self.assertRaises(FocusLost):
                    access.require_invoke(win, item)

    def test_one_failed_sample_revokes_even_if_the_next_one_would_pass(self):
        for stage in ('issued', 'revalidated', 'sent'):
            with self.subTest(stage=stage), patch.object(Window, 'valid', return_value=True) as valid:
                access = Mock()
                access.snapshot.return_value = VIEW
                select = access.pattern.return_value.Select
                def lose_once(*args):
                    valid.side_effect = [False, True]
                if stage == 'revalidated':
                    access.revalidate.side_effect = lose_once
                if stage == 'sent':
                    select.side_effect = lose_once
                with self.assertRaises(FocusLost):
                    execute(access, VIEW, Action('tab', TARGET), lambda: True, lambda: True,
                            issued=lose_once if stage == 'issued' else None)
                self.assertTrue(SOURCE.valid())
                self.assertEqual(select.call_count, int(stage == 'sent'))
                # Only a successful preflight can reach the second strip
                # check. Losing focus during Select precludes a third read.
                self.assertEqual(access.snapshot.call_count, 2 if stage == 'sent' else 1)

    def test_label_change_is_not_focus_loss(self):
        access = Mock()
        access.snapshot.return_value = replace(VIEW, items=(TAB, replace(TARGET, name='C')))
        with patch.object(Window, 'valid', return_value=True), self.assertRaises(Changed) as changed:
            execute(access, VIEW, Action('tab', TARGET), lambda: True, lambda: True)
        self.assertNotIsInstance(changed.exception, FocusLost)
        access.pattern.assert_not_called()

    def test_planned_switch_accepts_only_the_expected_destination(self):
        dest = Window(9, 8, 'fixture.exe', 'Fixture')
        access = Mock()
        access.snapshot.return_value = Scene(dest, 'Target', (), 1.)
        with (patch.object(desk_windows, 'user') as user,
              patch.object(desk_windows, 'win32api') as api,
              patch.object(desk_windows, 'win32gui') as gui,
              patch.object(desk_windows, 'sleep'),
              patch.object(desk_windows, 'inventory', return_value=[(dest, 'Target')]),
              patch.object(Window, 'identify', return_value=dest),
              patch.object(Window, 'valid', lambda win: win == (dest if user.SetForegroundWindow.called else SOURCE))):
            user.GetForegroundWindow.return_value = dest.hwnd
            api.MonitorFromWindow.return_value = 7
            api.GetMonitorInfo.return_value = {'Device':'fixture', 'Monitor':(0,0,500,500), 'Work':(0,0,500,450)}
            gui.GetWindowPlacement.return_value = 0,1,(0,0),(0,0),(10,10,150,350)
            user.GetDpiForWindow.return_value = 96
            user.IsZoomed.return_value = False
            gui.IsIconic.return_value = False
            gui.GetWindowText.side_effect = {SOURCE.hwnd: VIEW.title, dest.hwnd: 'Target'}.__getitem__
            result = execute(access, VIEW, Action('switch', window=dest, value='Target'),
                             lambda: True, lambda: True)
            user.SetForegroundWindow.assert_called_once()
            access.snapshot.assert_called_once_with(dest)
            self.assertEqual(result.scene.window, dest)


if __name__ == '__main__':
    unittest.main()
