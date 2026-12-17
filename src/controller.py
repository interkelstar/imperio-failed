"""Worker lifecycle for a single physical push-to-talk session."""
import threading
import subprocess
import json
import sys
import time
import comtypes
from agent import run,describe
from local_ai import Engine
from perception import View

lock=threading.Lock()

def drive(session,hwnd):
    comtypes.CoInitialize()
    engine=None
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
        with lock:
            if not alive():
                return
            engine=Engine('qwen3.5:4b',session=session)
            session.engine=engine
            try:
                while not session.finished.wait(.15):
                    if not alive():
                        return
                    if session.mode=='agent' and session.draft and not session.speculated:
                        session.speculated=True
                        from agent import plan
                        try:
                            draft=session.draft
                            proposal=plan(engine,draft,initial,[])
                            if proposal and alive() and not session.finished.is_set() and view.snapshot()==initial:
                                session.hint=proposal['name']
                                report('Tentative target',session.hint)
                        except Exception:
                            pass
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
                    outcome=run(view,engine,session.goal,alive,approve,report,fallback=fallback)
                if alive() and outcome is not None:
                    report('Result',outcome)
            finally:
                engine.close()
                session.engine=None
    except Exception as exc:
        if not session.cancel.is_set():
            session.signals.error.emit(session,'Local agent: '+type(exc).__name__)
    finally:
        comtypes.CoUninitialize()
