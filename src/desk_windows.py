"""Windows navigation. No executable, argument, URI or shortcut comes from the model."""
import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import subprocess
from time import sleep, monotonic

import pywin32_bootstrap
import win32gui
import psutil

from desk_access import Window, Changed, Refused, Scene, user, owner, clean
from desk_actions import Result, guard

# Operating-system capabilities, identified by Windows names. Deliberately
# exclude terminals, document arguments, arbitrary associations and file paths.
WINDOWS = Path(os.environ['SystemRoot'])
APPS = {
    'File Explorer': ('explorer.exe', '::{20D04FE0-3AEA-1069-A2D8-08002B30309D}'),
    'Calculator': ('calculatorapp.exe', 'calculator:'),
    'Notepad': ('notepad.exe', ''),
    'Paint': ('mspaint.exe', ''),
    'Character Map': ('charmap.exe', ''),
    'Snipping Tool': ('snippingtool.exe', ''),
    'Clock': ('time.exe', 'ms-clock:'),
    'Windows Settings': ('systemsettings.exe', 'ms-settings:'),
}
# These are OS address identifiers, not utterance templates.
PAGES = ('display', 'display-advanced', 'nightlight', 'sound', 'sound-devices', 'apps-volume',
         'notifications', 'quiethours', 'powersleep', 'batterysaver', 'storagesense',
         'multitasking', 'clipboard', 'about', 'bluetooth', 'connecteddevices', 'printers',
         'mousetouchpad', 'devices-touchpad', 'typing', 'pen', 'autoplay', 'usb',
         'network-status', 'network-wifi', 'network-ethernet', 'network-vpn', 'network-proxy',
         'network-airplanemode', 'network-mobilehotspot', 'personalization-background',
         'colors', 'themes', 'lockscreen', 'fonts', 'personalization-start', 'taskbar',
         'appsfeatures', 'defaultapps', 'startupapps', 'dateandtime', 'regionlanguage',
         'speech', 'gaming-gamebar', 'gaming-gamemode', 'easeofaccess-display',
         'easeofaccess-magnifier', 'easeofaccess-colorfilter', 'easeofaccess-narrator',
         'easeofaccess-keyboard', 'easeofaccess-mouse', 'easeofaccess-closedcaptioning',
         'privacy', 'privacy-microphone', 'privacy-webcam', 'privacy-location',
         'windowsupdate', 'windowsupdate-history', 'troubleshoot')
ADDRESS = {**APPS, **{'Settings / '+p: ('systemsettings.exe', 'ms-settings:'+p) for p in PAGES}}


def hosts(window, executable):
    if window.app == executable:
        return executable != 'explorer.exe' or window.kind == 'CabinetWClass'
    if window.kind != 'ApplicationFrameWindow':
        return False
    children = set()
    win32gui.EnumChildWindows(window.hwnd, lambda h, _: children.add(owner(h)), None)
    for pid in children:
        try:
            if psutil.Process(pid).name().lower() == executable:
                return True
        except psutil.Error:
            pass
    return False


def inventory():
    """Only on a spoken request to find a running window. Never inspect a background tree."""
    rows = []
    def visit(h, _):
        if (not win32gui.IsWindowVisible(h) or win32gui.GetWindow(h, 4)
                or win32gui.GetWindowLong(h, -20) & 0x80):
            return
        cloaked = w.DWORD()
        c.windll.dwmapi.DwmGetWindowAttribute(w.HWND(h), 14, c.byref(cloaked), c.sizeof(cloaked))
        if cloaked.value:
            return
        try:
            win = Window.identify(h)
        except Refused:
            return
        name = clean(win32gui.GetWindowText(h), 112)
        if name:
            rows.append((win, name))
    win32gui.EnumWindows(visit, None)
    return rows


def launch(name):
    exe, suffix = ADDRESS[name]
    if exe == 'explorer.exe':
        subprocess.Popen([str(WINDOWS/exe), suffix])
    elif suffix:
        os.startfile(suffix)
    else:
        path = WINDOWS/'System32'/exe
        if not path.is_file():
            raise Refused('Приложение недоступно')
        subprocess.Popen([str(path)])


