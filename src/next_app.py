"""Local Imperio prototype. One input owner, one disposable window."""
import os
import sys
from threading import Event, Thread
from queue import Queue

os.environ.update(HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                  TRANSFORMERS_OFFLINE='1', FLM_DISABLE_UPDATE_CHECK='1')
# comtypes initializes the importing thread and uninitializes it at exit.
# Own that implicit apartment here, separately from any worker apartments.
import comtypes
import pywin32_bootstrap
import win32api
import win32event
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
from next_ui import Panel
from next_browser import Browser
from next_core import Session, Models
from next_audio import record


class Host:
    def __init__(self, app):
        self.app = app
        self.browser = self.session = self.models = None
        self.capture = None
        self.closing = Event()
        self.draining = []
        self.panel = Panel(self.start, self.release, self.cancel, app.quit, self.focused)
        self.ready = Queue()
        self.timer = QTimer(interval=24)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.loader = Thread(target=self.prepare, name='Next loader')
        self.loader.start()

    def prepare(self):
        try:
            comtypes.CoInitialize()
        except Exception as exc:
            self.ready.put(type(exc).__name__)
            return
        try:
            self._load()
        except Exception as exc:
            # A traceback may own native objects from this apartment.
            self.ready.put(type(exc).__name__)
        finally:
            comtypes.CoUninitialize()

    def _load(self):
        from audio import inputs
        inputs()  # Enumerate only. The microphone stays closed.
        if self.closing.is_set():
            return
        models = Models(giga=True)
        if self.closing.is_set():
            models.close()
            return
        try:
            browser = Browser()
        except BaseException:
            models.close()
            raise
        self.ready.put((models, browser))

    def focused(self):
        return bool(self.browser and self.browser.focused())

    def start(self):
        if self.closing.is_set() or not self.focused():
            return False
        self.cancel()
        self.session = Session(self.browser, self.models)
        self.capture = Thread(target=record, args=(self.session,), name='Next capture', daemon=True)
        self.capture.start()
        self.session.begin()
        return True

    def release(self):
        if self.session:
            self.session.release()

    def cancel(self):
        if self.session:
            self.session.cancel()
            self._retire()

    def _retire(self):
        # A new activation never waits for a stale inference or device close.
        self.draining.append((self.session, self.capture))
        self.session = None

    def refresh(self):
        if self.draining:
            self.draining = [(s, c) for s, c in self.draining if s.running or c.is_alive()]
        if self.browser is None:
            if self.ready.empty():
                return
            result = self.ready.get()
            if isinstance(result, str):
                self.timer.stop()
                self.panel.clear()
                QMessageBox.warning(None, 'Imperio', 'Не удалось подготовить модели или окно Chrome. '
                                    'Закрой пробное окно и запусти Imperio ещё раз.\n' + result)
                self.app.exit(1)
                return
            self.models, self.browser = result
            self.panel.ready()
        if not self.browser.alive():
            self.cancel()
            self.app.quit()
            return
        current = self.session
        if not current:
            return
        if current.done.is_set():
            self._retire()
            if current.error:
                self.panel.update_status('error', current.error, 0)
            elif current.cancelled.is_set():
                self.panel.update_status('idle', '', 0)
            elif current.notice:
                phase = 'error' if current.status in ('ask', 'absent', 'blocked') else 'done'
                self.panel.update_status(phase, current.notice, 0)
            elif current.status in ('ask', 'absent', 'blocked', 'wait') or not current.history:
                self.panel.update_status('error', 'Уточни, пожалуйста' if current.words else 'Не слышу голос', 0)
            else:
                self.panel.update_status('idle', '', 0)
        elif current.released.is_set():
            self.panel.update_status('work', current.notice or 'Проверяю…', 0)
        else:
            self.panel.update_status('listen', current.notice or current.words, current.level)

    def close(self):
        if self.closing.is_set():
            return
        self.closing.set()
        self.timer.stop()
        self.cancel()
        self.panel.shutdown()
        if self.draining and self.models is not None:
            # A ready decoder may never reply. Stop only our child before
            # joining its reader. Replacing a gesture never takes this path.
            self.models.worker.interrupt()
        for session, capture in self.draining:
            capture.join()
            session.join()
        self.draining.clear()
        self.loader.join()
        if not self.browser and not self.ready.empty():
            result = self.ready.get()
            if isinstance(result, tuple):
                self.models, self.browser = result
        if self.browser:
            try:
                self.browser.close()
            finally:
                self.models.close()


def main():
    app = QApplication([])
    mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    if win32api.GetLastError() == 183:
        QMessageBox.information(None, 'Imperio', 'Imperio уже запущен. Выйди из него через трей перед новой пробой.')
        return 1
    host = Host(app)
    try:
        return app.exec()
    finally:
        host.close()
        mutex.Close()


if __name__ == '__main__':
    sys.exit(main())
