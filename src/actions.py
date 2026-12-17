"""Fixed Windows capabilities. Treat filenames exclusively as data."""
import ctypes as c
from pathlib import Path
import os
import stat
import unicodedata
import uuid
import subprocess

def known(guid):
    ptr = c.c_wchar_p()
    hr = c.windll.shell32.SHGetKnownFolderPath(uuid.UUID(guid).bytes_le, 0, None, c.byref(ptr))
    if hr:
        raise OSError("Known folder unavailable")
    try:
        path = Path(ptr.value)
        if path.drive.startswith('\\\\') or c.windll.kernel32.GetDriveTypeW(path.anchor) != 3:
            raise OSError("Local fixed drive required")
        return path
    finally:
        c.windll.ole32.CoTaskMemFree(ptr)

def downloads():
    return known('374DE290-123F-4565-9164-39C4925E467B')

def files(folder, pdf=False):
    items = []
    for path in folder.iterdir():
        if any(unicodedata.category(ch) in ('Cf','Cc') for ch in path.name):
            continue
        if pdf and path.suffix.casefold() != '.pdf':
            continue
        try:
            s = path.lstat()
        except OSError:
            continue
        if not stat.S_ISREG(s.st_mode) or s.st_file_attributes & (0x400|0x1000|2|4):
            continue
        items.append((-s.st_mtime_ns,path.name.casefold(),path,s.st_ino,s.st_size))
    return sorted(items)

def dispatch(action):
    if action in ('calculator','notepad','explorer'):
        exe = {'calculator':'System32/calc.exe','notepad':'System32/notepad.exe','explorer':'explorer.exe'}[action]
        subprocess.Popen([str(Path(os.environ['SystemRoot'])/exe)])
    elif action in ('bluetooth','settings'):
        os.startfile('ms-settings:bluetooth' if action=='bluetooth' else 'ms-settings:')
    else:
        folder = {'downloads':downloads,
                  'desktop':lambda:known('B4BFCC3A-DB2C-424C-B029-7FE99A87C641'),
                  'documents':lambda:known('FDD39AD0-238F-46AF-ADB4-6C85480369C7')}[action]()
        os.startfile(folder)
        return folder

WINDOW_ACTIONS = {'maximize':3, 'restore':9, 'minimize':6}

def change_window(hwnd, action):
    u = c.windll.user32
    handle = c.c_void_p(hwnd)
    if not hwnd or hwnd != u.GetForegroundWindow() or not u.IsWindowVisible(handle):
        raise OSError()
    style = u.GetWindowLongW(handle,-16)
    required = 0x20000 if action=='minimize' else 0x10000
    if not style & required or not u.ShowWindowAsync(handle,WINDOW_ACTIONS[action]):
        raise OSError()

def window_matches(hwnd, action):
    u = c.windll.user32
    h = c.c_void_p(hwnd)
    return bool(u.IsWindow(h) and {
        'maximize':u.IsZoomed(h), 'minimize':u.IsIconic(h),
        'restore':not u.IsZoomed(h) and not u.IsIconic(h)
    }[action])

def folder_visible(path):
    import pywin32_bootstrap
    import pythoncom
    import win32com.client
    pythoncom.CoInitialize()
    try:
        for window in win32com.client.Dispatch('Shell.Application').Windows():
            try:
                if Path(window.Document.Folder.Self.Path)==path:
                    return True
            except (AttributeError,pythoncom.com_error):
                continue
        return False
    finally:
        pythoncom.CoUninitialize()

