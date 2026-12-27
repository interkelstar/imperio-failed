"""Launch the double-click entry point. Close only this check's disposable Chrome."""
from pathlib import Path
import os
import re
import subprocess
import time

import psutil
import pywin32_bootstrap
import win32gui
import win32event
import win32api

from focus import owner
from next_startup_check import NetworkCheck


def _browser(host, page):
    for proc in host.children():
        try:
            if proc.name().lower() == 'chrome.exe':
                args = proc.cmdline()
                if (page in args and '--remote-debugging-pipe' in args and
                        any(s.startswith('--user-data-dir=') and 'ImperioNext-' in s for s in args)):
                    return proc
        except psutil.NoSuchProcess:
            continue
    return None


def _exercise(host, started, page):
    expected = re.search(r'<title>([^<]+)</title>', page.read_text(encoding='utf-8'))[1]
    title = re.compile(re.escape(expected) + r' · 0/[1-9]\d*\b')
    while time.monotonic() - started < 75:
        assert host.is_running(), 'Prototype exited during startup'
        chrome = _browser(host, page.as_uri())
        hwnd = win32gui.GetForegroundWindow()
        if chrome and owner(hwnd) == chrome.pid and title.match(win32gui.GetWindowText(hwnd)):
            print('Try-Next.cmd opened the local page in', round(time.monotonic()-started, 2), 's', flush=True)
            time.sleep(2)
            assert chrome.is_running() and owner(hwnd) == chrome.pid
            assert hwnd == win32gui.GetForegroundWindow()
            children = host.children()
            win32gui.PostMessage(hwnd, 0x10, 0, 0)
            host.wait(18)
            assert not any(p.is_running() for p in children), 'Child still running'
            print('Window closed. Host and child processes exited.', flush=True)
            return
        time.sleep(.1)
    raise RuntimeError('No isolated browser appeared')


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
    try:
        with NetworkCheck(host):
            _exercise(host, started, root/'src/next_page.html')
    finally:
        # A failed startup can leave a warning dialog instead of a browser.
        # Restrict failure cleanup to the verified child process tree.
        if host.is_running():
            children = host.children(recursive=True)
            for proc in [host, *children]:
                try:
                    if proc.is_running():
                        proc.terminate()
                except psutil.NoSuchProcess:
                    pass
            psutil.wait_procs([host, *children], timeout=5)


if __name__ == '__main__':
    launch()
