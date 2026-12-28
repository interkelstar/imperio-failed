"""Independent browser caption during a verified scroll followed by named selection.

No ASR, model, input hook or navigation outside the newly owned test window.
Supply a frozen order and a delayed catalog index. The real COM provider
and controller perform both operations and verify observed postconditions.
"""
import json
import numpy as np
from pathlib import Path
import sys
import time
from threading import Thread

import pywin32_bootstrap
import win32api
import win32event

from desk_access import Access
from desk_actions import Order
from desk_session import Proposal, Session

ROOT = Path(sys.executable).resolve().parents[2]
for name in ('desk_session', 'desk_access', 'desk_actions', 'desk_ground'):
    assert Path(sys.modules[name].__file__).resolve().parent == ROOT/'src'
sys.path.append(str(Path(__file__).resolve().parents[2]/'src'))
from check_desktop_browser import Browser


def run(number, wait):
    with Browser(['Panel '+str(number)+' '+suffix for suffix in ('Red','Blue','Gold')]) as browser:
        start = time.monotonic()
        def now():
            return round(1000*(time.monotonic()-start))
        logs = []
        def event(name, value):
            if name in ('sent','observed','fault'):
                logs.append((now(), name, value))
        class Choice:
            def ask(self, prompt, *args, current, **kw):
                assert current() and browser.window.valid()
                if kw.get('withdrawal'):
                    from desk_intent import WITHDRAWAL
                    assert prompt.startswith(WITHDRAWAL) and args == (1,)
                    assert kw['grammar'] == 'root ::= "A" | "B"'
                    return 'B'
                if kw.get('attribution'):
                    assert kw['grammar'] == 'root ::= "A" | "B"'
                    return 'A'
                assert 'SelectTab' in prompt
                time.sleep(wait)
                return str(index+1)

        class NoPreference:
            """The caption experiment holds source ranking neutral."""
            def encode(self, inputs):
                return np.zeros((len(inputs),2))

            def scores(self, words, names):
                return np.zeros(len(names))

        retrieval = NoPreference()
        retrieval.comparison = retrieval
        session = Session(browser.window, None, lambda: (Choice(),retrieval), report=event)
        native = Access.snapshot
        def snapshot(access, window, *args, **kw):
            assert window==browser.window and window.valid()
            frame = native(access,window,*args,**kw)
            d = frame.documents[0] if frame.documents else None
            if d and frame.selected:
                logs.append((now(),'uia',frame.title,d.name,frame.selected.name,round(d.scroll,2)))
            return frame
        Access.snapshot = snapshot
        agent = Thread(target=session._observe)
        agent.start()
        controller = None
        try:
            while now()<4000 and not (session.scene and len(session.scene.tabs)==3 and
                    session.scene.selected and session.scene.scrollable):
                time.sleep(.02)
            scene = session.scene
            assert scene.window.pid==browser.pid and scene.scrollable.scroll==0
            index = next(i for i,tab in enumerate(scene.tabs) if not tab.selected)
            target = scene.tabs[index]
            dest = next(label for label in browser.names if target.name.startswith(label))
            source = next(label for label in browser.names if scene.selected.name.startswith(label))
            original = browser.title()
            assert original.startswith(source+' · 0/')
            session._publish('Look further down and then show '+dest,True,0)
            session.draft = Proposal(session.speech,(Order('down'),Order('tab')))
            session.release()
            session.flushed.set()
            controller = Thread(target=session._decide)
            controller.start()
            changes = [original]
            while now()<7000:
                title = browser.title()
                if '\0' not in title and changes[-1]!=title:
                    changes.append(title)
                    logs.append((now(),'caption',title))
                if session.done.is_set() and (session.outcome!='done' or title.startswith(dest)):
                    break
                time.sleep(.008)
            assert session.done.is_set()
            moved = [title.removeprefix(source+' · ').partition('/')[0] for title in changes[1:-1]
                     if title.startswith(source+' · ')]
            visible = changes[-1].startswith(dest) and any(x.isdecimal() and int(x)>0 for x in moved)
            success = visible and session.sent==2 and session.count==2 and session.outcome=='done'
            print(json.dumps(dict(wait=wait,events=logs,outcome=session.outcome,detail=session.message,
                                  observed=changes,ok=success),ensure_ascii=False),flush=True)
            return success
        finally:
            session.cancel()
            if controller:
                controller.join()
            agent.join()
            Access.snapshot = native


if __name__ == '__main__':
    owner = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    if win32api.GetLastError()==183:
        raise RuntimeError('Another input owner')
    try:
        cases = [run(i,t) for i,t in enumerate((.5,.9,.42,.3))]
        print('Successful',sum(cases),'/',len(cases))
        if not all(cases):
            raise SystemExit(1)
    finally:
        owner.Close()
