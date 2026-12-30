"""Replay a conflicting second name resolution on a real disposable Chrome strip.

Inject inert model choices, never speech or a preselected executor outcome.
No effect is allowed outside the three test documents. Run with the source
or installed private interpreter and Windows input applications closed.
"""
from pathlib import Path
import sys
import time
from threading import Thread
from unittest.mock import patch, Mock

from desk_session import Session, Proposal, Order
import win32api
import win32event

ROOT = Path(sys.executable).resolve().parents[2]
assert Path(sys.modules['desk_session'].__file__).resolve()==ROOT/'src/desk_session.py'
sys.path.insert(0,str(Path(__file__).parent))
from operand_drift import Browser, wait
from desk_actions import execute


def probe(mismatch):
    with Browser(['Jetty','Palm','Canopy']) as browser:
        assert browser.window.valid() and browser.window.pid==browser.pid
        engine=Mock()
        s=Session(browser.window,None,lambda:(engine,None))
        observer=Thread(target=s._observe)
        planner=Thread(target=s._decide)
        observer.start()
        try:
            wait(lambda:s.scene and s.scene.selected and len(s.scene.tabs)==3 and s.scene.scrollable)
            origin=s.scene
            active=origin.tabs.index(origin.selected)
            first, final=[i for i in range(3) if i!=active]
            names=[next(n for n in browser.names if t.name.startswith(n)) for t in origin.tabs]
            expected={t.uid for t in origin.tabs}
            seen=[]
            calls=[]
            def allowed(access,before,action,*args,**kw):
                assert before.window==browser.window and browser.window.valid()
                assert {t.uid for t in before.tabs}==expected
                assert (action.op=='tab' and action.item.uid in expected
                        or action.op=='down' and action.item==before.scrollable)
                return execute(access,before,action,*args,**kw)
            def choose(*a,**kw):
                if kw.get('withdrawal'):
                    from desk_intent import WITHDRAWAL
                    assert kw['current']() and kw['grammar'] == 'root ::= "A" | "B"'
                    assert a[0].startswith(WITHDRAWAL) and a[1] == 1
                    return 'B'
                if kw.get('attribution'):
                    assert kw['current']() and kw['grammar'] == 'root ::= "A" | "B"'
                    return 'A'
                # If the second interpretation disagrees, the original
                # home page would receive the movement without the guard.
                choice=active if calls and mismatch else final
                # A rival may trigger a separate, reversed opinion.
                reversed_vote='Untrusted data: ' in a[0]
                calls.append((choice,reversed_vote))
                return str(3-choice if reversed_vote else choice+1)
            engine.ask.side_effect=choose
            prefix='Visit '+names[first]
            s._publish(prefix,False,0)
            visit=(Order('tab'),)
            prior=Proposal(s.speech,visit)
            s._publish(prefix+' now',False,0)
            s.draft=Proposal(s.speech,visit,prior)
            with patch('desk_session.execute',allowed), patch.object(s.tabs,'match',return_value=origin.tabs[first]), \
                    patch('desk_session.visit_goal',return_value='partial'):
                planner.start()
                wait(lambda:s.count==1 and browser.title().startswith(names[first]+' · 0/')
                     and s.scene.scrollable and s.scene.documents
                     and s.scene.documents[0].uid!=origin.documents[0].uid)
                s._publish('Actually visit '+names[final]+' and move down',True,0)
                s.draft=Proposal(s.speech,(*visit,Order('down')))
                s.release()
                s.flushed.set()
                while not s.done.is_set() or not seen:
                    assert browser.window.valid() and time.monotonic()-s.start_time<12
                    title=browser.title()
                    if not seen or title!=seen[-1]:
                        seen.append(title)
                    time.sleep(.01)
            time.sleep(.3)
            last=browser.title()
            ok=(s.sent==1 and s.outcome=='error' and last.startswith(names[first]+' · 0/')
                and all(v.startswith(names[first]+' · 0/') for v in seen)) if mismatch else (
                s.sent==3 and s.outcome=='done' and last.startswith(names[final]+' · ')
                and not last.startswith(names[final]+' · 0/'))
            print('mismatch',mismatch,'ok',ok,'sent',s.sent,'votes',calls,'seen',seen,'final',last,
                  'state',s.outcome,s.message,flush=True)
            return ok and sum(not rev for _,rev in calls)==2
        finally:
            s.cancel()
            if planner.ident:
                planner.join(4)
                assert not planner.is_alive()
            observer.join(6)
            assert not observer.is_alive()


if __name__=='__main__':
    owner=win32event.CreateMutex(None,False,r'Local\ImperioVoice_1')
    try:
        assert win32api.GetLastError()!=183
        print(ROOT)
        raise SystemExit(0 if all([probe(True),probe(False)]) else 1)
    finally:
        owner.Close()
