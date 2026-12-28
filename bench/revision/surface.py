"""Exercise the native desktop result surface with two synthetic Qt windows."""
from pathlib import Path
import subprocess
import sys
import time


def exercise(root):
    import pywin32_bootstrap
    import win32gui, win32api, win32event
    from PySide6.QtWidgets import QApplication, QLabel
    import desk_ui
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
