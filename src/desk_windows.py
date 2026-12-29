"""Windows navigation. No executable, argument, URI or shortcut comes from the model."""
import ctypes as c
from ctypes import wintypes as w
from functools import lru_cache
import os
from pathlib import Path
import subprocess
from time import sleep, monotonic
from typing import NamedTuple

import pywin32_bootstrap
import win32api
import win32gui
import psutil
from comtypes import COMMETHOD, GUID, IUnknown, CoCreateInstance

from desk_access import Window, Changed, Refused, Scene, U, user, owner, clean, label, require_focus
from desk_actions import Result, guard

# Operating-system capabilities, identified by Windows names. Deliberately
# exclude terminals, document arguments, arbitrary associations and file paths.
WINDOWS = Path(os.environ['SystemRoot'])
APPS = {
    'File Explorer': ('explorer.exe', '::{20D04FE0-3AEA-1069-A2D8-08002B30309D}'),
    'Calculator': ('calculatorapp.exe', ''),
    'Notepad': ('notepad.exe', ''),
    'Paint': ('mspaint.exe', ''),
    'Character Map': ('charmap.exe', ''),
    'Snipping Tool': ('snippingtool.exe', ''),
    'Clock': ('time.exe', ''),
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

# Windows 11 application identities from the built-in AppX manifests. A
# process name alone (or an unrelated protocol handler) is not an identity.
FAMILIES = {
    'calculatorapp.exe': 'Microsoft.WindowsCalculator_8wekyb3d8bbwe',
    'time.exe': 'Microsoft.WindowsAlarms_8wekyb3d8bbwe',
    'notepad.exe': 'Microsoft.WindowsNotepad_8wekyb3d8bbwe',
    'mspaint.exe': 'Microsoft.Paint_8wekyb3d8bbwe',
    'snippingtool.exe': 'Microsoft.ScreenSketch_8wekyb3d8bbwe',
}
SYSTEM_IMAGES = {
    'explorer.exe': WINDOWS / 'explorer.exe',
    'charmap.exe': WINDOWS / 'System32/charmap.exe',
    'applicationframehost.exe': WINDOWS / 'System32/ApplicationFrameHost.exe',
    'systemsettings.exe': WINDOWS / 'ImmersiveControlPanel/SystemSettings.exe',
}


class ActivationManager(IUnknown):
    _iid_ = GUID('{2e941141-7f97-4756-ba1d-9decde894a3d}')
    _methods_ = [COMMETHOD([], c.HRESULT, 'ActivateApplication',
                           (['in'], w.LPCWSTR, 'app'), (['in'], w.LPCWSTR, 'args'),
                           (['in'], w.DWORD, 'options'), (['out'], c.POINTER(w.DWORD), 'pid'))]


KERNEL = c.WinDLL('kernel32')
KERNEL.OpenProcess.restype = w.HANDLE
KERNEL.OpenProcess.argtypes = w.DWORD, w.BOOL, w.DWORD
KERNEL.CloseHandle.argtypes = w.HANDLE,
KERNEL.GetPackageFamilyName.argtypes = w.HANDLE, c.POINTER(w.UINT), w.LPWSTR


def package(pid):
    handle = KERNEL.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ''
    try:
        family = c.create_unicode_buffer(256)
        size = w.UINT(len(family))
        if KERNEL.GetPackageFamilyName(handle, c.byref(size), family) == 0:
            return family.value
        return ''
    finally:
        KERNEL.CloseHandle(handle)


def identity(pid, executable):
    try:
        path = Path(psutil.Process(pid).exe())
        if executable in FAMILIES:
            return path.name.lower() == executable and package(pid) == FAMILIES[executable]
        return path == SYSTEM_IMAGES.get(executable)
    except (OSError, psutil.Error):
        return False


def hosts(window, executable, pid=None):
    if window.app == executable:
        return ((not pid or window.pid == pid) and identity(window.pid, executable)
                and (executable != 'explorer.exe' or window.kind == 'CabinetWClass'))
    if (window.kind != 'ApplicationFrameWindow' or
            not identity(window.pid, 'applicationframehost.exe')):
        return False
    children = set()
    win32gui.EnumChildWindows(window.hwnd, lambda h, _: children.add(owner(h)), None)
    return any(child and (not pid or child == pid) and identity(child, executable)
               for child in children if child != window.pid)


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
        name, complete = label(win32gui.GetWindowText(h), 192)
        if name and complete:
            rows.append((win, name))
    win32gui.EnumWindows(visit, None)
    return rows


def launch(name, before_dispatch):
    """Return the process ID where Windows gives us one. Never launch via PATH."""
    exe, suffix = ADDRESS[name]
    if exe in FAMILIES:
        manager = CoCreateInstance(GUID('{45BA127D-10A8-46EA-8AB7-56EA9078943C}'),
                                   interface=ActivationManager)
        before_dispatch()
        pid = manager.ActivateApplication(FAMILIES[exe]+'!App', None, 0)
        if not pid:
            raise Refused('Не удалось проверить запуск')
        return pid
    before_dispatch()
    if exe == 'explorer.exe':
        # The launcher hands off to the desktop shell in a different process.
        subprocess.Popen([str(SYSTEM_IMAGES[exe]), suffix])
    elif exe == 'systemsettings.exe':
        os.startfile(suffix)
    else:
        return subprocess.Popen([str(SYSTEM_IMAGES[exe])]).pid


def candidates(exe, pid=None):
    """Identify launch destinations without ever reading background window text."""
    matches = set()

    def visit(h, _):
        if not win32gui.IsWindowVisible(h) or win32gui.GetWindow(h, 4):
            return
        try:
            window = Window.identify(h)
            if hosts(window, exe, pid):
                matches.add(window)
        except (Refused, win32gui.error):
            pass

    win32gui.EnumWindows(visit, None)
    return matches


def destination(previous, matches, exe):
    # Multiple documents can share a PID. Prefer a single new top-level
    # window. A shell hand-off may only target a newly created folder.
    created = matches - previous
    if len(created) == 1:
        return next(iter(created))
    if (not created and len(matches) == 1 and exe != 'explorer.exe'
            and len(previous) == 1):
        return next(iter(matches))


def explorer_home(window):
    """Validate the namespace of one newly created shell frame, never its title."""
    if window.kind != 'CabinetWClass' or window.app != 'explorer.exe':
        return False
    try:
        from comtypes.client import CreateObject
        # A shell process can own many documents and multiple tabs can share
        # a frame. Do not query a path on any other window or a multi-tab frame.
        shell = CreateObject('Shell.Application', dynamic=True)
        views = shell.Windows()
        matches = []
        for i in range(views.Count):
            view = views.Item(i)
            if view and int(view.HWND) == window.hwnd:
                matches.append(view)
        if len(matches) != 1:
            return False
        path = matches[0].Document.Folder.Self.Path
        return (path.casefold() == APPS['File Explorer'][1].casefold()
                and Window.identify(window.hwnd) == window)
    except Exception:
        # A shell handoff is not an authoritative destination on error.
        return False


@lru_cache(maxsize=1)
def settings_index():
    """Read system resource identifiers, never preferences or user values."""
    from xml.etree import ElementTree
    pages, owners = {}, {}
    folder = WINDOWS / 'ImmersiveControlPanel/Settings'
    for path in folder.glob('AllSystemSettings_*.xml'):
        try:
            tree = ElementTree.parse(path)
        except (ElementTree.ParseError, OSError):
            continue
        for row in tree.iter('Path'):
            page = row.findtext('PageID')
            if not page:
                continue
            for uri in (row.findtext('PolicyIds') or '').split(';'):
                if uri in PAGES:
                    pages.setdefault(uri, set()).add(page)
            setting = row.findtext('SettingID')
            if setting:
                owners.setdefault(setting, set()).add(page)
    return pages, owners


# The Windows policy groups nested URIs under the same resource ID. Only
# the root URI is confirmed by seeing the parent. Subpages need their own
# independent evidence, which is not exposed on every Windows build.
PAGE_ROOTS = {
    'SettingsPagePCSystemDisplay': 'display',
    'SettingsPagePowerAndBattery': 'powersleep',
    'SettingsPageAudio': 'sound',
    'SettingsPageRestoreMusUpdate': 'windowsupdate',
}


def page_matches(uri, markers):
    """A navigation link or a partial ID cannot establish the active page."""
    pages, owners = settings_index()
    targets = pages.get(uri, set())
    if len(targets) != 1:
        return False
    root = PAGE_ROOTS.get(next(iter(targets)))
    if root and uri != root:
        return False
    controls, container = set(), False
    for name, role, selected in markers:
        if name in targets and (selected or role in (U.UIA_GroupControlTypeId, U.UIA_PaneControlTypeId,
                                                     U.UIA_DocumentControlTypeId)):
            container = True
        if (owners.get(name) == targets and role not in (
                U.UIA_HyperlinkControlTypeId, U.UIA_ButtonControlTypeId, U.UIA_ListItemControlTypeId,
                U.UIA_MenuItemControlTypeId, U.UIA_TabItemControlTypeId)):
            controls.add(name)
    shared = [k for k, ids in pages.items() if ids == targets]
    if len(shared) > 1 and not root:
        # Distinguish aliases of one page by an actual indexed setting on it.
        return any(uri.replace('-', '') in name.replace('_', '').casefold() for name in controls)
    return container or len(controls) >= 2


def markers(access, window):
    """One UIA call for visible IDs and roles, without reading labels or values."""
    if not window.valid():
        raise Changed()
    api = access.api
    cache = api.CreateCacheRequest()
    for prop in (U.UIA_AutomationIdPropertyId, U.UIA_ControlTypePropertyId,
                 U.UIA_SelectionItemIsSelectedPropertyId):
        cache.AddProperty(prop)
    visible = api.CreatePropertyCondition(U.UIA_IsOffscreenPropertyId, False)
    root = api.ElementFromHandle(window.hwnd)
    rows = root.FindAllBuildCache(U.TreeScope_Descendants, api.CreateAndCondition(access.filter, visible), cache)
    for n in range(min(rows.Length, 1800)):
        el = rows.GetElement(n)
        selected = el.GetCachedPropertyValue(U.UIA_SelectionItemIsSelectedPropertyId)
        yield el.CachedAutomationId, el.CachedControlType, selected is True


def try_focus(access, dest, source, valid, title='', *, shell=False, placement=None):
    """Revalidate after the potentially blocking provider lookup."""
    guard(valid, source)
    element = access.api.ElementFromHandle(dest.hwnd)
    if (Window.identify(dest.hwnd) != dest or shell and not explorer_home(dest) or
            title and label(win32gui.GetWindowText(dest.hwnd), 192) != (title, True)):
        raise Changed()
    if placement is not None and _placement(dest.hwnd) != placement:
        raise Changed()
    guard(valid, source)
    element.SetFocus()


_SIZE = {'minimize': 6, 'maximize': 3, 'restore': 9}
_NORMAL, _ICONIC, _MAXIMIZED = 1, 2, 3  # WINDOWPLACEMENT.showCmd


class _Placement(NamedTuple):
    flags: int
    state: int
    minimum: tuple
    maximum: tuple
    normal: tuple
    monitor: tuple


class _Minimized(NamedTuple):
    window: Window
    placement: _Placement
    previous: int


def _placement(hwnd):
    """Keep placement, monitor and screen rectangles in their own coordinate systems."""
    handle = win32api.MonitorFromWindow(hwnd, 0)  # No nearest-screen substitution.
    if not handle:
        raise Changed()
    info = win32api.GetMonitorInfo(handle)
    dpi = user.GetDpiForWindow(w.HWND(hwnd))
    flags, state, minimum, maximum, normal = win32gui.GetWindowPlacement(hwnd)
    if (not dpi or not info.get('Device') or state not in (_NORMAL, _ICONIC, _MAXIMIZED)
            or normal[0] >= normal[2] or normal[1] >= normal[3]
            or bool(win32gui.IsIconic(hwnd)) != (state == _ICONIC)
            or state != _ICONIC and bool(user.IsZoomed(w.HWND(hwnd))) != (state == _MAXIMIZED)):
        raise Changed()
    monitor = int(handle), info['Device'], info['Monitor'], info['Work'], dpi
    return _Placement(flags, state, minimum, maximum, normal, monitor)


def _arrival(hwnd, earlier, expected):
    now = _placement(hwnd)
    if (now.monitor != earlier.monitor or now.normal != earlier.normal
            or expected is not None and now.state != expected
            or expected is None and now.state == _ICONIC):
        raise Changed()
    return now


class _SizeFrame(NamedTuple):
    caption: str
    rect: tuple
    placement: _Placement
    ownership: tuple


def size_frame(scene, action):
    """Non-transferable native preconditions, including the state before minimize."""
    from desk_expand import _no_popup
    win, op = scene.window, action.op
    if (op not in _SIZE or action.window != win or action.item is not None
            or action.parent is not None or action.value or action.after_visit
            or action.visible_source is not None or scene.private or scene.incomplete):
        raise Changed()
    require_focus(win)
    hwnd = win.hwnd
    if (user.GetForegroundWindow() != hwnd or Window.identify(hwnd) != win
            or user.GetAncestor(hwnd, 2) != hwnd):
        raise Changed()
    ownership = _no_popup(win)
    style = win32gui.GetWindowLong(hwnd, -16)
    if (not style & (0x20000 if op == 'minimize' else 0x10000)
            or win.kind in ('Progman', 'WorkerW', 'Shell_TrayWnd')):
        raise Refused('Окно не поддерживает это действие')
    raw = win32gui.GetWindowText(hwnd)
    if not scene.title or label(raw, 192) != (scene.title, True) or win32gui.IsIconic(hwnd):
        raise Changed()
    rect = win32gui.GetWindowRect(hwnd)
    if rect[0] >= rect[2] or rect[1] >= rect[3]:
        raise Changed()
    placement = _placement(hwnd)
    if placement.state == _ICONIC:
        raise Changed()
    zoomed = placement.state == _MAXIMIZED
    if op != 'minimize' and zoomed == (op == 'maximize'):
        # A state that already holds cannot prove an asynchronous transition.
        raise Refused('Окно уже развёрнуто' if zoomed else 'Окно уже обычного размера')
    require_focus(win)
    return _SizeFrame(raw, rect, placement, ownership)


def operate(access, before, action, valid, active, transition, issued, attempting=lambda: None):
    win, op, kind = before.window, action.op, action.value
    guard(valid, win)
    dest = None
    if op == 'launch':
        if kind not in ADDRESS:
            raise Refused('Приложение недоступно')
        exe = ADDRESS[kind][0]
        previous = candidates(exe)
    elif op == 'switch':
        dest = action.window
        if not dest or (dest, kind) not in inventory() or Window.identify(dest.hwnd) != dest:
            raise Changed()
        prior = _placement(dest.hwnd)
        expected = prior.state
        receipt = getattr(access, '_last_minimize', None)
        if prior.state == _ICONIC:
            # SW_RESTORE lets Windows recover the pre-minimize state. Zero
            # placement flags do not tell us that the window was normal.
            expected = _MAXIMIZED if prior.flags & 2 else None  # WPF_RESTORETOMAXIMIZED
            if isinstance(receipt, _Minimized) and receipt.window == dest:
                if receipt.placement != prior or expected is not None and expected != receipt.previous:
                    raise Changed()
                expected = receipt.previous
    elif op in _SIZE:
        initial = size_frame(before, action)
    else:
        raise Refused('Действие недоступно')
    if op not in _SIZE and before.title and clean(win32gui.GetWindowText(win.hwnd)) != before.title:
        raise Changed()
    guard(valid, win)
    resize = op in ('restore','maximize')
    def before_dispatch():
        # Leave focus monitoring active through COM construction and window
        # lookup. Only the actual handoff may change the foreground.
        guard(valid, win)
        if transition and op == 'launch':
            transition(True)
        guard(valid, win)
        if issued:
            issued()
        guard(valid, win)
        if op in _SIZE:
            # Keep focus monitoring live throughout the last UIA snapshot.
            # Only minimising the window can legitimately transfer focus.
            if op == 'minimize' and transition:
                transition(True)
                guard(valid, win)
            # issued includes the final UIA review on the observing worker.
            # Recheck native state after all callbacks and provider calls.
            if size_frame(before, action) != initial:
                raise Changed()
            guard(valid, win)
        if op != 'switch':
            attempting()
    if op == 'launch':
        try:
            pid = launch(kind, before_dispatch)
        except InterruptedError:
            raise
        except OSError:
            raise Refused('Не удалось запустить приложение') from None
    elif op == 'switch':
        before_dispatch()
        if transition:
            transition(True)
        guard(valid, win)
        if (Window.identify(dest.hwnd) != dest
                or label(win32gui.GetWindowText(dest.hwnd), 192) != (kind, True)
                or _placement(dest.hwnd) != prior):
            raise Changed()
        guard(valid, win)
        attempting()
        if prior.state == _ICONIC:
            if not user.ShowWindowAsync(w.HWND(dest.hwnd), 9):
                raise Refused('Не удалось восстановить окно')
        else:
            user.SetForegroundWindow(w.HWND(dest.hwnd))
    else:
        before_dispatch()
        if not user.ShowWindowAsync(w.HWND(win.hwnd), _SIZE[op]):
            raise Refused('Не удалось изменить окно')

    started = monotonic()
    attempted = False
    page = kind.split(' / ')[1] if op == 'launch' and kind.startswith('Settings / ') else ''
    shell = op == 'launch' and exe == 'explorer.exe'
    while active() and monotonic() - started < 6:
        sleep(.04)
        if not active():
            raise InterruptedError
        h = user.GetForegroundWindow()
        if not h:
            continue
        if op == 'minimize':
            if owner(win.hwnd) != win.pid:
                raise Changed()
            if h != win.hwnd and win32gui.IsIconic(win.hwnd):
                placed = _arrival(win.hwnd, initial.placement, _ICONIC)
                # This one apartment-local receipt can only veto an incorrect
                # restoration. It carries no title or activation authority.
                access._last_minimize = _Minimized(win, placed, initial.placement.state)
                # The OS-selected successor is opaque. Never inspect it.
                return Result(Scene(Window.identify(h), '', (), monotonic()))
            continue
        if resize:
            if h != win.hwnd or not win.valid() or win32gui.IsIconic(win.hwnd):
                raise Changed()
            placed = _placement(win.hwnd)
            if placed.state == (_MAXIMIZED if op == 'maximize' else _NORMAL):
                if placed.normal != initial.placement.normal or placed.monitor != initial.placement.monitor:
                    raise Changed()
                scene = access.snapshot(win)
                guard(active, win)
                if (scene.window != win or scene.title != before.title or scene.private
                        or win32gui.GetWindowText(win.hwnd) != initial.caption or _placement(win.hwnd) != placed):
                    raise Changed()
                return Result(scene)
            continue
        elapsed = monotonic() - started
        if h == win.hwnd and not (page and win in previous):
            if elapsed > .45 and not attempted and valid() and win.valid():
                target = (dest if op == 'switch' else
                          destination(previous, candidates(exe, pid) - previous, exe))
                if target and (not shell or explorer_home(target)):
                    if dest and win32gui.IsIconic(dest.hwnd):
                        continue
                    placement = _arrival(dest.hwnd, prior, expected) if dest else None
                    attempted = True
                    try_focus(access, target, win, valid, kind if op == 'switch' else '',
                              shell=shell, placement=placement)
            continue
        focus = Window.identify(h)
        if op == 'switch':
            if dest != focus or label(win32gui.GetWindowText(h), 192) != (kind, True):
                raise Changed()
            placed = _arrival(h, prior, expected)
        else:
            if focus != destination(previous, candidates(exe, pid), exe):
                # An authenticated frame can precede its app's child HWND.
                if (elapsed < .55 and focus.kind == 'ApplicationFrameWindow'
                        and identity(focus.pid, 'applicationframehost.exe')):
                    continue
                raise Changed()
        if shell and not explorer_home(focus):
            if elapsed < 1.5:
                continue
            raise Changed()
        if not active() or not focus.valid():
            raise Changed()
        scene = access.snapshot(focus)
        if op == 'switch' and (scene.window != dest or scene.title != kind or
                Window.identify(h) != dest or label(win32gui.GetWindowText(h), 192) != (kind, True)
                or _placement(h) != placed or not active() or not focus.valid()):
            raise Changed()
        if op == 'switch' and isinstance(receipt, _Minimized) and receipt.window == dest:
            access._last_minimize = None
        if shell and (not explorer_home(focus) or not active() or not focus.valid()):
            raise Changed()
        if page:
            matched = not scene.private and page_matches(page, markers(access, focus))
            if not focus.valid() or not active():
                raise Changed()
            if not matched:
                if elapsed < 5.3:
                    sleep(.18)
                    continue
                return Result(scene, 'Параметры открыты · раздел не подтверждён', verified=False)
        return Result(scene)
    if not active():
        raise InterruptedError
    raise Refused('Не удалось проверить окно')
