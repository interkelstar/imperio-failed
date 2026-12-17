"""Check root scope and sample real foreground transitions on disposable UIA targets."""
import json
import os
import threading
import time
from PySide6.QtWidgets import QApplication,QWidget,QPushButton,QDialog
from transfer_check import start,win32gui
from focus import matches

def boundaries():
    app=QApplication.instance() or QApplication([])
    parent=QWidget()
    child=QPushButton(parent)
    popup=QDialog(parent)
    other=QWidget()
    h=int(parent.winId())
    pid=os.getpid()
    assert matches(h,pid,h)
    assert matches(h,pid,int(child.winId()))
    for rejected in (int(other.winId()),int(popup.winId()),0,None):
        assert not matches(h,pid,rejected)
    assert not matches(h,pid+1,int(child.winId()))
    print('PASS root, child, wrong PID, owned popup, unrelated window and missing foreground')

def transition(kind,label):
    p,v=start(kind)
    stop=threading.Event()
    changes=[]
    def monitor():
        previous=v.hwnd
        while not stop.is_set():
            h=win32gui.GetForegroundWindow()
            if h!=previous:
                ms=round((time.perf_counter()-t)*1000,3)
                accepted=matches(v.hwnd,p.pid,h)
                changes.append([ms,'root' if h==v.hwnd else 'child' if accepted else 'outside',accepted])
                previous=h
            time.sleep(.0005)
    try:
        row=next(r for r in v.snapshot() if r['name']==label and r['role']!='Text')
        assert v.valid() and p.poll() is None and v.pid==p.pid
        t=time.perf_counter()
        sampler=threading.Thread(target=monitor,daemon=True)
        sampler.start()
        try:
            v.act(row)
            time.sleep(.12)
        finally:
            stop.set()
            sampler.join()
        print(json.dumps(dict(kind=kind,changes=changes,returned=v.valid())),flush=True)
        assert v.valid() and all(accepted for _,_,accepted in changes)
    finally:
        p.terminate()
        p.wait()

if __name__=='__main__':
    boundaries()
    for _ in range(3):
        for kind,name in [('color','Define Custom Colors >>'),('font','Underline'),('tabs','Map')]:
            transition(kind,name)
