"""Imperio's tray, activation routing and transient Windows surfaces."""
import ctypes
from ctypes import wintypes
from dataclasses import replace
import time
import unicodedata

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from desk_keys import ESC, Gestures, Input, label, user
from desk_preferences import Choices, ROOT, STORE, starts_at_sign_in
from desk_surface import Confirmation, Overlay, _prompt_display, answer_on_display, plain
from desk_surface_settings import Settings


def _pressed(key):
    return bool(user.GetAsyncKeyState(key) & 0x8000)


def _current_modifiers():
    return (int(_pressed(18)) | int(_pressed(17)) << 1 | int(_pressed(16)) << 2
            | int(_pressed(91) or _pressed(92)) << 3)


# A short-lived, application-specific accessibility notification. No input
# hooks. Do not query another UIA tree or poll page text after the gesture.
_events = ctypes.WinDLL('user32')
_notice = ctypes.WINFUNCTYPE(None, wintypes.HANDLE, wintypes.DWORD, wintypes.HWND,
                             wintypes.LONG, wintypes.LONG, wintypes.DWORD, wintypes.DWORD)
_events.SetWinEventHook.argtypes = (wintypes.DWORD, wintypes.DWORD, wintypes.HMODULE,
                                   _notice, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD)
_events.SetWinEventHook.restype = wintypes.HANDLE
_events.UnhookWinEvent.argtypes = (wintypes.HANDLE,)
_events.GetAncestor.argtypes = (wintypes.HWND, wintypes.UINT)
_events.GetAncestor.restype = wintypes.HWND
_sinks = {}


@_notice
def _changed(handle, event, hwnd, obj, child, thread, tick):
    sink = _sinks.get(handle)
    if not sink or not hwnd or sink.stale:
        return
    if hwnd != sink.hwnd and _events.GetAncestor(hwnd, 2) != sink.hwnd:
        return
    # Focus and selection, removal of an accessible object, or a rename
    # of the active window. Any of these can replace the source document.
    if event in (0x8001, 0x8003, 0x8005, 0x8006, 0x8007, 0x8008, 0x8009) or (
            event == 0x800C and hwnd == sink.hwnd and not obj and not child):
        sink.stale = True


class AnswerScope:
    def __init__(self, window, title):
        import win32gui
        from desk_access import clean
        self.valid = window.valid
        self.hwnd = window.hwnd
        self.stale = True
        self.handle = None
        self.display = self.overlay = None
        if not window.pid or not self.valid():
            return
        self.display = _prompt_display()
        if self.display is None or self.display.source != self.hwnd:
            return
        self.handle = _events.SetWinEventHook(0x8001, 0x800C, None, _changed, window.pid, 0, 0)
        if self.handle:
            _sinks[self.handle] = self
            self.stale = False
            try:
                if not self.valid() or clean(win32gui.GetWindowText(self.hwnd)) != title:
                    self.close()
            except Exception:
                self.close()

    def __call__(self):
        # A move away and back must not restore an already rejected answer.
        if not self.stale:
            try:
                if not self.valid() or not answer_on_display(self.display, self.overlay):
                    self.stale = True
            except Exception:
                self.stale = True
        return not self.stale

    def close(self):
        self.stale = True
        self.overlay = None
        if self.handle:
            _sinks.pop(self.handle, None)
            _events.UnhookWinEvent(self.handle)
            self.handle = None


def icon():
    return QIcon(str(ROOT / 'assets' / 'imperio.ico'))


def microphones(refresh):
    from desk_audio import inputs
    return inputs(refresh)


