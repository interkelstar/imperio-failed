"""Scripted model outputs at the controller boundary in disposable Chrome.

No host, keys, microphone or speech decoder. Exercise the planning
guards, two real UIA selections, normal provider binding and return
a separate fixture observation after each verified effect.
"""
from pathlib import Path
import sys
from threading import Thread
from time import sleep, monotonic

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'acceptance'))
import controller
import desk_session as d
import desk_ground as g
import desk_intent as policy

APP = Path(sys.executable).resolve().parents[2]


class Script:
    def __init__(self, case):
        self.case = case
        self.votes = []

    def ask(self, prompt, *args, current, **kwargs):
        assert current()
        if 'Bind the SelectTab' in prompt:
            other = 'Earlier reading' in prompt
            self.votes.append(other)
            if self.case=='missing' or other and self.case=='lost':
                return '[2,0]'
            if other and self.case=='dispute':
                return '[2,5]'
            return '[2,4]'
        if prompt.startswith(policy.PRIME):
            assert 'Earlier reading' in prompt
            return ('["SelectTab"]' if self.case=='shape' else '["SelectTab","SelectTab"]')
        if prompt.startswith(policy.ATTRIBUTION):
            return 'A'
        if prompt.startswith(policy.WITHDRAWAL):
            return 'B'
        if 'A. нужно выполнить оба действия' in prompt:
            if self.case=='repair' and 'Earlier reading' in prompt:
                return 'B'
            return 'A'
        raise AssertionError('Unexpected model query')


def trial(case,seed,*,diagnose=False):
    with controller.fixture('b',seed) as site:
        win = d.Window.active()
        assert site.focused() and (win.hwnd,win.pid)==(site.hwnd,site.pid)
        initial = site.observe()
        assert initial['key']=='home' and initial['count']==5
        observed = []
        engine = Script(case)
        def report(event,data):
            if event=='fault':
                raise AssertionError(data)
            if event=='observed':
                assert data[:2]==('tab',True) and site.focused()
                observed.append(site.observe()['key'])
        s = d.Session(win,None,lambda:(engine,None),report=report)
        dispatch = s._dispatch
        def local(action,before,current):
            if (case!='agree' or action.op!='tab' or before.window!=win or not site.focused()
                    or len(observed)>=2 or action.item!=before.tabs[(1,3)[len(observed)]]):
                raise AssertionError('Unapproved fixture dispatch')
            return dispatch(action,before,lambda: current() and site.focused())
        s._dispatch = local
        reader = Thread(target=s._observe)
        reader.start()
        try:
            until = monotonic()+6
            while not (s.scene and len(s.scene.tabs)==5 and s.scene.selected):
                if s.done.is_set() or monotonic()>until:
                    raise RuntimeError('No initial scene')
                sleep(.01)
            assert all(controller.PAGES[key][0] in item.name
                       for key,item in zip(site.order,s.scene.tabs,strict=True))
            s._publish('Earlier reading',True,0,refinement='Later reading')
            assert s.speech.alternate=='Earlier reading'
            s.draft = d.Proposal(s.speech,(d.Order('tab'),)*2)
            s.release()
            s.flushed.set()
            origin = s.scene
            def trace(frame,event,args):
                if event=='exception' and issubclass(args[0],d.Refused):
                    print(Path(frame.f_code.co_filename).name,frame.f_code.co_name,
                          frame.f_lineno,args[0].__name__,flush=True)
                return trace
            if diagnose:
                sys.settrace(trace)
            try:
                s._decide()
            finally:
                if diagnose:
                    sys.settrace(None)
                    for scene in (origin,s.scene):
                        print('strip',[(t.uid,t.name,t.selected) for t in scene.tabs],flush=True)
            result = site.observe()
            expected = [site.order[1],site.order[3]] if case=='agree' else []
            print(case,engine.votes,s.outcome,s.sent,s.count,s.message,observed,result['key'],flush=True)
            if case=='agree':
                assert engine.votes in ([False,True],[False,True]*2)
            else:
                assert engine.votes==([False] if case in ('missing','shape','repair') else [False,True])
            assert observed==expected and s.sent==s.count==len(expected)
            assert result['key']==(expected[-1] if expected else 'home')
            assert s.outcome==('done' if expected else 'error')
        finally:
            s.cancel()
            reader.join(6)
            assert not reader.is_alive()
            s.discard()


if __name__=='__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    for module in (g,d,policy):
        assert Path(module.__file__).resolve().parent==APP/'src'
    print(APP,flush=True)
    with controller.trial_owner():
        if sys.argv[1:]==['--diagnose']:
            trial('agree',703615,diagnose=True)
            raise SystemExit(0)
        for i,case in enumerate(('missing','lost','shape','dispute','agree','repair')):
            trial(case,703611+i)