def new_destination(previous, executable):
    candidates = []
    def visit(h, _):
        if h in previous or not win32gui.IsWindowVisible(h):
            return
        try:
            window = Window.identify(h)
            if hosts(window, executable):
                candidates.append(window)
        except Refused:
            pass
    win32gui.EnumWindows(visit, None)
    if len(candidates) == 1:
        return candidates[0]


def operate(access, before, action, valid, active, transition, issued):
    win, op = before.window, action.op
    kind = action.value
    if op == 'launch' and kind not in ADDRESS:
        raise Refused('Приложение недоступно')
    previous = set()
    if op == 'launch':
        win32gui.EnumWindows(lambda h, _: previous.add(h), None)
    if op == 'switch':
        dest = action.window
        if not dest or (dest, kind) not in inventory():
            raise Changed()
    elif op in ('minimize', 'restore', 'maximize'):
        if (not win32gui.GetWindowLong(win.hwnd, -16) & (0x20000 if op == 'minimize' else 0x10000)
                or win.kind in ('Progman', 'WorkerW', 'Shell_TrayWnd')):
            raise Refused('Окно не поддерживает это действие')
    if before.title and clean(win32gui.GetWindowText(win.hwnd)) != before.title:
        raise Changed()
    guard(valid, win)
    # While an explicit transition settles, do not scope *any* UIA reads to
    # a new window until it matches the intended identity.
    if transition:
        transition(True)
    try:
        guard(valid, win)
        if issued:
            issued()
        if op == 'launch':
            launch(kind)
        elif op == 'switch':
            if win32gui.IsIconic(dest.hwnd):
                user.ShowWindowAsync(w.HWND(dest.hwnd), 9)
            else:
                user.SetForegroundWindow(w.HWND(dest.hwnd))
            if not dest.valid() and win.valid() and valid() and owner(dest.hwnd) == dest.pid:
                access.api.ElementFromHandle(dest.hwnd).SetFocus()
        else:
            user.ShowWindowAsync(w.HWND(win.hwnd), {'minimize': 6, 'maximize': 3, 'restore': 9}[op])
        started = monotonic()
        deadline = started+6.0
        wanted = None
        while active() and monotonic() < deadline:
            sleep(.04)
            h = user.GetForegroundWindow()
            if not h:
                continue
            if op == 'minimize':
                if h != win.hwnd and win32gui.IsIconic(win.hwnd):
                    # An OS-selected successor is opaque. Only an independently
                    # specified launch or a return to the prior window may follow.
                    focus = Window.identify(h)
                    return Result(Scene(focus, '', (), monotonic()))
                continue
            if op in ('restore', 'maximize'):
                if not win.valid():
                    raise Changed()
                if bool(user.IsZoomed(w.HWND(win.hwnd))) == (op == 'maximize'):
                    return Result(access.snapshot(win))
                continue
            if h == win.hwnd and op == 'switch' and dest != win:
                continue
            focus = Window.identify(h)
            if op == 'switch':
                if dest != focus:
                    raise Changed()
            elif not hosts(focus, ADDRESS[kind][0]):
                if (focus == win and not wanted and monotonic()-started > .45 and valid()):
                    wanted = new_destination(previous, ADDRESS[kind][0])
                    if wanted and win.valid() and valid() and owner(wanted.hwnd) == wanted.pid:
                        access.api.ElementFromHandle(wanted.hwnd).SetFocus()
                if focus == win or focus.kind in ('ApplicationFrameWindow', 'Windows.UI.Core.CoreWindow',
                                                  'SplashScreen', 'Shell_TrayWnd'):
                    continue
                raise Changed()
            if not active():
                raise InterruptedError
            scene = access.snapshot(focus)
            if op == 'launch' and kind.startswith('Settings / '):
                # Successful foreground activation alone does not establish a page.
                page = kind.split(' / ')[1].replace('-', '').casefold()
                matched = any(page in ''.join(ch for ch in el.CurrentAutomationId if ch.isalnum()).casefold()
                              for el in tuple(access.refs.values())[:80] if not el.CurrentIsOffscreen)
                if not matched:
                    if deadline-monotonic() > .5:
                        sleep(.18)
                        continue
                    return Result(scene, 'Параметры открыты · раздел не подтверждён', verified=False)
            return Result(scene)
        raise Refused('Не удалось проверить окно')
    finally:
        if transition:
            transition(False)
