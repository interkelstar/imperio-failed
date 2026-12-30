"""Windows desktop host. No command-line speech, UI targets, remote control or action IPC."""
import os
import sys
from queue import Empty
from threading import Thread
from time import monotonic

os.environ.update(HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                  TRANSFORMERS_OFFLINE='1', FLM_DISABLE_UPDATE_CHECK='1')

# Initialize the main apartment before any Python threads can import comtypes.
import comtypes
import pywin32_bootstrap
import win32api
import win32event
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from desk_audio import record
from desk_resident import Resident
from desk_session import Session, Window, Refused
from desk_ui import AnswerScope, Panel, icon

MUTEX = r'Local\ImperioVoice_1'
SHOW = r'Local\ImperioDesktop_ShowSettings'


class Host:
    # Session verification establishes evidence. Only a scoped GUI frame
    # can establish delivery. Neither status retains the answer text.
    pending_display = delivery = None
    awaiting_settings = False

    def __init__(self, app, event=None, *, source=record, report=None, **options):
        self.app, self.event, self.source, self.report = app, event, source, report
        self.closing = False
        self.session = self.capture = self.prompt = self.memory = None
        self.armed = None
        self.draining = []
        self.panel = Panel(self.start, self.release, self.cancel, app.quit, self.focused,
                           models=self.models, preferences=self.changed, **options)
        self.backend = self.panel.prefs.backend
        self.pool = Resident()
        self.timer = QTimer(interval=25)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.awaiting_settings = self.panel.warning is True
        if not self.awaiting_settings:
            self.models(self.panel.prefs.warm)

    def models(self, load, *, waking=False):
        if self.awaiting_settings:
            return
        self.want_loaded = load
        self.last = monotonic()
        self.panel.model_state('loading')
        if waking:
            self.pool.request(load, self.backend, waking=True)
        else:
            self.pool.request(load, self.backend)

    def changed(self, preferences):
        if self.awaiting_settings:
            self.awaiting_settings = False
            self.backend = preferences.backend
            self.models(preferences.warm)
            return
        if self.backend != preferences.backend:
            self.backend = preferences.backend
            if self.panel.state in ('ready', 'error'):
                self.models(True)

    def focused(self):
        return not self.closing and (self.session is None or self.session.focused())

    def start(self):
        if self.closing or self.session or self.awaiting_settings:
            return False
        self._cancel_display()
        worker = self.pool.worker
        if not worker:
            return False
        if worker.proc.poll() is not None:
            self.panel.enabled = False
            self.models(True)
            self.panel.present('error', 'Перезапускаю распознавание речи', timeout=2400)
            return False
        try:
            window = Window.active()
        except Refused as exc:
            self.panel.present('error', str(exc), timeout=2000)
            return False
        # During standby shutdown the UI can still say loading. Supersede
        # that unload immediately, before the next gesture needs inference.
        if (not self.want_loaded or self.panel.state in ('off', 'error')
                or self.panel.state == 'ready' and not self.pool.available()):
            self.models(True, waking=not self.want_loaded or self.panel.state == 'off')
        s = Session(window, worker, lambda: self.pool.need(s.done.is_set),
                    mic=self.panel.prefs.mic, memory=self.memory, report=self.report)
        if self.panel.native:
            s.before_answer = self._before_answer
        self.delivery = None
        self.memory = None
        self.session = s
        self.capture = Thread(target=self.source, args=(s,), name='Imperio capture')
        self.capture.start()
        s.begin()
        return True

    def release(self):
        if self.session:
            self.session.release()

    def cancel(self):
        self.memory = None
        self._cancel_display()
        if self.session:
            self.session.cancel()
            self._retire()

    def _retire(self):
        self.last = monotonic()
        if self.armed:
            if self.panel.scope is self.armed[1]:
                self.panel.clear()
            self.armed[1].close()
            self.armed = None
        self.draining.append((self.session, self.capture))
        self.session = self.capture = self.prompt = None
        # All inference requests check the finished session. Erase their
        # contexts without waiting on a foreign accessibility provider.
        self.pool.erase()
        self.panel.dismiss()

    @staticmethod
    def _before_answer(s):
        # Called by the decision worker. Only the GUI thread installs and
        # retires WinEvent subscriptions, including on cancellation.
        s.arm_answer.set()
        deadline = monotonic()+.75
        while not s.answer_armed.wait(.015):
            if s.done.is_set():
                raise InterruptedError
            if monotonic() >= deadline:
                raise Refused('Не удалось проверить источник ответа')

    def _finish(self, s):
        scope = s.window.valid
        watch = None
        phase, text = s.outcome, s.message
        final_answer = phase == 'done' and s.answer is not None
        if final_answer and self.panel.native:
            if (not self.armed or self.armed[0] is not s.answer
                    or not self.panel.in_scope(self.armed[1])):
                phase, text = 'error', 'Источник ответа изменился'
            else:
                scope = watch = self.armed[1]
                self.armed = None
        if final_answer and not text:
            phase, text = 'error', 'Не удалось показать ответ'
        if (phase == 'error' and not final_answer and s.feedback
                and s.feedback != 'Без изменений' and text):
            # Only the last verified effect's fixed description is
            # eligible. Neither the title nor a previous fact is safe
            # to carry into an unscoped failure notice.
            text = f'{s.feedback} · {text}'
        self.memory = s.memory if phase == 'done' and not final_answer else None
        try:
            self._retire()
            token = self.panel.update_status(phase, text, scope=scope,
                                             feedback=s.feedback if phase == 'done' else '')
            if final_answer:
                if phase == 'done' and token:
                    self.pending_display = (scope, token, s.memory)
                    self.delivery = 'pending'
                else:
                    self.delivery = 'failed'
        finally:
            if watch is not None and self.panel.scope is not watch:
                watch.close()

    def _cancel_display(self):
        if self.pending_display:
            scope, _, _ = self.pending_display
            self.pending_display = self.memory = None
            self.delivery = 'cancelled'
            if self.panel.scope is scope:
                self.panel.clear()

    def _check_display(self):
        # Never hold up activation, Esc, shutdown or retirement waiting for Qt.
        # The existing expiry timer also bounds a frame that never paints.
        if not self.pending_display:
            return
        pending = self.pending_display
        scope, token, memory = pending
        panel = self.panel
        state = panel.answer_state(scope, token)
        if self.pending_display is not pending or state == 'pending':
            return
        self.pending_display = None
        if state == 'shown':
            self.memory = memory
            self.delivery = 'shown'
            panel.expire.start()  # Give the complete text its full reading time.
            return
        self.delivery = 'failed'
        if panel.scope is scope and not panel.closing_app:
            panel.clear()
            panel.update_status('error', 'Не удалось показать ответ')

    def _drain(self):
        if self.draining:
            pending = []
            for s, capture in self.draining:
                if capture.is_alive() or any(t.is_alive() for t in s.threads):
                    pending.append((s, capture))
                else:
                    s.discard()
            self.draining = pending

    def _check_speech(self):
        worker = self.pool.worker
        if worker and worker.proc.poll() is None:
            return True
        self.panel.enabled = False
        self.panel.model_state('error', 'Распознавание остановлено. Нажмите «Повторить».')
        return False

    def _read_in_place(self, s, transfer):
        panel = self.panel
        if (not self.armed or self.armed[0] is not transfer.answer or s.answer is not transfer.answer
                or not s.released.is_set() or not s.flushed.is_set() or not s.detail
                or not panel.busy or panel.prompt or not panel.lock_sink
                or not panel.in_scope(self.armed[1])):
            panel.clear()
            s.cancel('Не удалось безопасно показать ответ')
            return
        watch = self.armed[1]
        if panel.scope is not watch:
            if transfer.until is not None or panel.scope is not None:
                s.cancel('Источник ответа изменился')
                return
            # Do not mark the session finished or expose the text in
            # tray status. No action may run while the overlay is visible.
            panel.previous = None
            panel.present('done', s.detail, scope=watch)
            panel.watch.start()
        if (panel.scope is not watch or panel.phase != 'done' or not panel.words
                or not panel.isVisible() or panel.closing or not panel.in_scope(watch)):
            panel.clear()
            s.cancel('Не удалось показать ответ')
            return
        handle = panel.windowHandle()
        if (not panel.fully_painted or not handle or not handle.isExposed()
                or panel.visibleRegion().isEmpty()):
            # Wait for the first complete, exposed frame. Losing that frame
            # during reading or reverification invalidates the next effect.
            if transfer.until is not None:
                panel.clear()
                s.cancel('Не удалось показать ответ')
            return
        if transfer.until is None:
            transfer.until = monotonic()+panel.reading_ms(s.detail)/1000
        if monotonic() < transfer.until:
            return
        transfer.read.set()
        if not transfer.verified.is_set():
            return
        panel.clear()
        self.armed = None
        if panel.isVisible() or panel.scope is not None or panel.words:
            s.cancel('Не удалось скрыть ответ')
            return
        s.arm_answer.clear()
        s.answer_armed.clear()
        s.intermediate = None
        transfer.hidden.set()

    def refresh(self):
        if self.event and win32event.WaitForSingleObject(self.event, 0) == 0:
            self.panel.configure()
        self._check_display()
        self._drain()
        while True:
            try:
                state, text = self.pool.status.get_nowait()
            except Empty:
                break
            # Language setup or standby can finish after the recognizer has
            # exited. Only a live speech-ready event can end that failure.
            if state in ('ready', 'off') and not self.panel.enabled:
                continue
            if state in ('asr', 'ready', 'off') and not self._check_speech():
                continue
            if state == 'asr':
                self.panel.ready()
            else:
                if state == 'ready':
                    text = 'Gemma 4 E4B · ' + ('AMD Radeon' if text == 'VULKAN' else 'Процессор')
                    self.last = monotonic()
                self.panel.model_state(state, text)
        s = self.session
        if not s:
            if self.memory and monotonic()-self.memory.when > 50:
                self.memory = None
            idle = self.panel.prefs.standby
            if (idle and self.panel.state == 'ready' and not self.draining
                    and monotonic()-self.last > idle):
                self.models(False)
            if self.panel.enabled and not self._check_speech():
                return
            if self.panel.state == 'ready' and not self.pool.available():
                self.panel.model_state('error', 'Модель остановлена. Нажмите «Повторить».')
            return
        if s.done.is_set():
            self._finish(s)
            return
        if s.arm_answer.is_set() and not s.answer_armed.is_set():
            answer = s.answer
            if answer is None:
                s.cancel('Источник ответа изменился')
                return
            watch = AnswerScope(*answer[0][:2])
            if s is not self.session or s.done.is_set() or not self.panel.in_scope(watch):
                watch.close()
                s.cancel('Не удалось проверить источник ответа')
                return
            self.armed = answer, watch
            s.answer_armed.set()
        if s.intermediate is not None:
            self._read_in_place(s, s.intermediate)
            return
        if self.prompt != s.prompt:
            self.panel.dismiss()
            self.prompt = s.prompt
            if self.prompt:
                self.panel.confirm(*self.prompt)
        if s.released.is_set():
            self.panel.update_status('work', s.speech.words, 0)
        else:
            self.panel.update_status('listen', s.speech.words, s.level)

    def close(self):
        if self.closing:
            return
        self.closing = True
        self.timer.stop()
        self.cancel()
        self.panel.shutdown()
        if self.draining:
            worker, engine = self.pool.worker, self.pool.engine
            if worker:
                worker.interrupt()
            if engine:
                engine.cancel()
        # A capture device may take time to drain. Let the model owner
        # retire its children independently while the last session exits.
        self.pool.interrupt()
        for s, capture in self.draining:
            capture.join()
            s.join()
            s.discard()
        self.draining.clear()
        self.pool.close()


def main():
    app = QApplication([])
    app.setApplicationName('Imperio')
    app.setWindowIcon(icon())
    mutex = win32event.CreateMutex(None, False, MUTEX)
    other = win32api.GetLastError() == 183
    event = win32event.CreateEvent(None, False, False, SHOW)
    host = None
    try:
        if other:
            if '--background' not in sys.argv:
                win32event.SetEvent(event)
            return 0
        host = Host(app, event)
        app.aboutToQuit.connect(host.close)
        return app.exec()
    except Exception:
        QMessageBox.warning(None, 'Imperio', 'Не удалось запустить Imperio. Проверьте установку приложения.')
        return 1
    finally:
        if host:
            host.close()
        event.Close()
        mutex.Close()


if __name__ == '__main__':
    sys.exit(main())
