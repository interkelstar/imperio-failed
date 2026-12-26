"""Local Imperio prototype. One input owner, one disposable window."""
import os
import sys
from threading import Thread
from queue import Queue

os.environ.update(HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                  TRANSFORMERS_OFFLINE='1', FLM_DISABLE_UPDATE_CHECK='1')
import pywin32_bootstrap
import win32api
import win32event
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
from next_ui import Panel
from next_browser import Browser
from next_core import Session, Models


def record(session):
    """WASAPI is opened only for an active gesture. No disk audio or idle stream."""
    from audio import device_lock, microphone, sd

    def callback(data, frames, timing, status):
        if session.released.is_set():
            raise sd.CallbackAbort
        if status:
            session.cancel('Прервался звук')
            raise sd.CallbackAbort
        session.feed(bytes(data))

    try:
        with device_lock:
            if session.released.is_set():
                return
            stream = sd.RawInputStream(device=microphone(''), samplerate=16000, channels=1,
                        dtype='int16', blocksize=640, latency='low', callback=callback,
                        extra_settings=sd.WasapiSettings(auto_convert=True))
            try:
                if session.released.is_set():
                    return
                stream.start()
                while not session.released.wait(.04):
                    if not stream.active and not session.released.is_set():
                        raise RuntimeError('Input lost')
                stream.abort()
            finally:
                stream.close()
    except Exception:
        if not session.released.is_set():
            session.cancel('Проверь микрофон в Windows')


class Host:
    def __init__(self, app):
        self.app = app
        self.browser = self.session = self.models = None
        self.capture = None
        self.panel = Panel(self.start, self.release, self.cancel, app.quit, self.focused)
        self.ready = Queue()
        self.timer = QTimer(interval=24)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.loader = Thread(target=self.prepare)
        self.loader.start()

    def prepare(self):
        import comtypes
        comtypes.CoInitialize()
        models = None
        try:
            from audio import inputs
            inputs()  # Enumerate only. The microphone stays closed.
            models = Models(giga=True)
            self.ready.put((models, Browser()))
        except Exception as exc:
            if models:
                models.close()
            self.ready.put(exc)
        finally:
            comtypes.CoUninitialize()

    def focused(self):
        return bool(self.browser and self.browser.focused())

    def start(self):
        if not self.focused():
            return False
        self.cancel()
        self.session = Session(self.browser, self.models)
        self.capture = Thread(target=record, args=(self.session,), daemon=True)
        self.capture.start()
        self.session.begin()
        return True

    def release(self):
        if self.session:
            self.session.release()

    def cancel(self):
        if self.session:
            self.session.cancel()
            self.session = None

    def refresh(self):
        if self.browser is None:
            if self.ready.empty():
                return
            result = self.ready.get()
            if isinstance(result, Exception):
                self.timer.stop()
                self.panel.clear()
                QMessageBox.warning(None, 'Imperio', 'Не удалось подготовить модели или окно Chrome. '
                                    'Закрой пробное окно и запусти Imperio ещё раз.\n' + type(result).__name__)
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
            self.session = None
            if current.error:
                self.panel.update_status('error', current.error, 0)
            elif current.cancelled.is_set():
                self.panel.update_status('idle', '', 0)
            elif not current.history or current.draft.unclear or current.draft.steps != current.history:
                self.panel.update_status('error', 'Уточни команду' if current.words else 'Не слышу голос', 0)
            else:
                self.panel.update_status('idle', '', 0)
        elif current.released.is_set():
            self.panel.update_status('work', 'Проверяю…', 0)
        else:
            self.panel.update_status('listen', current.words, current.level)

    def close(self):
        self.timer.stop()
        self.cancel()
        self.panel.tray.hide()
        self.panel.clear()
        if self.capture:
            self.capture.join(1)
        self.loader.join()
        if self.browser:
            self.browser.close()
            self.models.close()
        elif not self.ready.empty():
            result = self.ready.get()
            if isinstance(result, tuple):
                result[1].close()
                result[0].close()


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
