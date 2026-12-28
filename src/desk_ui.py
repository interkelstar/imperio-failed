"""Imperio's tray, activation routing and transient Windows surfaces."""
from dataclasses import replace
import time

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from desk_keys import ESC, Gestures, Input, label, user
from desk_preferences import Choices, ROOT, STORE, starts_at_sign_in
from desk_surface import Confirmation, Overlay, plain
from desk_surface_settings import Settings


def icon():
    return QIcon(str(ROOT / 'assets' / 'imperio.ico'))


def microphones(refresh):
    from desk_audio import inputs
    return inputs(refresh)


class Panel(Overlay):
    """All public methods run on the GUI thread. Authority stays with the host."""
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
        self.welcome = self.persist and welcome and not STORE.exists()
        self.warning = False
        self.prefs = prefs or Choices()
        if self.persist:
            try:
                self.prefs = Choices.load()
            except (OSError, ValueError, TypeError, KeyError):
                self.warning = True
            self.prefs = replace(self.prefs, autorun=starts_at_sign_in())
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
        if self.native:
            self.raw = Input(int(self.winId()), self.key, self.mouse, self.reset)
            app.installNativeEventFilter(self.raw)
            self.tray.show()

    def activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.configure()

    def ready(self):
        self.enabled = True
        self.refresh()
        if self.warning:
            self.present('error', 'Настройки недоступны. Клавиша запуска — F8', timeout=4600)
        elif self.welcome:
            self.welcome = False
            shortcut = label(*self.prefs.shortcuts[0])
            self.present('done', f'Imperio   ·   Нажмите или удерживайте {shortcut}   ·   Esc для отмены',
                         timeout=5200)
            self.apply(self.prefs)

    def model_state(self, state, detail=''):
        self.state, self.detail = state, detail
        self.refresh()

    def status_name(self):
        if not self.enabled and self.state != 'error':
            return 'Запуск Imperio'
        return {'loading': 'Загрузка модели', 'off': 'Режим ожидания',
                'error': 'Ошибка загрузки', 'ready': 'Готов к работе'}.get(self.state, 'Подготовка')

    def model_action_name(self):
        return {'ready': 'Выгрузить модель', 'loading': 'Загрузка…',
                'error': 'Повторить'}.get(self.state, 'Загрузить модель')

    def model_switchable(self):
        return bool(self.models and not self.busy and self.state in ('ready', 'off', 'error'))

    def toggle_models(self):
        if self.model_switchable():
            self.models(self.state != 'ready')

    def refresh(self):
        shortcut = label(*self.prefs.shortcuts[0])
        self.tray.setToolTip(f'Imperio  ·  {self.status_name()}  ·  {shortcut}')
        self.model_action.setText(self.model_action_name())
        self.model_action.setEnabled(self.model_switchable())
        if self.settings is not None:
            self.settings.refresh_models()

    def apply(self, prefs):
        if self.persist:
            try:
                prefs.save(previous=self.prefs)
            except Exception:
                return False
        changed = self.prefs != prefs
        self.prefs = prefs
        self.refresh()
        if changed and self.preferences:
            self.preferences(prefs)
        return True

    def configure(self):
        self.interrupt()
        self.clear()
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
        if active or self.context:
            self.context = False
            self.cancel()
            self.dismiss()
            self.previous = None
            self.clear()
            self.refresh()

    def reset(self):
        self.interrupt()
        self.keys.modifiers.clear()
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
            if editor.isActiveWindow():
                editor.key(code, down)
            return
        settings_active = self.settings and self.settings.isActiveWindow()
        enabled = self.enabled and not settings_active and not self.menu.isVisible()
        if (down and not self.enabled and not settings_active and not self.menu.isVisible()
                and code not in self.keys.held and (code, self.keys.mask()) in self.prefs.shortcuts):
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
        if (self.keys.held or self.busy) and not self.watch.isActive():
            self.watch.start()

    def check(self):
        if self.native:
            for key in tuple(self.keys.held):
                if not user.GetAsyncKeyState(key) & 0x8000:
                    if self.keys.owner and self.keys.owner[0] == key:
                        self.interrupt()
                    self.keys.held.discard(key)
            for key in tuple(self.keys.modifiers):
                if not user.GetAsyncKeyState(key) & 0x8000:
                    if self.keys.owner:
                        self.interrupt()
                    self.keys.modifiers.discard(key)
        if (self.busy or self.prompt is not None) and not self.focused():
            self.interrupt()
        if not self.keys.held and not self.busy and self.prompt is None:
            self.watch.stop()

    def confirm(self, app_name, action, callback, timeout_ms=10000):
        """Only show a complete, bounded label while the original target retains focus."""
        app_name, action = plain(app_name), plain(action)
        if (self.closing_app or self.prompt or not self.focused() or not app_name or not action
                or len(app_name) > 64 or len(action) > 160 or timeout_ms <= 0):
            callback(False)
            return
        self.clear()

        def finish(accepted):
            self.prompt = None
            self.previous = None
            callback(bool(accepted and not self.closing_app and self.focused()))

        self.prompt = Confirmation(app_name, action, finish, min(timeout_ms, 15000), self.native,
                                   self.keys.listening)
        self.prompt.show()
        self.watch.start()

    def dismiss(self):
        if self.prompt:
            self.prompt.resolve(False)

    def update_status(self, phase, text, level=0.):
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
        elif terminal:
            self.present(phase, text or ('Готово' if phase == 'done' else 'Не удалось'),
                         timeout=1900 if phase == 'done' else 3400)
        else:
            self.present(phase, text, level)

    def shutdown(self):
        if self.closing_app:
            return
        self.closing_app = True
        self.enabled = False
        self.interrupt()
        self.watch.stop()
        if self.raw is not None:
            QApplication.instance().removeNativeEventFilter(self.raw)
            try:
                self.raw.shutdown()
            except OSError:
                pass  # The OS also removes this sink with its window.
        self.tray.hide()
        self.tray.setContextMenu(None)
        if self.settings is not None:
            if self.settings.editor:
                self.settings.editor.reject()
            self.settings.close()
        self.clear()
