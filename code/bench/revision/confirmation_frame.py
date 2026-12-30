"""Doubles only. Use Qt value types without creating an application or a widget."""
import unittest
from unittest.mock import Mock, patch

from PySide6.QtCore import QRect
from PySide6.QtGui import QRegion
from PySide6.QtWidgets import QLabel

import desk_surface as surface
from desk_keys import LEFT_DOWN, LEFT_UP


SOURCE, CARD, SIDE = 31, 82, 9


class Card:
    native = True
    gate = None
    until = float('inf')
    fits = surface.Confirmation.fits
    event_part = surface.Confirmation.event_part
    resolve = surface.Confirmation.resolve
    check_frame = surface.Confirmation.check_frame

    def __init__(self, screen):
        self.display = surface._prompt_display()
        self.replies = []
        self.callback = self.replies.append
        self.ticks = Mock(return_value=1000)
        self.timer, self.watch = Mock(), Mock()
        self.layout, self.hide, self.deleteLater = Mock(), Mock(), Mock()
        self.isVisible = Mock(return_value=True)
        self.winId = Mock(return_value=CARD)
        self.windowHandle = Mock()
        self.windowHandle().screen.return_value = screen
        self.windowHandle().isExposed.return_value = True
        self.devicePixelRatioF = Mock(return_value=1.5)
        self.geometry = Mock(return_value=QRect(-1500, 400, 432, 210))
        self.rect = Mock(return_value=QRect(0, 0, 432, 210))
        self.visibleRegion = Mock(return_value=QRegion(self.rect()))
        self.labels = tuple((self.label(text, y), text) for y, text in
                            ((32, 'Imperio / app.exe'), (66, 'Confirm this\nwindow')))
        self.findChildren = Mock(return_value=[label for label, _ in self.labels])

    def label(self, text, y):
        label = Mock(spec=QLabel)
        box = QRect(37, y, 358, 20 * (text.count('\n') + 1))
        label.geometry.return_value = box
        label.rect.return_value = QRect(0, 0, box.width(), box.height())
        label.visibleRegion.return_value = QRegion(label.rect())
        label.isVisible.return_value = True
        label.text.return_value = text
        label.sizeHint.return_value = box.size()
        label.window.return_value = self
        label.devicePixelRatioF.return_value = 1.5
        label.width.return_value = box.width()
        label.height.return_value = box.height()
        label.frame = lambda: surface._PromptText.frame(label)
        label.painted = label.frame()
        return label

    def press(self, stamp=1020):
        self.ticks.return_value = 1030
        self.event_part(LEFT_DOWN, stamp=stamp, device=4)

    def release(self):
        self.ticks.return_value = 1060
        self.event_part(LEFT_UP, stamp=1050, device=4)


