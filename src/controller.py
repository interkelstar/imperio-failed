"""Worker lifecycle for a single physical push-to-talk session."""
import threading
import subprocess
import json
import sys
import time
import comtypes
from agent import run,describe,navigation_clause,reviewable,first_step
from residency import pool
from perception import View


def drive(session,hwnd):
    comtypes.CoInitialize()
    def report(status,detail='',gate=None):
        session.signals.update.emit(session,status,detail,gate)
    try:
        view=View(hwnd)
        def alive():
            return not session.cancel.is_set() and not session.failed and view.valid()
        if not alive():
            return
        if session.mode in ('live','vision','rai','qwen-vl'):
            from live import live,answer
            if session.mode in ('rai','qwen-vl'):
                from rai_bridge import Isolated
                answer(session,view,Isolated(session),report)
            else:
                with pool.planner(session) as engine:
                    if session.mode=='vision':
                        answer(session,view,engine,report)
                    else:
                        result=live(session,view,engine,report)
                        if result and not session.cancel.is_set() and getattr(session,'active_view',view).valid():
                            report('Result',result)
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
        with pool.planner(session) as engine:
            def approve(row):
                gate=threading.Event()
                report('Review  /  '+row['role'],row['name'],gate)
                deadline=time.monotonic()+15
                while alive() and time.monotonic()<deadline:
                    if gate.wait(.05):
                        return alive()
                return False
            labels=tuple(r['name'].casefold() for r in initial if r['role'] in ('Button','TabItem'))
            def extract(text):
                return navigation_clause(text,labels,standalone=True)
            prepared=None
            previous=''
            since=time.monotonic()
            while not session.finished.wait(.02):
                if not alive():
                    return
                draft=session.draft
                if draft!=previous:
                    previous=draft
                    since=time.monotonic()
                clause=extract(draft)
                boundary=navigation_clause(draft,labels) or session.quiet>=2
                if (session.mode=='agent' and session.early_review and clause and not session.speculated
                        and boundary and not session.stop.is_set() and time.monotonic()-since>=.04):
                    session.speculated=True
                    # Reuse the press snapshot for lookup. run() requires an
                    # identical fresh tree before review and after approval.
                    # Independently corroborate the clause on a longer audio prefix
                    # while the NPU grounds the current control.
                    corroborated=threading.Event()
                    def cross_check(expected=clause):
                        # Later words can disambiguate a verb. Bound CPU work and
                        # yield to the final pass as soon as capture ends.
                        for delay in (0 if session.quiet>=2 else .20,.22,.22,.22,.22):
                            if (session.stop.wait(delay) or not alive()
                                    or extract(session.draft)!=expected):
                                return
                            pcm=session.prefix_audio
                            if pcm is None or session.cancel.is_set():
                                return
                            try:
                                heard=pool.speech().decode(bytes(pcm),session.model.lang)
                            except Exception:
                                return  # Final ASR remains mandatory.
                            if extract(heard)==expected:
                                corroborated.set()
                                return
                    threading.Thread(target=cross_check,daemon=True).start()
                    candidate=first_step(engine,clause,initial)
                    def current():
                        text=session.goal if session.finished.is_set() else session.draft
                        return alive() and extract(text)==clause
                    def complete(wait):
                        if not wait:
                            return current()
                        # A partial veto must freeze further work. Let the
                        # utterance finish so a split word can be resolved.
                        while not session.finished.wait(.025):
                            if not alive():
                                return ''
                        return session.goal if current() else ''
                    def review(row):
                        if row is not candidate:
                            return approve(row)
                        gate=threading.Event()
                        gate.clause=clause
                        gate.labels=labels
                        report('Early review  /  '+row['role'],row['name'],gate)
                        deadline=time.monotonic()+15
                        while current() and time.monotonic()<deadline:
                            if gate.wait(.015):
                                if not current():
                                    return False
                                # Speech revision may overlap a slow UIA call. This
                                # flag never authorizes any subsequent operation.
                                session.navigation_approved.set()
                                return True
                        return False
                    # If the prefix is unclear, wait for the full recording. Keep
                    # the proposed control only for the same confirmed first clause.
                    if reviewable(candidate):
                        while not session.finished.is_set() and not corroborated.wait(.015):
                            if not current():
                                break
                    if (reviewable(candidate) and (corroborated.is_set() or session.finished.is_set())
                            and current()):
                        outcome=run(view,engine,clause,alive,review,report,
                            prepared=(clause,initial,candidate),complete=complete)
                        if alive():
                            report('Result',outcome)
                        return
                stable=time.monotonic()-since>=.38
                if (session.mode=='agent' and draft and not session.speculated
                        and not session.stop.is_set() and (stable or session.quiet>=3)
                        and not (session.early_review and (clause or draft.split()[0] in
                                 ('open','show','открой','покажи','switch','enable','disable','turn','включи','выключи','перейди','перейдите')))):
                    session.speculated=True
                    initial=view.snapshot()
                    candidate=first_step(engine,draft,initial)
                    prepared=(draft,initial,candidate)
                    if candidate and alive() and not session.finished.is_set() and draft==session.draft:
                        report('Tentative target',candidate['name'])
            if not alive() or not session.goal:
                return
            def fallback(target):
                if not getattr(session,'images_allowed',True):
                    return 'Снимки отключены в настройках'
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
        if session.fixture is not None:
            import traceback
            traceback.print_exc()
        if not session.cancel.is_set():
            session.signals.error.emit(session,'Local agent: '+type(exc).__name__)
    finally:
        comtypes.CoUninitialize()
