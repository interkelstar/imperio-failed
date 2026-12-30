"""Exercise the native desktop result surface with two synthetic Qt windows."""
from pathlib import Path
import subprocess
import sys
import time
import os


def exercise(root):
    import pywin32_bootstrap
    import win32gui, win32api, win32event
    from PySide6.QtWidgets import QApplication, QLabel
    import desk_ui
    from desk_access import Window
    from desk_preferences import Choices
    if Path(desk_ui.__file__).resolve() != root/'src/desk_ui.py':
        raise RuntimeError('Foreign surface')
    lock = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    if win32api.GetLastError() == 183:
        lock.Close()
        raise RuntimeError('Busy')
    app = QApplication([])
    def spin(seconds):
        deadline = time.monotonic()+seconds
        while time.monotonic() < deadline:
            app.processEvents()
            time.sleep(.005)

    windows = [QLabel('Imperio · Local test '+n) for n in ('A','B')]
    def within():
        return win32gui.GetForegroundWindow() == int(windows[0].winId())
    def front(window):
        window.resize(320,180)
        window.show()
        window.raise_()
        window.activateWindow()
        spin(.25)
        if win32gui.GetForegroundWindow() != int(window.winId()):
            raise RuntimeError('Test foreground unavailable')
    def disable():
        return False

    panel = None
    try:
        # No model host, capture devices, persisted preferences or approvals.
        panel = desk_ui.Panel(disable, disable, disable, disable, within,
                              inputs=lambda *_: [], prefs=Choices(), native=True, welcome=False)
        panel.enabled = False
        assert panel.lock_sink is not None
        text = 'Локальная проверка. ' * 6 + 'Финал'
        for change in ('focus', 'session'):
            front(windows[0])
            panel.update_status('work', '…')
            panel.update_status('done', text, scope=within)
            spin(.3)
            assert panel.isVisible() and 'Финал' in panel.words and within()
            if change == 'focus':
                front(windows[1])
            else:
                # A fixture message to the panel itself. Never lock Windows.
                win32gui.PostMessage(panel.lock_sink, 0x02B1, 7, 0)
                spin(.25)
            assert not panel.isVisible() and not panel.words and not panel.scope
            print('Observed', change, 'clear', flush=True)
        front(windows[0])
        hwnd = int(windows[0].winId())
        source = Window(hwnd, os.getpid(), 'fixture.exe', 'Fixture')
        import ctypes
        notify = ctypes.windll.user32.NotifyWinEvent
        notify.argtypes = (ctypes.c_uint, ctypes.c_void_p, ctypes.c_long, ctypes.c_long)
        for change in ('selection', 'caption', 'cancel'):
            windows[0].setWindowTitle('Current')
            spin(.15)
            panel.update_status('work', '…')
            panel.update_status('done', text, scope=within, source=(source, 'Current'))
            spin(.25)
            assert panel.isVisible() and 'Финал' in panel.words and len(desk_ui._sinks) == 1
            if change == 'caption':
                windows[0].setWindowTitle('Replaced')
            elif change == 'cancel':
                panel.interrupt()
            else:
                # Synthetic accessibility event. The window and title stay the same.
                notify(0x8006, hwnd, -4, 1)
            spin(.25)
            assert within() and not panel.isVisible() and not panel.words and not desk_ui._sinks
            print('Observed scoped', change, 'clear', flush=True)
        # A scripted negative click in the real Windows platform plugin.
        # This panel has neither a capture callback nor an input executor.
        cancelled, decisions = [], []
        panel.cancel = lambda: cancelled.append(True)
        panel.busy = panel.keys.listening = True
        panel.confirm('Inert', 'Synthetic operation', decisions.append)
        spin(.1)
        assert panel.prompt and panel.prompt.isVisible() and within()
        panel.prompt.no.click()
        spin(.1)
        assert decisions == [False] and cancelled == [True]
        assert not panel.busy and not panel.keys.listening and panel.prompt is None
        print('Observed explicit decline revoke live gesture', flush=True)
    finally:
        if panel:
            panel.shutdown()
        for window in windows:
            window.close()
        lock.Close()
    print('Released local notification registration',flush=True)


if __name__ == '__main__':
    root = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
    exe = root/'.local/py/python.exe'
    if Path(sys.executable).resolve() != exe:
        raise SystemExit(subprocess.call([exe,'-I','-B','-X','utf8',__file__,root],timeout=30))
    exercise(root)
