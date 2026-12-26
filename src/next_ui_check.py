"""Synthetic gesture and hidden Qt checks. No system input, speech or actions."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PySide6.QtCore import QAbstractNativeEventFilter, Qt
from PySide6.QtWidgets import QApplication, QPushButton

from next_keys import F8, Choices, Gestures
from next_ui import Panel, Settings


class NoInput(QAbstractNativeEventFilter):
    def __init__(self, *args):
        super().__init__()

    def nativeEventFilter(self, kind, message):
        return False, 0


class GestureTest(unittest.TestCase):
    def test_modes(self):
        for mode, ms, closes in (('tap', 900, False), ('hold', 1, True),
                                 ('both', 349, False), ('both', 350, True)):
            keys, prefs = Gestures(), Choices(activation=mode)
            self.assertEqual(keys.feed(prefs, F8, True, -5, True), 'start')
            self.assertIsNone(keys.feed(prefs, F8, True, -1, True))
            self.assertEqual(keys.feed(prefs, F8, False, ms - 5, True), 'release' if closes else None)
            self.assertEqual(keys.listening, not closes)
            if not closes:
                self.assertEqual(keys.feed(prefs, F8, True, 999, True), 'release')
                self.assertIsNone(keys.feed(prefs, F8, False, 1500, True))

    def test_one_owner(self):
        keys, prefs = Gestures(), Choices(((F8, 0), (120, 0), (120, 6)))
        def feed(code, down, ms):
            return keys.feed(prefs, code, down, ms, True)
        self.assertEqual(feed(F8, True, 0), 'start')
        self.assertIsNone(feed(120, True, 100))
        self.assertIsNone(feed(F8, False, 200))
        self.assertIsNone(feed(120, True, 300))
        self.assertIsNone(feed(120, False, 400))
        self.assertIsNone(feed(17, True, 500))
        self.assertIsNone(feed(16, True, 510))
        self.assertEqual(feed(120, True, 520), 'release')

    def test_preferences(self):
        for shortcuts in ((), ((134, 0),), ((F8, 0), (F8, 0)), ((F8, 8),), ((F8, True),), ((27, 0),)):
            self.assertRaises(ValueError, Choices, shortcuts)
        self.assertRaises(ValueError, Choices, activation='other')
        self.assertRaises(ValueError, Choices, position='cursor')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'next.json'
            prefs = Choices(((F8, 0), (120, 6)), 'tap', 'top')
            prefs.save(path)
            self.assertEqual(Choices.load(path), prefs)


class SurfaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        for name, substitute in (('Input', NoInput), ('QSystemTrayIcon.show', Mock()),
                                 ('Panel.show', Mock()), ('Choices.load', Mock(return_value=Choices())),
                                 ('Choices.save', Mock())):
            self.enterContext(patch('next_ui.' + name, substitute))
        self.clock = self.enterContext(patch('next_ui.user.GetMessageTime', return_value=0))
        self.pressed = self.enterContext(patch('next_ui.user.GetAsyncKeyState', return_value=0x8000))
        self.actions = []
        self.focus = True
        self.panel = Panel(lambda: self.actions.append('start') or True, lambda: self.actions.append('release'),
                           lambda: self.actions.append('cancel'), self.app.quit, lambda: self.focus)
        self.addCleanup(self.app.removeNativeEventFilter, self.panel.raw)
        self.addCleanup(self.panel.deleteLater)

    def test_interruption(self):
        p = self.panel
        p.key(F8, True)
        p.ready()
        p.key(F8, True)
        p.key(F8, False)
        self.assertEqual(self.actions, [])
        for other in (0, 27, 65):
            p.key(F8, True)
            p.key(other, True)
            p.key(F8, True)
            p.key(F8, False)
        self.assertEqual(self.actions, ['start', 'cancel'] * 3)
        p.key(F8, True)
        self.focus = False
        p.check()
        p.key(F8, False)
        p.key(F8, True)
        p.key(F8, False)
        self.focus = True
        p.key(F8, True)
        self.pressed.return_value = 0
        p.check()
        self.assertEqual(self.actions, ['start', 'cancel'] * 5)

    def test_restart_and_overlay(self):
        p = self.panel
        p.ready()
        p.key(F8, True)
        p.update_status('listen', 'Листай вниз', .7)
        self.assertTrue(p.windowFlags() & Qt.WindowDoesNotAcceptFocus)
        self.assertTrue(p.windowFlags() & Qt.WindowTransparentForInput)
        self.assertTrue(p.testAttribute(Qt.WA_ShowWithoutActivating))
        self.assertFalse(p.grab().isNull())
        self.clock.return_value = 400
        p.key(F8, False)
        self.assertFalse(p.animate.isActive())
        p.key(F8, True)
        self.assertEqual(self.actions, ['start', 'release', 'cancel', 'start'])
        p.interrupt()
        self.assertFalse(p.words)
        self.assertFalse(p.previous)
        p.update_status('error', 'Остановлено', 0)
        p.clear()
        p.update_status('error', 'Остановлено', 0)
        self.assertEqual(p.phase, 'idle')
        dialog = Settings(p)
        self.addCleanup(dialog.deleteLater)
        buttons = {b.text(): b for b in dialog.findChildren(QPushButton)}
        buttons['Верхний край'].click()
        buttons['Удержание'].click()
        self.assertEqual(p.prefs, Choices(position='top', activation='hold'))
        self.assertEqual(p.body.top(), 0)
        self.assertFalse(dialog.grab().isNull())
        self.assertFalse(p.grab().isNull())
        self.assertEqual(self.actions[-1], 'cancel')


if __name__ == '__main__':
    unittest.main()
