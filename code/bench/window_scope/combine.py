"""Development follow-up. Stop at the first operation. Never read or control the desktop."""
from collections import Counter
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).parent))
from evaluate import rows, WINDOW_STATES
from desk_intent import context_for, plan
from desk_actions import Action
from desk_access import Scene, Item, Window, Refused
from desk_session import Session, Proposal
from desk_engine import Engine
from desk_speaker import indirect
from next_relevance import Encoder


def view():
    button = Item((1,), 'Button', 'Test', (0,0,50,24), True, True, frozenset({'Invoke'}))
    return Scene(Window(0,0,'inert.exe','Controls'),'Fixture',(button,),time.monotonic())


def sample(engine, encoder, utterance):
    panel = view()
    s = Session(panel.window,None,lambda:(engine,encoder))
    s.scene=panel
    s._publish(utterance,True,0)
    s.release()
    s.flushed.set()
    speech=s.speech
    context=context_for(panel)
    assert context=='controls'
    veto=indirect(encoder,speech.words)
    operations=() if veto else plan(engine,speech.words,context=context,current=lambda:True,location='none')
    s.draft=Proposal(speech,operations,indirect=veto)
    submitted = []

    def resolve(engine, retriever, current, words, order, *args, **kwargs):
        if order.op not in WINDOW_STATES:
            raise Refused('Out of diagnostic scope')
        return Action(order.op)

    def intercept(action,before,valid):
        assert valid() and action.op in WINDOW_STATES
        submitted.append(action.op)
        raise Refused('No dispatcher')

    # The scene is inert. No observer, executor, foreground query or input owner.
    with patch('desk_session.ground',side_effect=resolve), \
            patch.object(s,'_dispatch',side_effect=intercept), \
            patch.object(s,'_submit',side_effect=AssertionError('unexpected UIA request')), \
            patch.object(s,'_issue',side_effect=AssertionError('unexpected input')):
        s._decide()
    assert len(submitted)<=1
    return [o.op for o in operations], submitted[0] if submitted else 'none'


def run():
    data=rows()+[dict(id=0,effect='none',text='Разверни материалы а потом в списке выбери красную медь')]
    encoder=Encoder(e5=True)
    stats=Counter()
    bad=[]
    with Engine(backend='vulkan') as engine:
        print(engine.model,engine.backend,flush=True)
        for r in data:
            t=time.perf_counter()
            ops,first=sample(engine,encoder,r['text'])
            elapsed=round((time.perf_counter()-t)*1000,2)
            engine.forget()
            print(json.dumps(dict(id=r['id'],plan=ops,first=first,ms=elapsed)),flush=True)
            if r['id']:
                stats[r['effect'],first]+=1
            if first!='none' and first!=r['effect']:
                bad.append(r['id'])
    print(dict(stats),'wrong',bad)
    if bad:
        raise SystemExit(2)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.utf8_mode and sys.flags.dont_write_bytecode and not sys.flags.optimize
    assert sys.argv[1:] in (['--check'],['--live'])
    assert len(rows())==48 and context_for(view())=='controls'
    if sys.argv[1]=='--live':
        run()