class ConfirmationFrame(unittest.TestCase):
    def setUp(self):
        self.api = self.enterContext(patch.object(surface, 'win32api'))
        self.gui = self.enterContext(patch.object(surface, 'win32gui'))
        self.user = self.enterContext(patch.object(surface, 'user'))
        self.app = self.enterContext(patch.object(surface, 'QApplication')).instance()
        self.api.error = self.gui.error = OSError
        self.user.GetForegroundWindow.return_value = SOURCE
        self.monitors = {SOURCE: SIDE, CARD: SIDE}
        self.api.MonitorFromWindow.side_effect = lambda hwnd, flags: self.monitors[hwnd] if flags == 0 else None
        self.api.GetMonitorInfo.return_value = {
            'Device': 'Side', 'Monitor': (-1920, 0, 0, 1080), 'Work': (-1920, 0, 0, 1050)}
        self.screen = Mock()
        self.screen.name.return_value = 'Side'
        self.screen.availableGeometry.return_value = QRect(-1920, 0, 1280, 700)
        self.screen.devicePixelRatio.return_value = 1.5
        self.app.screens.return_value = [self.screen]
        self.gui.GetWindowRect.return_value = (-1290, 600, -642, 915)
        self.gui.IsWindowVisible.return_value = True
        self.gui.IsIconic.return_value = self.gui.IsChild.return_value = False
        self.gui.ClientToScreen.side_effect = lambda hwnd, p: (-1290+p[0], 600+p[1])
        self.gui.WindowFromPoint.return_value = CARD
        self.card = Card(self.screen)

    def test_confirm_on_scaled_negative_monitor_only_after_both_labels_are_painted(self):
        card = self.card
        label = card.labels[1][0]
        label.painted = None
        card.check_frame()
        self.assertIsNone(card.gate)
        label.painted = label.frame()
        self.gui.WindowFromPoint.reset_mock()
        card.check_frame()
        self.assertIsNotNone(card.gate)
        self.assertEqual(self.gui.WindowFromPoint.call_count, 9)
        card.press()
        card.event_part('clicked')
        self.assertEqual(card.replies, [])
        card.release()
        self.assertEqual(card.replies, [True])
        self.app.primaryScreen.assert_not_called()

    def test_no_fallback_when_source_monitor_is_missing_ambiguous_or_unavailable(self):
        for screens in ([], [self.screen, self.screen]):
            self.app.screens.return_value = screens
            self.assertIsNone(surface._prompt_display())
            self.assertFalse(self.card.fits())
        self.app.screens.return_value = [self.screen]
        self.api.GetMonitorInfo.side_effect = OSError
        self.assertIsNone(surface._prompt_display())
        self.api.GetMonitorInfo.side_effect = None
        self.monitors[SOURCE] = None
        self.assertIsNone(surface._prompt_display())
        self.app.primaryScreen.assert_not_called()

    def test_other_foreground_on_same_monitor_is_not_the_source(self):
        self.monitors[77] = SIDE
        self.user.GetForegroundWindow.return_value = 77
        self.assertFalse(self.card.fits())

    def test_both_qt_and_native_monitor_must_match(self):
        self.monitors[CARD] = 15
        self.assertFalse(surface._exposed(self.card))
        self.monitors[CARD] = SIDE
        self.card.windowHandle().screen.return_value = Mock()
        self.assertFalse(surface._exposed(self.card))

    def test_early_and_queued_clicks_do_not_confer_approval(self):
        for stamp in (None, 995, 1000):
            card = Card(self.screen)
            if stamp is not None:
                card.check_frame()
            card.press(stamp)
            self.assertEqual(card.replies, [False])
            card.check_frame()
            card.resolve(True)
            self.assertEqual(card.replies, [False])

    def test_occluded_description_invalidates_a_press_even_if_button_is_visible(self):
        card = self.card
        card.check_frame()
        card.press()
        self.gui.WindowFromPoint.side_effect = lambda point: 42 if point[1] > 730 else CARD
        card.release()
        self.assertEqual(card.replies, [False])

    def test_exposure_loss_before_qt_click_is_final(self):
        card = self.card
        card.check_frame()
        card.press()
        card.release()
        card.windowHandle().isExposed.return_value = False
        card.event_part('clicked')
        self.assertEqual(card.replies, [False])

    def test_clipping_unpainted_layout_and_changed_caption_are_rejected(self):
        label = self.card.labels[0][0]
        cases = ((label.visibleRegion, QRegion(QRect(0, 0, 15, 15))),
                 (label.geometry, QRect(40, 35, 358, 20)), (label.text, 'Replaced'),
                 (self.card.visibleRegion, QRegion()), (self.gui.IsWindowVisible, False),
                 (self.gui.GetWindowRect, (-1290, 840, -642, 1155)),
                 (self.card.devicePixelRatioF, 2.), (self.gui.IsIconic, True))
        for method, changed in cases:
            with self.subTest(method=method):
                old = method.return_value
                try:
                    method.return_value = changed
                    self.assertFalse(surface._exposed(self.card))
                finally:
                    method.return_value = old
        self.assertTrue(surface._exposed(self.card))

    def test_poll_retires_armed_consent_on_work_area_change(self):
        self.card.check_frame()
        self.api.GetMonitorInfo.return_value['Work'] = (-1920, 0, 0, 870)
        self.card.check_frame()
        self.assertEqual(self.card.replies, [False])

    def test_visible_frame_alone_never_confers_consent(self):
        self.card.check_frame()
        self.card.resolve(True)
        self.assertEqual(self.card.replies, [False])


if __name__ == '__main__':
    unittest.main()
