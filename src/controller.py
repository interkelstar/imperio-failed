"""Worker lifecycle for a single physical push-to-talk session."""
import threading
import subprocess
import json
import sys
import time
import comtypes
from agent import run,describe
from residency import pool
from perception import View


def drive(session,hwnd):
    comtypes.CoInitialize()
    def report(status,detail='',gate=None):
        session.signals.update.emit(session,status,detail,gate)
    try:
        view=View(hwnd)
        def alive():
            return not session.cancel.is_set() and view.valid()
        if not alive():
            return
        initial=view.snapshot()
        session.observed=len(initial)
        def locate(target):
            before=view.snapshot()
            png=view.image()
            proc=subprocess.Popen([sys.executable,'-X','utf8','src/ground.py'],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW)
            session.grounder=proc
            try:
                payload=target.replace('\n',' ').encode()+b'\n'+png
                output,_=proc.communicate(payload,timeout=90)
                point=json.loads(output)
                if alive() and view.snapshot()==before and view.image()==png:
                    if point:
                        session.marker=(png,point)
                        report('Result','Suggested location · no click')
                    else:
                        report('Result','No target found')
                elif alive():
                    report('Result','Screen changed')
            finally:
                if proc.poll() is None:
                    proc.kill()
                session.grounder=None
            return
        if session.mode=='locate':
            while not session.finished.wait(.1):
                if not alive():
                    return
            if not alive() or not session.goal:
                return
            return locate(session.goal)
        with pool.lease(session) as engine:
            prepared=None
            previous=''
            since=time.monotonic()
            while not session.finished.wait(.04):
                if not alive():
                    return
                draft=session.draft
                if draft!=previous:
                    previous=draft
                    since=time.monotonic()
                stable=time.monotonic()-since>=.38
                if session.mode=='agent' and draft and not session.speculated and (stable or session.quiet>=3):
                    from agent import first_step
                    session.speculated=True
                    initial=view.snapshot()
                    candidate=first_step(engine,draft,initial)
                    prepared=(draft,initial,candidate)
                    if candidate and alive() and not session.finished.is_set() and draft==session.draft:
                        report('Tentative target',candidate['name'])
            if not alive() or not session.goal:
                return
            def approve(row):
                gate=threading.Event()
                report('Review  /  '+row['role'],row['name'],gate)
                deadline=time.monotonic()+15
                while alive() and time.monotonic()<deadline:
                    if gate.wait(.05):
                        return alive()
                return False
            def fallback(target):
                if alive() and approve(dict(role='Image preview',name='Use a local window image to locate: '+target)):
                    engine.close()
                    locate(target)
                    return None
                return 'Visual preview declined'
            if session.mode=='vision':
                outcome=describe(view,engine,session.goal,alive)
            else:
                outcome=run(view,engine,session.goal,alive,approve,report,fallback=fallback,prepared=prepared)
            if alive() and outcome is not None:
                report('Result',outcome)
    except Exception as exc:
        if not session.cancel.is_set():
            session.signals.error.emit(session,'Local agent: '+type(exc).__name__)
    finally:
        comtypes.CoUninitialize()
