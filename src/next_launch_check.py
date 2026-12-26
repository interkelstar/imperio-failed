"""Launch the double-click entry point. Close only its own disposable Chrome window."""
from pathlib import Path
import os
import subprocess
import time

import psutil
import pywin32_bootstrap
import win32gui
import win32event
import win32api

from focus import owner


def launch():
    # An existing input owner would show a modal dialog. Do not disturb it.
    mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    occupied = win32api.GetLastError() == 183
    mutex.Close()
    if occupied:
        raise RuntimeError('Another Imperio instance owns the input')
    root = Path(__file__).resolve().parents[1]
    started = time.monotonic()
    process = subprocess.Popen([os.environ['ComSpec'], '/d', '/c', 'Try-Next.cmd'], cwd=root,
                               creationflags=subprocess.CREATE_NO_WINDOW)
    assert process.wait(6) == 0
    expected = root / '.local/py/pythonw.exe'
    candidates = [p for p in psutil.process_iter(['name','ppid'])
                  if p.info['ppid'] == process.pid and p.info['name'].lower() == 'pythonw.exe'
                  and Path(p.exe()) == expected and p.cmdline()[-1] == r'src\next_app.py']
    assert len(candidates) == 1, 'Expected one new prototype host'
    host = candidates[0]
    while time.monotonic() - started < 45:
        assert host.is_running(), 'Prototype exited during startup'
        children = host.children()
        chrome = [p for p in children if p.name() == 'chrome.exe' and
                  '--remote-debugging-pipe' in p.cmdline() and
                  any(s.startswith('--user-data-dir=') and 'ImperioNext-' in s for s in p.cmdline())]
        h = win32gui.GetForegroundWindow()
        if len(chrome) == 1 and owner(h) == chrome[0].pid and win32gui.GetWindowText(h).startswith('Imperio · 0'):
            print('Try-Next.cmd opened the local page in', round(time.monotonic()-started, 2), 's', flush=True)
            time.sleep(2)
            assert chrome[0].is_running() and owner(h) == chrome[0].pid
            assert h == win32gui.GetForegroundWindow()
            win32gui.PostMessage(h, 0x10, 0, 0)
            host.wait(12)
            assert not any(p.is_running() for p in children)
            print('Window closed. Host, Chrome and speech worker exited.', flush=True)
            return
        time.sleep(.1)
    raise RuntimeError('No isolated browser appeared')


if __name__ == '__main__':
    launch()
