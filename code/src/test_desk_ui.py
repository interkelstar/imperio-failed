"""Synthetic input and offscreen rendering. No microphone, app launch or real shortcuts."""
import ctypes
from ctypes import wintypes
from dataclasses import asdict, replace
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6.QtCore import QEventLoop, QRect, Qt, QTimer
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication, QLabel, QPushButton

import desk_preferences
from desk_preferences import Choices
from desk_keys import COPILOT, ESC, F8, INPUT_TAG, LEFT_DOWN, LEFT_UP, ClickGate, Gestures, Input, Probe
from desk_surface import plain, wrap
from desk_surface_settings import ShortcutEditor
from desk_ui import Panel


class PreferenceTests(unittest.TestCase):
    def test_missing_and_unreadable_profiles_are_distinct(self):
        with TemporaryDirectory() as root:
            path = Path(root) / 'settings.json'
            self.assertEqual(Choices.load(path), Choices())
            self.assertRaises(FileNotFoundError, Choices.load, path, required=True)
            with patch.object(Path, 'exists', return_value=False), \
                    patch.object(Path, 'read_text', side_effect=PermissionError):
                self.assertRaises(PermissionError, Choices.load, path)

    def test_roundtrip(self):
        with TemporaryDirectory() as root:
            path = Path(root) / 'private' / 'settings.json'
            prefs = Choices(((F8, 0), (120, 6), (COPILOT, 12)), 'tap', 'top', 'Устройство 2',
                            warm=False, standby=900, backend='vulkan')
            self.assertEqual(Choices.load(path), Choices())
            with patch.object(desk_preferences, 'sign_in') as register:
                prefs.save(path, previous=Choices())
                register.assert_not_called()
            self.assertEqual(Choices.load(path), prefs)
            path.write_text('{"shortcuts": []}', encoding='utf-8')
            self.assertRaises(ValueError, Choices.load, path)

    def test_upgrade_device_choice_preserves_old_settings_and_disk(self):
        old = Choices(((F8, 0), (COPILOT, 12)), 'hold', 'top', 'Тест', False, 90, True)
        previous = asdict(old)
        del previous['backend']
        with TemporaryDirectory() as root:
            path = Path(root) / 'settings.json'
            original = json.dumps(previous, ensure_ascii=False)
            path.write_text(original, encoding='utf-8')
            self.assertEqual(Choices.load(path), old)
            self.assertEqual(path.read_text(encoding='utf-8'), original)
            with patch.object(desk_preferences, 'sign_in') as register:
                replace(old, backend='cpu').save(path, previous=old)
                register.assert_not_called()
            self.assertEqual(Choices.load(path), replace(old, backend='cpu'))
            for invalid in (dict(previous, unknown=True), dict(previous, backend=None),
                            {k: v for k, v in previous.items() if k != 'standby'}):
                path.write_text(json.dumps(invalid), encoding='utf-8')
                self.assertRaises(ValueError, Choices.load, path)

    def test_invalid_values_rejected(self):
        for shortcuts in ((), ((ESC, 0),), ((65, 0),), ((F8, True),), ((F8, 8),), ((123, 0),),
                          ((F8, 0), (F8, 0)), ((COPILOT, 0), (COPILOT, 12))):
            self.assertRaises(ValueError, Choices, shortcuts)
        for fields in (dict(mic=None), dict(mic='a\nb'), dict(activation='auto'),
                       dict(position='screen'), dict(warm=1), dict(standby=False), dict(autorun=0),
                       dict(backend='gpu'), dict(backend=False), dict(backend=[])):
            self.assertRaises(ValueError, Choices, **fields)

    def test_inert_windows_shortcut_roundtrip_outside_startup(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'Тест.lnk'
            exe = Path(folder) / 'Imperio.exe'
            exe.touch()
            store = Path(folder) / 'settings.json'
            off, on = Choices(), Choices(autorun=True)
            with (patch.object(desk_preferences, 'startup_link', return_value=path),
                  patch.object(desk_preferences, 'EXECUTABLE', exe)):
                self.assertFalse(desk_preferences.starts_at_sign_in())
                on.save(store, previous=off)
                self.assertTrue(desk_preferences.starts_at_sign_in())
                self.assertTrue(Choices.load(store).autorun)
                with patch.object(desk_preferences, 'BACKGROUND', '--unrelated'):
                    self.assertRaises(PermissionError, off.save, store, previous=on)
                    self.assertTrue(Choices.load(store).autorun)
                off.save(store, previous=on)
                self.assertFalse(path.exists())
                with patch.object(Path, 'replace', side_effect=PermissionError()):
                    self.assertRaises(PermissionError, on.save, store, previous=off)
                self.assertFalse(path.exists())
                self.assertFalse(Choices.load(store).autorun)


class GestureTests(unittest.TestCase):
    def test_explicit_tap_chord_is_independent_of_release_order(self):
        for key,mods,mask in ((F8,(17,),2),(71,(17,16),6)):
            for primary_first in (True,False):
                prefs = Choices(((key,mask),),'tap')
                g = Gestures()
                for mod in mods:
                    self.assertIsNone(g.feed(prefs,mod,True,0,True))
                self.assertEqual(g.feed(prefs,key,True,1,True),'start')
                if primary_first:
                    self.assertIsNone(g.feed(prefs,key,False,80,True))
                for mod in mods:
                    self.assertIsNone(g.feed(prefs,mod,False,90,True))
                if not primary_first:
                    self.assertEqual(g.owner[0],key)
                    self.assertIsNone(g.feed(prefs,key,True,100,True))
                    self.assertIsNone(g.feed(prefs,key,False,550,True))
                self.assertTrue(g.listening)
                self.assertIsNone(g.owner)
                for mod in mods:
                    self.assertIsNone(g.feed(prefs,mod,True,600,True))
                self.assertEqual(g.feed(prefs,key,True,650,True),'release')
                self.assertFalse(g.listening)

    def test_broken_hold_or_copilot_chord_can_never_start_a_latch(self):
        for key,mods,mask in ((F8,(17,),2),(COPILOT,(91,16),12)):
            for mode in ('hold','both') + (('tap',) if key==COPILOT else ()):
                for age in (20,349,350,380):
                    prefs = Choices(((key,mask),),mode)
                    g = Gestures()
                    for mod in mods:
                        self.assertIsNone(g.feed(prefs,mod,True,0,True))
                    self.assertEqual(g.feed(prefs,key,True,10,True),'start')
                    self.assertEqual(g.feed(prefs,mods[0],False,10+age,True),'release')
                    self.assertIsNone(g.feed(prefs,key,True,20+age,True))
                    self.assertIsNone(g.feed(prefs,key,False,30+age,True))
                    self.assertFalse(g.listening)

    def test_timing_rollover_and_autorepeat(self):
        for mode, ms, closes in (('tap', 800, False), ('hold', 1, True),
                                 ('both', 349, False), ('both', 350, True)):
            g, choices = Gestures(), Choices(activation=mode)
            self.assertEqual(g.feed(choices, F8, True, 0xfffffff1, True), 'start')
            self.assertIsNone(g.feed(choices, F8, True, 0xfffffff2, True))
            self.assertEqual(g.feed(choices, F8, False, ms-15, True), 'release' if closes else None)
            self.assertEqual(g.listening, not closes)
            if not closes:
                self.assertEqual(g.feed(choices, F8, True, 900, True), 'release')

    def test_mixed_chord_and_interruption(self):
        prefs = Choices(((F8, 0), (120, 6)))
        g = Gestures()
        def emit(key, down=True):
            return g.feed(prefs, key, down, 5, True)
        self.assertEqual(emit(F8), 'start')
        self.assertIsNone(emit(F8, False))
        emit(17)
        emit(16)
        self.assertEqual(emit(120), 'release')
        emit(120, False)
        self.assertEqual(emit(120), 'start')
        self.assertEqual(emit(16, False), 'release')
        self.assertFalse(g.listening)

    def test_copilot_probe_only_after_break(self):
        for mods, mask in (((), 0), ((91, 16), 12)):
            p = Probe()
            for key in (*mods, COPILOT, COPILOT):
                self.assertIsNone(p.feed(key, True))
            self.assertIsNone(p.feed(120, False))
            self.assertEqual(p.feed(COPILOT, False), (COPILOT, mask))
            keys = Gestures()
            choices = Choices(((COPILOT, mask),))
            for key in mods:
                self.assertIsNone(keys.feed(choices, key, True, 0, True))
            self.assertEqual(keys.feed(choices, COPILOT, True, 200, True), 'start')
            self.assertEqual(keys.feed(choices, COPILOT, False, 650, True), 'release')

    def test_native_packet_layout_and_power(self):
        key, mouse, reset = Mock(), Mock(), Mock()
        msg = wintypes.MSG()
        msg.message = 0xff
        raw = bytearray(48)
        def packet(_handle, _type, target, _size, _header):
            ctypes.memmove(target, bytes(raw), len(raw))
            return len(raw)
        with (patch.object(Input, '_register') as register,
              patch('desk_keys.user.GetRawInputData', side_effect=packet)):
            source = Input(0, key, mouse, reset)
            def pump():
                self.assertEqual(source.nativeEventFilter(None, ctypes.addressof(msg)), (False, 0))
            raw[0] = 1
            raw[30] = F8
            raw[36:40] = INPUT_TAG.to_bytes(4, 'little')
            pump()
            key.assert_not_called()
            raw[36:40] = bytes(4)
            pump()
            key.assert_called_once_with(F8, True)
            raw[26] = 1
            pump()
            key.assert_called_with(F8, False)
            raw[0] = 0
            raw[8] = 1
            raw[28] = 1
            pump()
            mouse.assert_called_once_with(LEFT_DOWN, 1)
            raw[8] = 0  # Precision touchpads may have a null device handle.
            pump()
            mouse.assert_called_with(LEFT_DOWN, 0)
            raw[28] = LEFT_UP
            pump()
            mouse.assert_called_with(LEFT_UP, 0)
            raw[44:] = INPUT_TAG.to_bytes(4, 'little')
            pump()
            self.assertEqual(mouse.call_count, 3)
            msg.message, msg.wParam = 0x218, 4
            pump()
            reset.assert_called_once()
            source.shutdown()
            register.assert_called_with(1, None)

    def test_one_click_rollover_and_both_delivery_orders(self):
        for click_first in (True, False):
            gate = ClickGate(0xffffff80)
            self.assertIsNone(gate.event(LEFT_DOWN, 0xffffff95, device=0, stamp=0xffffff90))
            up = lambda: gate.event(LEFT_UP, 40, device=0, stamp=30)
            click = lambda: gate.event('clicked', 40)
            self.assertIsNone(click() if click_first else up())
            self.assertTrue(up() if click_first else click())
            self.assertFalse(click())

    def test_reject_stale_duplicate_or_switched_device(self):
        self.assertFalse(ClickGate(50).event(LEFT_DOWN, 60, device=7, stamp=45))
        self.assertFalse(ClickGate(50).event(LEFT_DOWN, 550, device=7, stamp=100))
        for device, event, stamp in ((0, LEFT_UP, 110), (7, LEFT_DOWN, 110),
                                     (7, LEFT_UP, 2500), (7, LEFT_UP, 95)):
            gate = ClickGate(50)
            self.assertIsNone(gate.event(LEFT_DOWN, 100, device=7, stamp=100))
            self.assertFalse(gate.event(event, max(stamp, 110), device=device, stamp=stamp))
            self.assertFalse(gate.event('clicked', 120))
        gate = ClickGate(50)
        self.assertIsNone(gate.event(LEFT_DOWN, 100, device=7, stamp=100))
        self.assertIsNone(gate.event(LEFT_UP, 110, device=7, stamp=110))
        self.assertFalse(gate.event('clicked', 600))


def spin(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


class SurfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        if cls.app.platformName() != 'offscreen':
            raise RuntimeError('Expected an isolated offscreen process')
        for filename in ('segoeui.ttf', 'seguisb.ttf', 'segoeuib.ttf'):
            QFontDatabase.addApplicationFont(str(Path(os.environ['WINDIR']) / 'Fonts' / filename))
        cls.app.setFont(QFont('Segoe UI'))

    def setUp(self):
        self.events = []
        self.focus = True
        self.devices = [(0, 'Устройство 1', True), (1, 'Гарнитура', False)]
        self.saves = self.enterContext(patch.object(Choices, 'save'))
        self.reg = self.enterContext(patch.object(Input, '_register'))
        self.panel = Panel(lambda: self.events.append('start') or True,
                           lambda: self.events.append('release'), lambda: self.events.append('cancel'),
                           self.app.quit, lambda: self.focus, models=lambda load: self.events.append(load),
                           native=False, inputs=lambda refresh: self.devices)
        self.panel.ready()
        self.panel.model_state('ready', 'Локальная модель')

    def tearDown(self):
        self.panel.shutdown()
        self.panel.shutdown()
        self.panel.deleteLater()
        spin(1)
        self.saves.assert_not_called()
        self.reg.assert_not_called()

    def test_failed_profile_never_arms_defaults_or_overwrites_the_store(self):
        p = self.panel
        p.persist = True
        changes = []
        p.preferences = changes.append
        with TemporaryDirectory() as root, patch('desk_ui.starts_at_sign_in', return_value=False):
            store = Path(root) / 'settings.json'
            with patch('desk_ui.STORE', store):
                damaged = b'{"activation":'
                store.write_bytes(damaged)
                p._read_settings(initial=True, welcome=True)
                p.ready()
                self.assertTrue(p.warning)
                self.assertFalse(p.enabled or p.welcome)
                self.assertNotIn('F8', p.tray.toolTip())
                self.assertFalse(p.apply(Choices(autorun=True)))
                self.assertFalse(p.model_switchable())
                p.key(F8, True, 1)
                p.key(F8, False, 2)
                self.assertFalse(p.keys.listening)
                self.assertFalse(self.events)
                p.configure()
                self.assertIsNone(p.settings)
                self.assertEqual(store.read_bytes(), damaged)
                store.unlink()
                p.configure()
                self.assertTrue(p.warning)
                self.assertFalse(store.exists())
                prior = Choices(((120, 0),), 'hold', 'top', 'Гарнитура', False, 90, False, 'cpu')
                original = json.dumps(asdict(prior), ensure_ascii=False).encode()
                store.write_bytes(original)
                with patch.object(Path, 'read_text', side_effect=PermissionError):
                    p.configure()
                self.assertTrue(p.warning)
                self.assertFalse(changes)
                p.configure()
                self.assertFalse(p.warning or p.enabled)
                self.assertEqual(changes, [prior])
                self.assertEqual(p.prefs, prior)
                p.ready()
                self.assertTrue(p.enabled)
                self.assertIn('F9', p.tray.toolTip())
                self.assertEqual(store.read_bytes(), original)
                self.saves.assert_not_called()

    def test_tap_modifier_first_keeps_owner_for_watchdog_and_escape(self):
        p = self.panel
        p.apply(Choices(((F8,2),),'tap'))
        for key,down,ms in ((17,True,0),(F8,True,10),(17,False,40)):
            p.key(key,down,ms)
        self.assertEqual(self.events,['start'])
        self.assertEqual(p.keys.owner[0],F8)
        with patch.object(p,'native',True), patch('desk_ui.user') as user:
            user.GetAsyncKeyState.return_value = 0
            p.check()
        self.assertEqual(self.events,['start','cancel'])
        self.assertNotIn(F8, p.keys.held)
        # The watchdog can fire before queued make and break messages.
        p.key(F8,True,45)
        p.key(F8,False,50)
        self.assertEqual(self.events,['start','cancel'])
        for key,down,ms in ((17,True,60),(F8,True,75),(17,False,110),(F8,False,150),(ESC,True,200)):
            p.key(key,down,ms)
        self.assertEqual(self.events,['start','cancel','start','cancel'])
        self.assertFalse(p.busy)

    def test_position_preview_matches_selection_and_failed_save(self):
        from desk_surface_settings import bubble
        p = self.panel
        p.configure()
        settings = p.settings
        settings.show_page(2)
        buttons = {b.text():b for b in settings.findChildren(QPushButton)}
        for choice,ok,top in [('Верхний край',True,True),('Капсула',False,True),('Капсула',True,False)]:
            with patch.object(p,'apply',wraps=p.apply) if ok else patch.object(p,'apply',return_value=False):
                buttons[choice].click()
            spin(5)
            self.assertEqual(p.prefs.position,'top' if top else 'capsule')
            self.assertEqual(buttons['Верхний край'].isChecked(),top)
            self.assertEqual(buttons['Капсула'].isChecked(),not top)
            with patch('desk_surface_settings.bubble',wraps=bubble) as paint:
                self.assertFalse(settings.example.grab().isNull())
                self.assertEqual(paint.call_args.args[2],top)
                self.assertEqual(paint.call_args.args[1].y()==0,top)

    def test_replacement_and_physical_priority(self):
        p = self.panel
        p.key(F8, True, 0)
        p.update_status('listen', 'Пример', .4)
        p.key(F8, False, 380)
        p.key(F8, True, 400)
        p.key(ESC, True)
        p.key(F8, True, 410)
        self.assertEqual(self.events, ['start', 'release', 'cancel', 'start', 'cancel'])
        self.assertEqual(p.words, '')
        p.key(F8, False, 450)
        p.key(F8, True, 460)
        self.focus = False
        p.check()
        self.assertFalse(p.busy)
        self.assertFalse(p.isVisible())
        self.assertEqual(self.events[-2:], ['start', 'cancel'])

    def test_idle_esc_and_power_discard_completed_context(self):
        p = self.panel
        for action in (lambda: p.key(ESC, True), p.reset, p.configure):
            p.update_status('done', '')
            self.assertTrue(p.context)
            self.assertEqual(p.expire.interval(), 1900)
            p.clear()
            action()
            self.assertFalse(p.context)
        self.assertEqual(self.events, ['cancel'] * 3)

    def test_last_effect_is_short_and_does_not_replace_an_error(self):
        p = self.panel
        p.update_status('work', 'Transient')
        p.update_status('done', '', feedback='Переключил вкладку')
        self.assertEqual(p.words, 'Переключил вкладку')
        self.assertEqual(p.expire.interval(), 1900)
        p.update_status('work', 'Transient')
        p.update_status('error', 'Не нашёл', feedback='Переключил вкладку')
        self.assertEqual(p.words, 'Не нашёл')
        p.update_status('done', '')
        self.assertEqual(p.words, 'Сеанс завершён')

    def test_startup_hint_does_not_open_capture(self):
        p = self.panel
        p.enabled = False
        p.model_state('loading')
        p.key(F8, True)
        self.assertTrue(p.words)
        self.assertFalse(self.events)
        p.ready()
        p.key(F8, True)
        self.assertFalse(self.events)
        p.key(F8, False)

    def test_first_start_failure_is_visible_before_activation(self):
        p = self.panel
        p.welcome, p.enabled = True, False
        p.model_state('error')
        self.assertIn('Imperio', p.words)
        self.assertEqual(p.phase, 'error')
        self.assertFalse(self.events)

    def test_reading_shows_complete_text_in_both_positions(self):
        p = self.panel
        answer = 'Приём с 12 до 15 часов. ' + 'Перед входом подготовьте пропуск. ' * 6 + 'Окно 24.'
        for placement in ('capsule', 'top'):
            p.apply(replace(p.prefs, position=placement))
            p.update_status('work', 'Текст')
            p.update_status('done', answer, scope=lambda: self.focus)
            self.assertEqual(plain(p.words), answer)
            self.assertNotIn(answer, str(p.previous))
            self.assertNotIn(answer, p.tray.toolTip())
            self.assertGreaterEqual(p.expire.interval(), 15000)
            self.assertLessEqual(p.expire.interval(), 28000)
            self.assertTrue(p.watch.isActive())
            for _ in range(6):
                p.last_frame -= .08
                p.frame()
            bounds = p.fontMetrics().boundingRect(QRect(), Qt.AlignLeft, p.words)
            self.assertLessEqual(bounds.width(), p.body.width()-55)
            self.assertLessEqual(bounds.height(), p.body.height()-12)
            self.assertFalse(p.grab().isNull())
            self.assertFalse(p.animate.isActive())
            self.assertEqual(p.body.top() == 0, placement == 'top')
            p.expire.timeout.emit()
            for _ in range(2):
                p.last_frame -= .08
                p.frame()
            p.check()
            self.assertFalse(p.watch.isActive())
            self.assertFalse(p.words)
            self.assertIsNone(p.scope)
        token = 'Тест🧩' * 40
        self.assertEqual(wrap(token, p.font(), 134).replace('\n', ''), token)

    def test_reading_loses_scope_or_is_interrupted(self):
        p = self.panel
        answer = 'Строка для чтения'
        for action in ('invalid', 'error', 'focus', 'escape', 'lock', 'start'):
            valid = Mock(return_value=action != 'invalid')
            p.update_status('done', answer, scope=valid)
            if action != 'invalid':
                self.assertEqual(p.words, answer)
            if action in ('focus', 'error'):
                valid.return_value = False
                if action == 'error':
                    valid.side_effect = OSError()
                p.check()
            elif action == 'escape':
                p.key(ESC, True)
            elif action == 'lock':
                msg = wintypes.MSG()
                msg.message, msg.wParam = 0x02B1, 7
                with patch.object(p, 'lock_sink', 1):
                    p.nativeEvent(b'windows_generic_MSG', ctypes.addressof(msg))
            elif action == 'start':
                p.key(F8, True, 200)
                self.assertEqual(p.phase, 'listen')
            self.assertFalse(p.words)
            self.assertIsNone(p.scope)
            self.assertFalse(p.context)
            self.assertFalse(p.expire.isActive())
        self.assertEqual(self.events, ['cancel'] * 5 + ['start'])

    def test_narrow_settings_keep_controls_reachable(self):
        p = self.panel
        with patch('desk_surface_settings.active_area', return_value=QRect(0, 0, 540, 750)):
            p.configure()
        for index in (0, 3):
            p.settings.show_page(index)
            spin(30)
            page = p.settings.stack.currentWidget()
            if page.horizontalScrollBar().maximum():
                self.assertTrue(page.horizontalScrollBar().isVisible())

    def test_overlay_motion_interruption_and_clear(self):
        p = self.panel
        for placement in ('capsule', 'top'):
            p.apply(replace(p.prefs, position=placement))
            p.key(F8, True, 0)
            spin(75)
            initial = p.geometry()
            p.update_status('listen', 'Синтетический текст ' * 25, .6)
            spin(125)
            self.assertGreater(p.body.width(), 100)
            self.assertLessEqual(p.body.width(), p.width())
            self.assertEqual(p.geometry(), initial)
            self.assertEqual(p.body.top() == 0, placement == 'top')
            self.assertTrue(p.windowFlags() & Qt.WindowDoesNotAcceptFocus)
            self.assertTrue(p.windowFlags() & Qt.WindowTransparentForInput)
            self.assertTrue(p.testAttribute(Qt.WA_ShowWithoutActivating))
            self.assertFalse(p.grab().isNull())
            p.key(F8, False, 700)
            p.update_status('idle', '')
            spin(250)
            self.assertFalse(p.isVisible())
            self.assertFalse(p.words)
            self.assertFalse(p.animate.isActive())

    def test_settings_changes_and_full_window(self):
        self.panel.configure()
        settings = self.panel.settings
        for index in range(5):
            settings.show_page(index)
            spin(15)
            self.assertFalse(settings.grab().isNull())
            self.assertEqual(settings.stack.currentWidget().verticalScrollBar().maximum(), 0)
        settings.show_page(0)
        self.panel.key(F8, True)
        self.panel.key(F8, False)
        self.assertFalse(self.events)
        buttons = {b.text():b for b in settings.findChildren(QPushButton)}
        buttons['Удержание'].click()
        self.assertEqual(self.panel.prefs.activation, 'hold')
        settings.show_page(2)
        buttons['Верхний край'].click()
        self.assertEqual(self.panel.prefs.position, 'top')
        settings.show_page(3)
        settings.model_action.click()
        self.assertEqual(self.events, [False])
        self.panel.model_state('off')
        settings.model_action.click()
        self.assertEqual(self.events[-1], True)
        settings.set_idle(settings.idle.findData(900))
        self.assertEqual(self.panel.prefs.standby, 900)
        settings.show_page(1)
        settings.select_mic(settings.mic.findData('Гарнитура'))
        self.assertEqual(self.panel.prefs.mic, 'Гарнитура')
        self.devices.append((2, 'Гарнитура', False))
        settings.scan(True)
        self.assertIn('недоступен', settings.endpoint.text())
        self.assertEqual(self.panel.prefs.mic, 'Гарнитура')

    def test_backend_change_and_rejected_save(self):
        p = self.panel
        changes = []
        p.preferences = changes.append
        p.model_state('ready', 'Gemma 4 E4B · AMD Radeon')
        p.configure()
        settings = p.settings
        settings.show_page(3)
        box = settings.backend
        self.assertEqual(box.currentData(), 'auto')
        self.assertEqual(settings.engine.text(), p.detail)
        self.assertEqual(box.count(), 3)
        for value in ('cpu', 'vulkan', 'auto'):
            box.activated.emit(box.findData(value))
            self.assertEqual(p.prefs.backend, value)
            self.assertEqual(box.currentData(), value)
            self.assertEqual(changes[-1], p.prefs)
            self.assertTrue(settings.device_help.text())
        box.activated.emit(box.currentIndex())
        self.assertEqual(len(changes), 3)
        p.model_state('loading')
        self.assertFalse(box.isEnabled())
        box.activated.emit(box.findData('cpu'))
        self.assertEqual(len(changes), 3)
        p.model_state('error', 'Не удалось загрузить модель')
        self.assertTrue(box.isEnabled())
        with patch.object(p, 'apply', return_value=False):
            box.setCurrentIndex(box.findData('vulkan'))
            box.activated.emit(box.currentIndex())
            self.assertEqual(box.currentData(), 'auto')
            self.assertFalse(settings.warning.isHidden())
        p.model_state('off')
        self.assertTrue(box.isEnabled())
        box.activated.emit(box.findData('cpu'))
        self.assertTrue(settings.warning.isHidden())
        p.update_status('listen', 'Пример', .4)
        self.assertFalse(box.isEnabled())
        p.update_status('idle', '')
        self.assertTrue(box.isEnabled())

    def test_shortcut_editor_cannot_start_capture(self):
        self.panel.configure()
        settings = self.panel.settings
        editor = settings.editor = ShortcutEditor(settings, None)
        editor.show()
        spin(20)
        for down in (True, False):
            self.panel.key(91, down)
            self.panel.key(16, down)
            self.panel.key(COPILOT, down)
        self.assertEqual(editor.pair, (COPILOT, 12))
        self.assertTrue(editor.save.isEnabled())
        self.assertFalse(self.events)

    def test_cancel_button_retires_gesture_but_refresh_does_not(self):
        p = self.panel
        replies = []
        p.key(F8, True, 0)
        p.confirm('Окно', 'Действие', replies.append)
        old = p.prompt
        p.dismiss()
        self.assertTrue(p.keys.listening)
        p.confirm('Окно', 'Другая операция', replies.append)
        old.no.click()
        self.assertTrue(p.keys.listening)
        self.assertEqual(self.events, ['start'])
        self.assertEqual(replies, [False])
        p.prompt.no.click()
        self.assertIsNone(p.prompt)
        self.assertFalse(p.busy)
        self.assertFalse(p.keys.listening)
        p.key(F8, False, 650)
        self.assertEqual(self.events, ['start', 'cancel'])
        self.assertEqual(replies, [False,False])

    def test_consent_rechecks_focus_and_expires_once(self):
        p = self.panel
        replies = []
        p.confirm('Окно', '<b>Операция</b>', replies.append)
        self.assertTrue(p.prompt.windowFlags() & Qt.WindowDoesNotAcceptFocus)
        self.assertFalse(p.prompt.grab().isNull())
        with patch.object(p.prompt, 'hit', return_value=p.prompt.yes), \
                patch('desk_surface.user.GetMessageTime', side_effect=p.prompt.ticks):
            p.mouse(LEFT_DOWN, 0)
            p.prompt.yes.click()
            self.assertFalse(replies)
            p.mouse(LEFT_UP, 0)
        self.assertEqual(replies, [True])
        p.confirm('Окно', 'Действие', replies.append)
        self.focus = False
        p.prompt.yes.click()
        self.assertEqual(replies, [True, False])
        self.focus = True
        p.confirm('Окно', 'Действие', replies.append, timeout_ms=25)
        spin(65)
        self.assertIsNone(p.prompt)
        p.dismiss()
        self.assertEqual(replies, [True, False, False])
        p.confirm('Окно', 'Слишком длинная надпись ' * 30, replies.append)
        self.assertIsNone(p.prompt)
        p.confirm('Окно', 'Действие', replies.append)
        p.key(ESC, True)
        self.assertEqual(replies[-2:], [False, False])
        self.assertIsNone(p.prompt)

    def test_consent_wraps_identifiers_and_rejects_clipping(self):
        replies = []
        p = self.panel
        action = 'Нажать «' + 'Ц'*139 + 'МАРКЕР»'
        with patch('desk_surface.active_area', return_value=QRect(0, 0, 768, 432)):
            p.confirm('W'*64, action, replies.append)
            prompt = p.prompt
            self.assertTrue(prompt.fits())
            labels = {w.accessibleName(): w for w in prompt.findChildren(QLabel)}
            for original in ('Imperio   /   ' + 'W'*64, action):
                label = labels[original]
                self.assertIn('\n', label.text())
                self.assertEqual(label.text().replace('\n', '').replace(' ', ''), original.replace(' ', ''))
                self.assertLessEqual(label.sizeHint().width(), label.width())
                self.assertLessEqual(label.sizeHint().height(), label.height())
            self.assertFalse(prompt.grab().isNull())
            labels[action].setFixedWidth(20)
            prompt.resolve(True)
        self.assertEqual(replies, [False])
        with patch('desk_surface.active_area', return_value=QRect(0, 0, 400, 180)):
            p.confirm('Окно', action, replies.append)
        self.assertIsNone(p.prompt)
        p.confirm('Окно', 'Операция\u202eabc', replies.append)
        self.assertIsNone(p.prompt)
        self.assertEqual(replies, [False] * 3)

    def test_consent_cannot_reuse_press_or_cover_live_status(self):
        p = self.panel
        replies = []
        p.key(F8, True, 0)
        p.confirm('Окно', 'Включить параметр', replies.append)
        prompt = p.prompt
        self.assertTrue(prompt.listening)
        p.update_status('listen', 'Текст')
        self.assertTrue(prompt.listening)
        p.key(F8, False, 420)
        self.assertFalse(prompt.listening)
        self.assertFalse(p.isVisible())
        self.assertTrue(prompt.isVisible())
        with patch.object(prompt, 'hit', side_effect=[prompt.yes, None]), \
                patch('desk_surface.user.GetMessageTime', side_effect=prompt.ticks):
            p.mouse(LEFT_DOWN, 12)
            p.mouse(LEFT_UP, 12)
        self.assertIsNone(p.prompt)
        prompt.yes.click()
        self.assertEqual(replies, [False])
        self.assertEqual(self.events, ['start', 'release', 'cancel'])
        p.confirm('Окно', 'Действие', replies.append)
        p.prompt.yes.click()
        self.assertEqual(replies, [False, False])

    def test_consent_checks_actual_window_and_button(self):
        p = self.panel
        replies = []
        p.confirm('Окно', 'Действие', replies.append)
        prompt = p.prompt
        spin(5)
        center = prompt.yes.geometry().center()
        ratio = prompt.devicePixelRatioF()
        point = round(center.x()*ratio), round(center.y()*ratio)
        hwnd = int(prompt.winId())
        with (patch('desk_surface.user.GetMessagePos', return_value=0x0020fff0),
              patch('desk_surface.win32gui.WindowFromPoint', return_value=hwnd) as top,
              patch('desk_surface.win32gui.ScreenToClient', return_value=point),
              patch('desk_surface.win32gui.IsChild', return_value=False),
              patch('desk_surface.user.GetMessageTime', side_effect=prompt.ticks)):
            self.assertIs(prompt.hit(), prompt.yes)
            top.assert_called_with((-16, 32))
            p.mouse(LEFT_DOWN, 12)
            top.return_value = hwnd + 1
            p.mouse(LEFT_UP, 12)
        self.assertEqual(replies, [False])


if __name__ == '__main__':
    unittest.main()
