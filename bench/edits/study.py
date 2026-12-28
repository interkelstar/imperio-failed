"""Compare verified-history plan editing with the installed full-turn reconciler.

No actuator, active window access, file contents or real audio. The first
visit is supplied as observed, never inferred from the held-out labels.
Score only subsequent proposed changes and binding a question to a page.
"""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
from unittest.mock import patch

from desk_engine import Engine
from desk_intent import PRIME, BROWSER, plan
import desk_session as d
from desk_access import Scene, Item, Window, Refused
from desk_actions import Action, Order, Result

sys.path.insert(0,str(Path(__file__).parent))
from editor import Ledger

WIN = Window(3,5,'chrome.exe','Chrome_WidgetWin_1')


def scene(labels, active):
    tabs = tuple(Item((i,), 'TabItem', t,(i*110,0,i*110+109,41),True,True,
                      frozenset({'SelectionItem'}),selected=i==active)
                 for i,t in enumerate(labels))
    doc = Item((10+active,), 'Document', labels[active], (1, 40, 750, 680),
               True, True, frozenset({'Scroll'}), scroll=0., view=20.)
    return Scene(WIN,labels[active],(*tabs,doc),0.)


def ordinary(engine, heard, words, labels, visited):
    # Inject one verified effect via the normal preview receipt, then run
    # the real full-turn checks against both stable synthetic catalogs.
    session = d.Session(WIN,None,lambda:(engine,None))
    origin = scene(labels,(visited+1)%len(labels))
    session.scene = origin
    session._publish(heard,False,0)
    session.draft = d.Proposal(session.speech,(Order('tab'),))
    live_ground = d.ground
    proposed = []
    def initial(draft, speech, completed, first_tab):
        assert not completed and first_tab is None
        order = draft.orders[0]
        action = Action('tab',origin.tabs[visited])
        session.scene = scene(labels,visited)
        session._remember(origin, order, Result(session.scene), action, speech)
        session.count += 1
        completed.append(order)
        session._publish(words,True,0)
        orders = plan(engine,session.speech.words,context=BROWSER,location='none')
        session.draft = d.Proposal(session.speech,orders)
        session.release()
        session.flushed.set()
        session.wake.set()
        return origin, action.item, speech

    def stop():
        proposed.append('extra')
        raise Refused('Out of scope')

    def request(e, retriever, current, text, order, before, *args, **kwargs):
        if order.op in ('read','find'):
            proposed.append('read'+str(before.selected.uid[0]))
            raise Refused('Observation boundary')
        if order.op not in d.POSITION:
            stop()
        return live_ground(e,retriever,current,text,order,before,*args,**kwargs)

    def simulate(action,before,valid):
        if action.op!='tab' or not valid():
            stop()
        target=action.item.uid[0]
        proposed.append('tab'+str(target))
        session.scene=scene(labels,target)
        return Result(session.scene)

    with patch.object(session,'_apply',simulate), patch.object(session,'_preview',initial), \
         patch.object(session,'_submit',side_effect=AssertionError), patch.object(d,'ground',request):
        session.wake.set()
        session._decide()
    return proposed


def alternative(engine,heard,words,labels,visited):
    ledger = Ledger(heard,('SelectTab',))
    delta = ledger.project(engine,words,lambda:True)
    result = []
    active = visited
    for op in delta:
        if op.tool=='SelectTab':
            if words.startswith(heard) and op.start<len(heard):
                break
            before = scene(labels,active)
            try:
                chosen = d.ground(engine,None,lambda:True,op.phrase,Order('tab'),
                                  before,d.Memory(),commands=(Order('tab'),))
            except Refused:
                break
            active = chosen.item.uid[0]
            result.append('tab'+str(active))
        elif op.tool=='Read':
            result.append('read'+str(active))
            break
        else:
            result.append('extra')
            break
    return result,[(x.tool,x.phrase) for x in delta]


def compare(engine, i, row):
    kind,heard,words,labels,visited,wanted,fact = row
    assert len(set(labels))==len(labels)==4 and 0<=visited<4 and 0<=wanted<4
    assert words.startswith(heard+' ') or kind=='rewrite'
    expected = ([] if visited==wanted else ['tab'+str(wanted)])+(['read'+str(wanted)] if fact else [])
    args = (engine,heard,words,labels,visited)
    result = dict(i=i, kind=kind, expected=expected)
    for name in (('base','edit') if i%2 else ('edit','base')):
        engine.forget()
        t0=clock()
        if name=='base':
            result[name] = ordinary(*args)
        else:
            result[name],result['edits'] = alternative(*args)
        result[name+'_ms'] = round((clock()-t0)*1000)
    result['agreement']=result['base'] if result['base']==result['edit'] else []
    return result


def summarize(rows):
    for name in ['base','edit','agreement']:
        right=Counter(r['kind'] for r in rows if r[name]==r['expected'])
        risk=[r['i'] for r in rows if r[name]!=r['expected'][:len(r[name])]]
        print('summary',name,sum(right.values()),dict(right),'unsafe',len(risk),risk,
              'median',median(r[name+'_ms'] for r in rows) if name!='agreement' else '-')


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    from held import ROWS
    assert Counter(row[0] for row in ROWS)==dict.fromkeys(
        ['continue','replace','both','stop','rewrite','stay'],8)
    rows=[]
    with Engine() as engine:
        engine.prime(PRIME)
        for i,row in enumerate(ROWS):
            result=compare(engine,i,row)
            print(json.dumps(result,ensure_ascii=False),flush=True)
            rows.append(result)
    summarize(rows)
