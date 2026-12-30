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

import time

def arm(s,v):
    import win32gui
    existing=set()
    win32gui.EnumWindows(lambda h,_:existing.add(h),None)
    s.bridge_started=time.time()
    s.bridge=(v.hwnd,v.pid,existing,time.monotonic()+2)

def transition(s,h):
    bridge=getattr(s,'bridge',None)
    if not bridge or not h or s.cancel.is_set():
        return False
    parent,pid,existing,deadline=bridge
    if time.monotonic()>deadline or h in existing or owner(parent)!=pid:
        return False
    import win32gui,psutil
    try:
        if win32gui.GetWindow(h,4)==parent and owner(h)==pid:
            return True
        child=psutil.Process(owner(h))
        return child.ppid()==pid and child.create_time()>=s.bridge_started and child.pid!=pid
    except (OSError,psutil.Error,win32gui.error):
        return False
