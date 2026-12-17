"""Foreground scope is a top-level window, not the entire application."""
import ctypes as c
from ctypes import wintypes as w

user=c.windll.user32
user.GetForegroundWindow.restype=w.HWND
user.GetAncestor.argtypes=(w.HWND,w.UINT)
user.GetAncestor.restype=w.HWND
user.GetWindowThreadProcessId.argtypes=(w.HWND,c.POINTER(w.DWORD))
user.GetWindowThreadProcessId.restype=w.DWORD
GA_ROOT=2

def owner(hwnd):
    pid=w.DWORD()
    if hwnd:
        user.GetWindowThreadProcessId(hwnd,c.byref(pid))
    return pid.value

def matches(hwnd,pid,current):
    if not pid or not current or owner(hwnd)!=pid:
        return False
    # UIA may briefly activate a native child during Invoke/Toggle. GA_ROOT
    # follows parents only, so an owned popup in the same process still fails.
    return current==hwnd or (user.GetAncestor(current,GA_ROOT)==hwnd and owner(current)==pid)

def foreground(hwnd,pid):
    return matches(hwnd,pid,user.GetForegroundWindow())
