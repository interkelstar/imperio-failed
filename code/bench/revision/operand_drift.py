"""Two matching tool types can hide a revised tab operand.

Replay controlled live proposals in a disposable browser. The first
tab match is supplied, as if both encoders had agreed. Chrome reports
actual top-level scroll offsets independently. No decoder or microphone.
"""
import sys
from pathlib import Path
from threading import Thread
from time import monotonic, sleep
from unittest.mock import patch

from desk_actions import Order
from desk_session import Proposal, Session
import win32api
import win32event

ROOT = Path(sys.executable).resolve().parents[2]
assert Path(sys.modules['desk_session'].__file__).resolve() == ROOT/'src/desk_session.py'
sys.path.append(str(Path(__file__).resolve().parents[2]/'src'))
from check_desktop_browser import Browser


def wait(check, timeout=4):
    limit = monotonic()+timeout
    while not check():
        if monotonic()>limit:
            raise TimeoutError('Missing browser or controller state')
        sleep(.012)


class Direct:
    """Only for the scripted speech in isolated UIA component tests."""
    def ask(self, prompt, limit, *, current, grammar, slot, attribution=False, withdrawal=False):
        from desk_intent import ATTRIBUTION, WITHDRAWAL
        assert current() and grammar == 'root ::= "A" | "B"' and limit == 1
        if withdrawal:
            assert slot == 1 and not attribution and prompt.startswith(WITHDRAWAL)
            return 'B'
        assert attribution and slot == 2 and prompt.startswith(ATTRIBUTION)
        return 'A'


def run(revised):
    with Browser(['Quarry','Veranda','Lighthouse']) as b:
        assert b.window.pid == b.pid and b.window.valid()
        s = Session(b.window, None, lambda: (Direct(), None))
        worker = Thread(target=s._observe)
        planner = Thread(target=s._decide)
        worker.start()
        try:
            wait(lambda: s.scene and len(s.scene.tabs)==3 and s.scene.selected and s.scene.scrollable)
            origin = s.scene
            target, other = (item for item in origin.tabs if not item.selected)
            first, second = (next(n for n in b.names if item.name.startswith(n))
                             for item in (target,other))
            one = (Order('tab'),)
            both = one + (Order('down'),)
            prefix = 'Open '+first
            s._publish(prefix,False,0)
            prior = Proposal(s.speech,one if revised else both)
            request = prefix+' and show the next paragraph'
            s._publish(request,False,0)
            s.draft = Proposal(s.speech,prior.orders,prior)
            def match(scene,old,new):
                if scene is origin or scene.tabs == origin.tabs:
                    if old==prefix and new==request:
                        return target
            # Supply an agreeing speech-only distance judgment alongside
            # the scripted tab and scroll proposals. No model is loaded.
            with patch.object(s.tabs,'match',match), patch('desk_session.visit_goal',return_value='partial'):
                planner.start()
                wait(lambda: s.count>=1 and b.title().startswith(first+' · ')
                     and s.scene.scrollable and s.scene.documents
                     and s.scene.documents[0].uid!=origin.documents[0].uid)
                if revised:
                    assert s.count==1 and b.title().startswith(first+' · 0/')
                    # The next proposal pair agrees only on the operation
                    # types. It names another tab and has no current match.
                    text = 'Actually show the next paragraph in '+second
                    s._publish(text,False,0)
                    prior = Proposal(s.speech,both)
                    s._publish(text+' please',False,0)
                    s.draft = Proposal(s.speech,both,prior)
                    s.wake.set()
                seen = []
                limit = monotonic()+1.3
                while monotonic()<limit:
                    assert b.window.valid() and not s.done.is_set() and planner.is_alive()
                    title = b.title()
                    if not seen or seen[-1]!=title:
                        seen.append(title)
                    sleep(.015)
                top = first+' · 0/'
                assert seen[-1].startswith(first+' · ')
                ok = (s.sent==s.count==1 and all(t.startswith(top) for t in seen)
                      if revised else s.sent==s.count==2 and not seen[-1].startswith(top))
                print('revised' if revised else 'unchanged',s.sent,s.count,seen,ok,flush=True)
                return ok
        finally:
            s.cancel()
            if planner.ident:
                planner.join(4)
                assert not planner.is_alive()
            worker.join(6)
            assert not worker.is_alive()


if __name__ == '__main__':
    owner = win32event.CreateMutex(None,False,r'Local\ImperioVoice_1')
    if win32api.GetLastError()==183:
        raise RuntimeError('Another input owner')
    try:
        print(ROOT,flush=True)
        results = [run(revised) for revised in (True,False)]
        raise SystemExit(0 if all(results) else 1)
    finally:
        owner.Close()
