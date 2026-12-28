"""Exercise the window bridge with isolated data, never closing a pre-existing window."""
from pathlib import Path
import tempfile
import subprocess
from time import sleep, monotonic
from uuid import uuid4

import pywin32_bootstrap
import win32gui
import psutil

from desk_access import Access, Window, owner
from desk_actions import execute, Action
from desk_windows import WINDOWS, hosts
from check_desktop_browser import Browser


def close_owned(w):
    if owner(w.hwnd) == w.pid:
        win32gui.PostMessage(w.hwnd, 0x10, 0, 0)


def test():
    a = Access()
    initial = set()
    win32gui.EnumWindows(lambda h, _: initial.add(h), None)
    if any((p.info['name'] or '').lower() == 'calculatorapp.exe'
           for p in psutil.process_iter(['name'])):
        raise RuntimeError('Calculator already in use')
    with tempfile.TemporaryDirectory(prefix='ImperioWindow-') as name, Browser() as b:
        directory = Path(name)/('RiverFind'+uuid4().hex[:8])
        directory.mkdir()
        (directory/'Bridge.txt').write_text('Synthetic chapter')
        (directory/'Canyon.txt').write_text('Synthetic guide')
        subtree = None
        calc = None
        try:
            def fixture():
                nonlocal subtree
                subprocess.Popen([str(WINDOWS/'explorer.exe'), str(directory)])
                deadline = monotonic()+4
                while monotonic()<deadline:
                    sleep(.12)
                    h = win32gui.GetForegroundWindow()
                    if h not in initial and h and win32gui.GetClassName(h) == 'CabinetWClass':
                        if directory.name in win32gui.GetWindowText(h):
                            subtree = Window.active()
                            break
                assert subtree and hosts(subtree, 'explorer.exe'), 'Folder did not come forward'
                sleep(.25)
            fixture()
            s = a.snapshot(subtree)
            assert all(any(i.name.startswith(n) for i in s.items) for n in ('Canyon', 'Bridge'))
            print('Explorer fixture visible', flush=True)
            def run(op, **kwargs):
                nonlocal s
                t = monotonic()
                result = execute(a, s, Action(op, **kwargs), lambda: True, lambda: True)
                s = result.scene
                print(op, int(1000*(monotonic()-t)), result.verified, flush=True)
                assert result.verified
                sleep(.24)
                if s.items:
                    s = a.snapshot(s.window)
                return s
            run('switch', window=b.window, value=b.title())
            assert b.window.valid()
            run('maximize')
            assert win32gui.GetWindowPlacement(b.hwnd)[1] == 3
            run('restore')
            assert win32gui.GetWindowPlacement(b.hwnd)[1] == 1
            run('minimize')
            assert win32gui.IsIconic(b.hwnd) and not s.items and subtree.valid()
            calc = run('launch', value='Calculator').window
            assert calc.hwnd not in initial and hosts(calc, 'calculatorapp.exe')
            run('switch', window=b.window, value=b.title())
            assert b.window.valid()
        finally:
            if calc and calc.hwnd not in initial and hosts(calc, 'calculatorapp.exe'):
                close_owned(calc)
            if subtree and directory.name in win32gui.GetWindowText(subtree.hwnd):
                close_owned(subtree)
            sleep(.4)


if __name__ == '__main__':
    test()
