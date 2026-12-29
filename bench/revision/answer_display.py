"""Inert native answer placement checks. No widgets, devices or event subscriptions."""
import os
from pathlib import Path
import sys
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PySide6.QtCore import QRect, QRectF
from PySide6.QtGui import QRegion

import desk_surface as surface
import desk_ui as ui


with patch.dict(os.environ), patch.dict(sys.modules, {
        name: Mock() for name in ('comtypes', 'desk_audio', 'desk_resident', 'desk_session')}):
    import imperio_desktop as desktop

SOURCE, PANEL, MONITOR = 60, 74, 3


class AnswerDisplay(unittest.TestCase):
    def setUp(self):
        root = Path(sys.executable).resolve().parents[2] / 'src'
        for module in (desktop, surface, ui):
            self.assertEqual(Path(module.__file__).resolve(), root / (module.__name__ + '.py'))
        self.api = self.enterContext(patch.object(surface, 'win32api'))
        self.gui = self.enterContext(patch.object(surface, 'win32gui'))
        self.user = self.enterContext(patch.object(surface, 'user'))
        self.app = self.enterContext(patch.object(surface, 'QApplication')).instance()
        self.events = self.enterContext(patch.object(ui, '_events'))
        self.events.SetWinEventHook.side_effect = iter(range(1, 100))
        self.enterContext(patch.dict(sys.modules, {
            'desk_access': SimpleNamespace(clean=str.strip), 'win32gui': self.gui}))
        self.enterContext(patch.object(surface, 'active_area', side_effect=AssertionError))
        self.enterContext(patch.object(surface, 'QPainter'))
        self.draw = self.enterContext(patch.object(surface, 'bubble'))
        self.enterContext(patch.object(surface, 'wrap', side_effect=lambda text, *_: text))
        self.api.error = self.gui.error = OSError
        self.user.GetForegroundWindow.return_value = SOURCE
        self.monitors = {SOURCE: MONITOR, PANEL: MONITOR}
        self.api.MonitorFromWindow.side_effect = lambda h, mode: self.monitors[h] if mode == 0 else None
        self.api.GetMonitorInfo.return_value = {
            'Device': 'Side', 'Monitor': (-1920, 0, 0, 1080), 'Work': (-1920, 0, 0, 1050)}
        self.screen = self.new_screen()
        self.app.screens.return_value = [self.screen]
        self.gui.GetWindowText.return_value = 'Source'
        self.gui.IsWindowVisible.return_value = True
        self.gui.IsIconic.return_value = False
        self.source = SimpleNamespace(hwnd=SOURCE, pid=11, valid=lambda: True)

    @staticmethod
    def new_screen():
        screen = Mock()
        screen.name.return_value = 'Side'
        screen.availableGeometry.return_value = QRect(-1920, 0, 1280, 700)
        screen.devicePixelRatio.return_value = 1.5
        return screen

    def arm(self):
        guard = ui.AnswerScope(self.source, 'Source')
        self.addCleanup(guard.close)
        return guard

    def present(self, position='top'):
        scope = self.arm()
        self.assertTrue(scope())
        panel = Mock(spec=ui.Panel)
        panel.native, panel.lock_sink = True, PANEL
        panel.prefs = SimpleNamespace(position=position)
        panel.scope = panel.prompt = None
        panel.busy = panel.closing = panel.closing_app = False
        panel.in_scope = ui.Panel.in_scope
        panel.expire, panel.animate = Mock(), Mock()
        panel.isVisible.return_value = True
        panel.top, panel.extra = False, 0
        panel.words = 'Waiting'
        panel.move.side_effect = lambda *_: self.assertEqual(panel.words, 'Waiting')
        panel.width.return_value, panel.height.return_value = 574, 88
        panel.fontMetrics().height.return_value = 18
        panel.fontMetrics().boundingRect.return_value = QRect(0, 0, 100, 18)
        panel.winId.return_value = PANEL
        panel.devicePixelRatioF.return_value = 1.5
        panel.windowHandle().screen.return_value = self.screen
        panel.windowHandle().isExposed.return_value = True
        panel.rect.return_value = QRect(0, 0, 574, 88)
        panel.visibleRegion.return_value = QRegion(panel.rect())
        y = 0 if position == 'top' else 608
        panel.geometry.return_value = QRect(-1567, y, 574, 88)
        self.gui.GetWindowRect.return_value = (-1390, int(y*1.5), -529, int(y*1.5)+132)
        ui.Panel.present(panel, 'done', 'Fact', timeout=5000, scope=scope)
        panel.move.assert_called_once_with(-1567, y)
        self.assertIs(scope.overlay, panel)
        self.assertIs(panel.scope, scope)
        self.assertEqual(panel.words, 'Fact')
        self.assertTrue(scope())
        panel.alpha, panel.amplitude = 1., 0.
        panel.span, panel.growth = panel.target_span, panel.extra
        panel.body = QRectF(201, 0 if panel.top else 18, 168, 42)
        return panel

    def paint(self, panel):
        self.draw.reset_mock()
        surface.Overlay.paintEvent(panel, SimpleNamespace(region=panel.visibleRegion))

    def state(self, panel):
        return ui.Panel.answer_state(panel, panel.scope, panel.presentation)

    def test_complete_frame_on_scaled_secondary_display_in_both_positions(self):
        for position in ('top', 'capsule'):
            with self.subTest(position=position):
                panel = self.present(position)
                self.assertEqual(self.state(panel), 'pending')
                self.paint(panel)
                self.draw.assert_called_once()
                self.assertEqual(self.state(panel), 'shown')
                panel.scope.close()
                self.assertIsNone(panel.scope.overlay)
        self.app.primaryScreen.assert_not_called()

    def test_no_subscription_for_unknown_or_ambiguous_source(self):
        for screens in ([], [self.screen, self.new_screen()]):
            self.app.screens.return_value = screens
            self.assertFalse(self.arm()())
        self.app.screens.return_value = [self.screen]
        self.monitors[SOURCE] = None
        self.assertFalse(self.arm()())
        self.monitors[41] = MONITOR
        self.user.GetForegroundWindow.return_value = 41
        self.assertFalse(self.arm()())
        self.events.SetWinEventHook.assert_not_called()
        self.app.primaryScreen.assert_not_called()

    def test_replaced_screen_with_identical_name_and_coordinates_invalidates_before_handoff(self):
        scope = self.arm()
        self.assertTrue(scope())
        self.app.screens.return_value = [self.new_screen()]
        self.assertFalse(scope())
        self.app.screens.return_value = [self.screen]
        self.assertFalse(scope())

    def test_wrong_output_does_not_draw_even_partial_text_or_recover(self):
        for alpha in (.3, 1.):
            panel = self.present()
            panel.alpha = alpha
            self.monitors[PANEL] = 4
            self.paint(panel)
            self.draw.assert_not_called()
            self.assertFalse(panel.fully_painted)
            self.monitors[PANEL] = MONITOR
            self.paint(panel)
            self.draw.assert_not_called()
            self.assertEqual(self.state(panel), 'failed')

    def test_monitor_changed_between_paint_and_receipt_blocks_memory(self):
        panel = self.present()
        self.paint(panel)
        self.assertTrue(panel.fully_painted)
        self.monitors[SOURCE] = 5
        host = SimpleNamespace(panel=panel, memory=None, delivery='pending',
                               pending_display=(panel.scope, panel.presentation, object()))
        panel.answer_state.side_effect = lambda scope, token: ui.Panel.answer_state(panel, scope, token)
        desktop.Host._check_display(host)
        self.assertEqual(host.delivery, 'failed')
        self.assertIsNone(host.memory)
        panel.clear.assert_called_once()

    def test_recreated_panel_has_no_session_notification_registration(self):
        panel = self.present()
        self.monitors[16] = MONITOR
        panel.winId.return_value = 16
        self.paint(panel)
        self.draw.assert_not_called()
        self.assertEqual(self.state(panel), 'failed')

    def test_loss_while_reading_never_releases_the_next_operation(self):
        panel = self.present('capsule')
        panel.busy = True
        self.paint(panel)
        transfer = SimpleNamespace(answer=object(), read=Event(), verified=Event(), hidden=Event(), until=None)
        host = SimpleNamespace(panel=panel, armed=(transfer.answer, panel.scope))
        session = Mock(answer=transfer.answer, detail='Fact')
        panel.reading_ms.return_value = 5000
        desktop.Host._read_in_place(host, session, transfer)
        self.assertIsNotNone(transfer.until)
        transfer.until = 0.
        transfer.verified.set()
        self.api.GetMonitorInfo.return_value['Work'] = (-1920, 0, 0, 900)
        desktop.Host._read_in_place(host, session, transfer)
        self.assertFalse(transfer.read.is_set() or transfer.hidden.is_set())
        session.cancel.assert_called_once()
        panel.clear.assert_called_once()

    def test_unknown_output_geometry_and_native_failures_are_terminal(self):
        for kind in ('screen', 'scale', 'qt', 'native', 'iconic', 'hidden', 'fault'):
            with self.subTest(kind=kind):
                panel = self.present()
                self.paint(panel)
                self.assertEqual(self.state(panel), 'shown')
                method, value = {
                    'screen': (panel.windowHandle().screen, self.new_screen()),
                    'scale': (panel.devicePixelRatioF, 1.25),
                    'qt': (panel.geometry, QRect(-1567, -1, 574, 88)),
                    'native': (self.gui.GetWindowRect, (-1390, -1, -529, 131)),
                    'iconic': (self.gui.IsIconic, True),
                    'hidden': (self.gui.IsWindowVisible, False),
                    'fault': (self.api.GetMonitorInfo, OSError),
                }[kind]
                old = method.return_value
                try:
                    if kind == 'fault':
                        method.side_effect = value
                    else:
                        method.return_value = value
                    self.assertEqual(self.state(panel), 'failed')
                finally:
                    method.side_effect, method.return_value = None, old
                self.assertFalse(panel.scope())


if __name__ == '__main__':
    unittest.main()
