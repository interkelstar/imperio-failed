"""Foreground-only read test of Windows providers. No controls are invoked or recorded."""
import time,os
import psutil
from perception import View,win32gui as gui,win32process
from agent import controls
from focus import owner
from semantic import decide
from residency import pool

def handles(process):
    out=[]
    def visit(h,_):
        try:
            if not gui.IsWindowVisible(h):
                return
            if gui.GetClassName(h)=='ApplicationFrameWindow':
                children=[]
                gui.EnumChildWindows(h,lambda c,_:children.append(owner(c)),None)
                if any(psutil.Process(pid).name().lower()==process for pid in set(children) if pid):
                    out.append(h)
            elif psutil.Process(owner(h)).name().lower()==process:
                out.append(h)
        except psutil.Error:
            pass
    gui.EnumWindows(visit,None)
    return out

def probe(process,uri):
    previous=gui.GetForegroundWindow()
    existing=handles(process)
    if len(existing)>1:
        return print(process,'ambiguous')
    if existing:
        if gui.IsIconic(existing[0]):
            return print(process,'minimized')
        if gui.GetClassName(existing[0])=='Windows.UI.Core.CoreWindow':
            os.startfile(uri)
        else:
            try:
                gui.SetForegroundWindow(existing[0])
            except gui.error:
                os.startfile(uri)
    else:
        os.startfile(uri)
    for _ in range(50):
        time.sleep(.1)
        h=gui.GetForegroundWindow()
        if h in handles(process):
            break
    else:
        return print(process,'unavailable')
    try:
        time.sleep(.7)
        view=View(h)
        before=view.snapshot()
        # Only send an anonymous role inventory to the local planner.
        rows=[dict(r,name=r['role']) for r in before if r['role'] in ('Button','TabItem','Edit','ListItem','CheckBox','Text')]
        with pool.lease() as engine:
            kind,_=decide(engine,'How many buttons are visible in this interface?',rows,[],'')
        after=view.snapshot()
        print(process,dict(nodes=len(before),supported=len(list(controls(before))),
                           edits=sum(r['role']=='Edit' for r in before),route=kind,stable=before==after))
    finally:
        if gui.GetForegroundWindow()==h and h in handles(process):
            if not existing:
                gui.PostMessage(h,0x10,0,0)
            if gui.IsWindow(previous):
                try:
                    gui.SetForegroundWindow(previous)
                except gui.error:
                    pass

if __name__=='__main__':
    try:
        probe('systemsettings.exe','ms-settings:display')
        probe('calculatorapp.exe','calculator:')
    finally:
        pool.release()