class Panel(Overlay):
    """All public methods run on the GUI thread. Authority stays with the host."""
    settings_error = 'Настройки недоступны. Запись отключена. Откройте настройки в трее.'

    def __init__(self, start, release, cancel, quit_app, focused, *,
                 models=None, inputs=None, preferences=None, native=True, prefs=None, welcome=True):
        super().__init__(native)
        app = QApplication.instance()
        app.setQuitOnLastWindowClosed(False)
        self.start, self.release, self.cancel = start, release, cancel
        self.quit_app, self.focused = quit_app, focused
        self.models, self.inputs, self.preferences = models, inputs or microphones, preferences
        self.enabled = self.busy = self.closing_app = self.context = False
        self.settings = self.prompt = self.raw = None
        self.keys = Gestures()
        self.state, self.detail = 'loading', ''
        self.persist = native and prefs is None
        self.welcome = self.warning = False
        self.prefs = prefs or Choices()
        if self.persist:
            self._read_settings(initial=True, welcome=welcome)
        self.watch = QTimer(self, interval=45)
        self.watch.timeout.connect(self.check)
        self.menu = QMenu(self)
        self.menu.addAction('Настройки Imperio', self.configure)
        self.model_action = self.menu.addAction('Загрузить модель', self.toggle_models)
        self.menu.addSeparator()
        self.menu.addAction('Выйти из Imperio', self.quit_app)
        self.tray = QSystemTrayIcon(icon(), self)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.activated)
        self.refresh()
        self.lock_sink = None
        if self.native:
            hwnd = int(self.winId())
            self.raw = Input(hwnd, self.key, self.mouse, self.reset)
            self.keys.reconcile(self.prefs, _pressed)
            app.installNativeEventFilter(self.raw)
            if ctypes.windll.wtsapi32.WTSRegisterSessionNotification(wintypes.HWND(hwnd), 0):
                self.lock_sink = hwnd
            self.tray.show()
            if self.warning:
                self.present('error', self.settings_error, timeout=6200)

    def _read_settings(self, *, initial=False, welcome=False):
        # Once a file has failed to load, its disappearance is not permission
        # to create a new profile. Retrying never writes or registers anything.
        self.warning = True
        self.enabled = False
        self.welcome = False
        try:
            saved = Choices.load(STORE, required=True)
        except FileNotFoundError:
            if not initial or STORE.is_symlink():
                return
            saved = Choices()
            self.welcome = welcome
        except (OSError, ValueError, TypeError, KeyError, RecursionError):
            return
        self.prefs = replace(saved, autorun=starts_at_sign_in())
        self.warning = False

    def nativeEvent(self, kind, message):
        if kind == b'windows_generic_MSG' and getattr(self, 'lock_sink', None):
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == 0x02B1 and msg.wParam in (2, 4, 6, 7):  # disconnect, logoff, lock
                self.reset()
                self.clear()
        return False, 0

    def activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.configure()

    def ready(self):
        self.enabled = not self.warning
        self.refresh()
        if self.warning:
            self.present('error', self.settings_error, timeout=4600)
        elif self.welcome:
            self.welcome = False
            shortcut = label(*self.prefs.shortcuts[0])
            self.present('done', f'Imperio   ·   Нажмите или удерживайте {shortcut}   ·   Esc для отмены',
                         timeout=5200)
            self.apply(self.prefs)

    def model_state(self, state, detail=''):
        self.state, self.detail = state, detail
        self.refresh()
        if state == 'error' and self.welcome and not self.enabled:
            self.present('error', 'Сбой запуска. Откройте настройки Imperio в трее', timeout=6200)

    def status_name(self):
        if self.warning:
            return 'Настройки недоступны · Запись отключена'
        if not self.enabled and self.state != 'error':
            return 'Запуск Imperio'
        return {'loading': 'Загрузка модели', 'off': 'Режим ожидания',
                'error': 'Ошибка загрузки', 'ready': 'Готов к работе'}.get(self.state, 'Подготовка')

    def model_action_name(self):
        if self.warning:
            return 'Ожидание настроек'
        return {'ready': 'Выгрузить модель', 'loading': 'Загрузка…',
                'error': 'Повторить'}.get(self.state, 'Загрузить модель')

    def model_switchable(self):
        return bool(self.models and not self.warning and not self.busy
                    and self.state in ('ready', 'off', 'error'))

    def toggle_models(self):
        if self.model_switchable():
            self.models(self.state != 'ready')

    def refresh(self):
        hint = '' if self.warning else '  ·  '+label(*self.prefs.shortcuts[0])
        self.tray.setToolTip(f'Imperio  ·  {self.status_name()}{hint}')
        self.model_action.setText(self.model_action_name())
        self.model_action.setEnabled(self.model_switchable())
        if self.settings is not None:
            self.settings.refresh_models()

    def apply(self, prefs):
        if self.warning:
            return False
        if self.persist:
            try:
                prefs.save(previous=self.prefs)
            except Exception:
                return False
        changed = self.prefs != prefs
        if self.native and self.prefs.shortcuts != prefs.shortcuts:
            self.keys.reconcile(prefs, _pressed)
        self.prefs = prefs
        self.refresh()
        if changed and self.preferences:
            self.preferences(prefs)
        return True

    def configure(self):
        self.interrupt()
        self.clear()
        if self.warning:
            self._read_settings()
            if self.warning:
                self.present('error', 'Запись отключена. Восстановите файл настроек '
                             '%LOCALAPPDATA%\\Imperio\\Desktop\\settings.json '
                             'и снова откройте настройки.', timeout=12000)
                return
            if self.native:
                self.keys.reconcile(self.prefs, _pressed)
            self.refresh()
            if self.preferences:
                self.preferences(self.prefs)
        if self.settings is None:
            self.settings = Settings(self)
        self.settings.showNormal()
        self.settings.raise_()
        self.settings.activateWindow()

    def preview(self):
        if not self.busy:
            self.present('listen', 'Покажи следующую страницу', .8, timeout=2200)

    def interrupt(self):
        active = self.busy or self.keys.listening or self.prompt is not None
        self.keys.finish()
        self.busy = False
        # A completed session can leave short-lived context in the host.
        # Esc, device and power changes and intervening physical input
        # discard it even after the completion surface has faded.
        if active or self.context or self.scope is not None:
            self.context = False
            self.cancel()
            self.dismiss()
            self.previous = None
            self.clear()
            self.refresh()

    def reset(self):
        self.interrupt()
        self.keys.modifiers.clear()
        if self.native:
            self.keys.reconcile(self.prefs, _pressed)
        if self.settings and self.settings.editor:
            self.settings.editor.reject()

    def mouse(self, flags, device):
        if self.prompt and self.focused() and self.prompt.pointer(flags, device):
            return
        self.interrupt()

    def key(self, code, down, ms=None):
        if self.closing_app:
            return
        editor = self.settings.editor if self.settings else None
        if editor is not None:
            # Keep physical breaks and repeat suppression across the
            # modal boundary without granting capture to the editor.
            self.keys.feed(self.prefs, code, down, 0, False)
            if (self.keys.held or self.keys.modifiers) and not self.watch.isActive():
                self.watch.start()
            if editor.isActiveWindow():
                editor.key(code, down)
            return
        settings_active = self.settings and self.settings.isActiveWindow()
        enabled = self.enabled and not self.warning and not settings_active and not self.menu.isVisible()
        candidate = (down and code not in self.keys.held and code not in self.keys.unreleased
                     and (code, self.keys.mask()) in self.prefs.shortcuts)
        if (candidate and self.native and enabled and not self.keys.listening
                and _current_modifiers() != self.keys.mask()):
            # A missed or late modifier event may veto a new activation.
            # A sampled bit may never authorize an unobserved shortcut.
            enabled = False
            self.interrupt()
        if candidate and not self.enabled and not self.warning and not settings_active and not self.menu.isVisible():
            if self.state == 'error':
                self.present('error', 'Откройте настройки и повторите загрузку моделей', timeout=3200)
            else:
                self.present('work', 'Загружаю распознавание речи…', timeout=2000)
        timestamp = (user.GetMessageTime() if self.native else int(time.monotonic()*1000)) if ms is None else ms
        event = self.keys.feed(self.prefs, code, down, timestamp, enabled)
        if event == 'cancel':
            self.interrupt()
            if code == ESC:
                self.clear()
        elif event == 'release':
            self.release()
            if self.prompt:
                self.prompt.recording(False)
            else:
                self.present('work', self.words)
        elif event == 'start':
            self.previous = None
            if self.busy or self.prompt is not None:
                self.cancel()
                self.dismiss()
                self.busy = False
            self.clear()
            if self.focused() and self.start():
                self.context = False
                self.busy = True
                self.present('listen', '')
            else:
                self.keys.finish()
            self.refresh()
        if (self.keys.held or self.keys.modifiers or self.busy) and not self.watch.isActive():
            self.watch.start()

    def check(self):
        if self.native:
            for key in tuple(self.keys.held):
                if not user.GetAsyncKeyState(key) & 0x8000:
                    if self.keys.owner and self.keys.owner[0] == key:
                        self.interrupt()
                    self.keys.uncertain_break(key)
            for key in tuple(self.keys.modifiers):
                if not user.GetAsyncKeyState(key) & 0x8000:
                    if self.keys.owner:
                        self.interrupt()
                    self.keys.modifiers.discard(key)
        if ((self.busy or self.prompt is not None) and not self.focused() or
                self.scope is not None and not self.in_scope(self.scope)):
            self.interrupt()
        if (not self.keys.held and not self.keys.modifiers and not self.busy
                and self.prompt is None and self.scope is None):
            self.watch.stop()

    @staticmethod
    def in_scope(scope):
        try:
            return bool(scope())
        except Exception:
            return False

    def confirm(self, app_name, action, callback, timeout_ms=10000):
        """Only show a complete, bounded label while the original target retains focus."""
        if (self.closing_app or self.prompt or not self.focused() or not app_name or not action
                or len(app_name) > 64 or len(action) > 160 or timeout_ms <= 0
                or any(unicodedata.category(c) in ('Cf', 'Cc', 'Cs') for c in app_name + action)
                or not plain(app_name) or not plain(action)):
            callback(False)
            return
        self.clear()

        def finish(accepted):
            self.prompt = None
            self.previous = None
            callback(bool(accepted and not self.closing_app and self.focused()))

        self.prompt = Confirmation(app_name, action, finish, min(timeout_ms, 15000), self.native,
                                   self.keys.listening, interrupt=self.interrupt)
        if not self.prompt.fits():
            self.dismiss()
            return
        self.prompt.show()
        self.watch.start()

    def dismiss(self):
        if self.prompt:
            self.prompt.resolve(False)

    def clear(self):
        self.presentation = None
        if isinstance(self.scope, AnswerScope):
            self.scope.close()
        super().clear()

    def present(self, *args, scope=None, **kwargs):
        self.presentation = object()
        if isinstance(self.scope, AnswerScope) and scope is not self.scope:
            self.scope.close()
        if isinstance(scope, AnswerScope):
            if not self.in_scope(scope):
                scope.close()
                self.clear()
                return
            scope.overlay = self
        super().present(*args, scope=scope, **kwargs)
        if isinstance(scope, AnswerScope) and self.scope is not scope:
            scope.close()

    def update_status(self, phase, text, level=0., *, scope=None, source=None, feedback=''):
        if self.closing_app:
            return
        if self.prompt is not None:
            self.prompt.recording(phase == 'listen')
            return
        terminal = phase not in ('work', 'listen')
        self.level = level
        # Don't retain a transcript in the terminal status or tray.
        state = (phase, '' if terminal else text)
        if state == self.previous:
            return
        self.previous = state
        was_busy, self.busy = self.busy, not terminal
        if terminal:
            self.context = phase == 'done'
            self.keys.finish()
        if self.busy != was_busy:
            self.refresh()
        if phase == 'idle':
            self.fade()
        elif phase == 'done' and text:
            if not self.in_scope(scope):
                self.interrupt()
                return
            if not plain(text) or self.native and not self.lock_sink:
                self.interrupt()
                self.present('error', 'Не удалось безопасно показать ответ', timeout=3400)
                return
            if self.native and source is not None:
                scope = AnswerScope(*source)
                if not self.in_scope(scope):
                    scope.close()
                    self.interrupt()
                    return
            self.present(phase, text, timeout=self.reading_ms(text), scope=scope)
            self.watch.start()
            if self.phase == 'done' and self.scope is scope and self.words:
                return self.presentation
            self.context = False
        elif terminal:
            # A local postcondition cannot establish completion of every
            # intent in free speech. Never claim more than we observed.
            self.present(phase, text or ((feedback or 'Сеанс завершён') if phase == 'done' else 'Не удалось'),
                         timeout=1900 if phase == 'done' else 3400)
        else:
            self.present(phase, text, level)

    def answer_state(self, scope, presentation):
        """Check the very frame requested by the host, without reading the desktop."""
        if (not presentation or self.presentation is not presentation or self.scope is not scope
                or self.closing_app or self.busy or self.prompt or self.closing
                or self.phase != 'done' or not self.words or not self.expire.isActive()
                or self.native and not self.lock_sink or not self.isVisible()
                or not self.in_scope(scope)):
            return 'failed'
        if not self.fully_painted:
            return 'pending'
        handle = self.windowHandle()
        if not handle or not handle.isExposed() or self.visibleRegion().isEmpty():
            return 'pending'
        return 'shown'

    @staticmethod
    def reading_ms(text):
        return max(5000, min(28000, 1600 + 65*len(text)))

    def shutdown(self):
        if self.closing_app:
            return
        self.closing_app = True
        self.enabled = False
        self.interrupt()
        self.watch.stop()
        if self.lock_sink is not None:
            ctypes.windll.wtsapi32.WTSUnRegisterSessionNotification(wintypes.HWND(self.lock_sink))
            self.lock_sink = None
        if self.raw is not None:
            QApplication.instance().removeNativeEventFilter(self.raw)
            try:
                self.raw.shutdown()
            except OSError:
                pass  # The OS also removes this sink with its window.
            finally:
                # Break the filter's references to panel callbacks after
                # Qt no longer owns the event filter.
                self.raw = None
        self.tray.hide()
        self.tray.setContextMenu(None)
        if self.settings is not None:
            if self.settings.editor:
                self.settings.editor.reject()
            self.settings.close()
        self.clear()
