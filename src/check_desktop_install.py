"""Independent idle and lifecycle probe. Only addresses the newly launched Imperio process."""
from pathlib import Path
import os
from time import monotonic as now, sleep
import argparse

import psutil
import pywin32_bootstrap
import win32api
import win32event
import win32gui

from desk_access import Access, U, owner, clean

INSTALL = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
START = Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/Imperio.lnk'


def find_host(exe):
    result = []
    for p in psutil.process_iter(['name']):
        if (p.info['name'] or '').lower() == 'imperio.exe':
            if Path(p.exe()).resolve() == exe.resolve():
                result.append(p)
    return result


def detect(pid):
    handles = []
    def visit(h, _):
        if (owner(h) == pid and win32gui.IsWindowVisible(h)
                and win32gui.GetWindowText(h) == 'Настройки Imperio'):
            handles.append(h)
    win32gui.EnumWindows(visit, None)
    if len(handles) == 1:
        return handles[0]


def panel(access, hwnd, pid, label=None):
    if not hwnd or owner(hwnd) != pid or not win32gui.IsWindowVisible(hwnd):
        return False
    root = access.api.ElementFromHandle(hwnd)
    elements = root.FindAllBuildCache(U.TreeScope_Descendants, access.filter, access.cache)
    match = []
    for n in range(elements.Length):
        el = elements.GetElement(n)
        if el.CachedIsOffscreen or clean(el.CachedName) != label:
            continue
        if el.CachedControlType == U.UIA_TextControlTypeId:
            return True
        if el.CachedControlType in (U.UIA_ButtonControlTypeId, U.UIA_CheckBoxControlTypeId) and el.CachedIsEnabled:
            match.append(el)
    if len(match) == 1 and owner(hwnd) == pid:
        el = match[0]
        if label not in ('Приложение', 'Выйти из Imperio'):
            return False
        for pattern, method in [('Invoke', 'Invoke'), ('Toggle', 'Toggle')]:
            if el.GetCachedPropertyValue(getattr(U, 'UIA_Is'+pattern+'PatternAvailablePropertyId')):
                obj = el.GetCurrentPattern(getattr(U, 'UIA_'+pattern+'PatternId'))
                getattr(obj.QueryInterface(getattr(U, 'IUIAutomation'+pattern+'Pattern')), method)()
                return True
    return False


def exercise(root, shortcut, idle):
    mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    occupied = win32api.GetLastError() == 183
    mutex.Close()
    exe = root/'bin/Imperio.exe'
    if occupied or find_host(exe):
        raise RuntimeError('Input owner already running')
    access = Access()
    launch = START if shortcut else exe
    start = now()
    os.startfile(launch)
    hosts = []
    while now()-start < 15:
        hosts = find_host(exe)
        if hosts:
            break
        sleep(.1)
    if len(hosts) != 1:
        raise RuntimeError('Windowed host startup failed')
    host = hosts[0]
    descendants = set()
    seen = set()
    idle_cpu = None
    samples = 0
    rss = 0
    usage = {}
    last_rss = 0
    def alive():
        nonlocal samples, rss, last_rss
        if not host.is_running():
            raise RuntimeError('Unexpected host termination')
        children = host.children(recursive=True)
        descendants.update(children)
        samples += 1
        used = 0
        for p in [host]+children:
            try:
                image = Path(p.exe())
                # Windows creates an invisible console host even under
                # CREATE_NO_WINDOW. Do not admit unrelated external helpers.
                if (not image.is_relative_to(root)
                        and image != Path(os.environ['SystemRoot'])/'System32/conhost.exe'):
                    raise AssertionError('External executable dependency')
                used += p.memory_info().rss
                usage[p] = sum(p.cpu_times()[:2])
                for c in p.net_connections('inet'):
                    for pair in (c.laddr, c.raddr):
                        if pair and pair.ip not in ('127.0.0.1', '::1'):
                            raise AssertionError('Non-loopback endpoint')
                    seen.add(c.status)
            except psutil.NoSuchProcess:
                pass
        last_rss = used//1024**2
        rss = max(rss, last_rss)
        return children
    def cpu():
        # Retain the last sample from retired workers across a standby
        # transition. Subtracting a new process set could give a negative CPU.
        alive()
        return sum(usage.values())
    def wait_for(check, seconds=8):
        limit = now()+seconds
        while now() < limit:
            alive()
            if check():
                return
            sleep(.16)
        raise TimeoutError('No verified response from installed app')
    try:
        wait_for(lambda: any(p.name() == 'llama-server.exe' for p in host.children()), 48)
        os.startfile(exe)
        wait_for(lambda: detect(host.pid))
        hwnd = detect(host.pid)
        wait_for(lambda: panel(access, hwnd, host.pid, 'Готов к работе'), 65)
        print('ready via', 'shortcut' if shortcut else 'exe', round(now()-start, 2), 's', flush=True)
        assert len(find_host(exe)) == 1
        before = cpu()
        t = now()
        off = None
        while now()-t < idle:
            sleep(.4)
            group = alive()
            if off is None and not any(p.is_running() and p.name() == 'llama-server.exe' for p in group):
                off = round(now()-t, 2)
        idle_cpu = (cpu()-before)/(now()-t)*100/psutil.cpu_count()
        print('idle cpu %', round(idle_cpu, 3), 'rss sum max MiB', rss, 'samples', samples,
              'last MiB', last_rss, 'model unloaded s', off, 'loopback states', sorted(seen), flush=True)
    finally:
        if host.is_running():
            if not detect(host.pid):
                os.startfile(exe)
            wait_for(lambda: detect(host.pid))
            hwnd = detect(host.pid)
            if not panel(access, hwnd, host.pid, 'Приложение'):
                raise RuntimeError('Installed settings unavailable')
            sleep(.4)
            if not panel(access, hwnd, host.pid, 'Выйти из Imperio'):
                raise RuntimeError('Could not invoke installed exit button')
            code = host.wait(15)
            assert not code, code
        assert not any(p.is_running() for p in descendants)
        print('closed', len(descendants), 'children', flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, default=INSTALL)
    p.add_argument('--shortcut', action='store_true')
    p.add_argument('--idle', type=float, default=8)
    a = p.parse_args()
    exercise(a.root, a.shortcut, a.idle)
