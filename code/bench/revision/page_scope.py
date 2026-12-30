"""Change tabs in the same foreground window before the first planned action.

Synthetic proposal, no microphone or model. Only the test's external tab
selection may have an effect. Check the first window observation, pre-dispatch
scope, and the next gesture's retained history in the real UIA apartment.
"""
from pathlib import Path
import sys
from threading import Thread
from time import monotonic, sleep
from unittest.mock import patch

from desk_access import Access
from desk_actions import Action, Order, execute
from desk_session import Session, Proposal
import win32api
import win32event

ROOT = Path(sys.executable).resolve().parents[2]
assert Path(sys.modules['desk_session'].__file__).resolve() == ROOT/'src/desk_session.py'
sys.path.append(str(Path(__file__).resolve().parents[2]/'src'))
from check_desktop_browser import Browser


def wait(condition):
    limit = monotonic()+4
    while not condition():
        if monotonic()>limit:
            raise TimeoutError('No confirmed fixture state')
        sleep(.025)


def run(browser):
    win = browser.window
    assert win.valid() and win.pid == browser.pid
    a = Access()
    wait(lambda:len(a.snapshot(win).tabs)==3)
    s = Session(win,None,lambda:(None,None))
    apartment = Thread(target=s._observe)
    apartment.start()
    try:
        wait(lambda:s.scene and s.scene.selected and s.scene.documents and len(s.scene.tabs)==3)
        initial = s.scene
        assert s.anchor and s.anchor[1] == initial.selected.uid
        assert initial.documents[0].name in browser.title()
        # This is an external change from the subject's perspective.
        before = a.snapshot(win)
        dest = next(t for t in before.tabs if not t.selected)
        move = Action('tab',dest)
        result = execute(a,before,move,win.valid,win.valid)
        wait(lambda: s.scene.selected and s.scene.selected.uid==dest.uid and s.scene.documents
             and s.scene.documents[0].uid!=initial.documents[0].uid and dest.name in browser.title())
        s._publish('Synthetic request',True,0)
        s.draft = Proposal(s.speech,(Order('next'),))
        s.release()
        s.flushed.set()
        with patch.object(s,'_apply',side_effect=AssertionError('Stale dispatch')) as apply:
            s._decide()
            apply.assert_not_called()
        assert s.outcome=='error' and s.message=='Окно изменилось' and s.sent==0
        assert a.snapshot(win).selected.uid == dest.uid
        # The independent test actor remembers only the tab it actually selected.
        holder = Session(win,None,None)
        holder._remember(before,Order('tab'),result,move)
        same = Session(win,None,None,memory=holder.memory)
        same._begin_scope(a.snapshot(win))
        assert same.memory.last=='tab'
        frame = a.snapshot(win)
        origin = frame.by_id(before.selected.uid)
        execute(a,frame,Action('tab',origin),win.valid,win.valid)
        wait(lambda:before.documents[0].name in browser.title())
        changed = Session(win,None,None,memory=holder.memory)
        changed._begin_scope(a.snapshot(win))
        assert not changed.memory.last and not changed.memory.tabs
        print('Stale action withheld, current memory kept, different page reset',flush=True)
    finally:
        s.cancel()
        apartment.join(6)
        assert not apartment.is_alive()


if __name__ == '__main__':
    mutex = win32event.CreateMutex(None,False,r'Local\ImperioVoice_1')
    if win32api.GetLastError()==183:
        raise RuntimeError('Another input owner')
    try:
        print('Runtime', ROOT,flush=True)
        with Browser() as browser:
            run(browser)
    finally:
        mutex.Close()
