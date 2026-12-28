"""Measure whether verifying a withdrawn first step prevents a valid correction.

One page only. No UI, speech recognition or actuators. Each path gets
exactly the same original language proposal. Negative-only gates common
to both are shared. Extra diagnostic prompts have no bearing on the
other method. A failure to request a scroll is not proof of safe behavior.
"""
from collections import Counter
import json
from pathlib import Path
import sys
from time import perf_counter as clock
from statistics import median

from desk_engine import Engine
from desk_intent import (BROWSER, PRIME, plan, reported, remaining_motion, narrow_motion,
                         corroborate, TRAVEL, VIEW_STATES)
from desk_session import (freeze, embedded_text, presentation, quotation, automatic_text,
                          expand_repetitions, Refused)

sys.path.insert(0,str(Path(__file__).parent))


class Audit:
    def __init__(self, engine):
        self.engine=engine
        self.answers=[]

    def ask(self,*args,**kwargs):
        result=self.engine.ask(*args,**kwargs)
        self.answers.append(result)
        return result


def compare(engine, spoken, i):
    words=automatic_text(spoken)
    current=lambda:True
    orders=plan(engine, words, context=BROWSER, location='none')
    raw=tuple(o.op for o in orders)
    data=dict(raw=raw, shipped=(), revised=())
    cut='stop' in raw
    if cut:
        orders=orders[1+max(j for j,op in enumerate(raw) if op=='stop'):]
    quoted=quotation(spoken)
    if not orders or embedded_text(words) or cut and (quoted or orders[0].op=='repeat'):
        return data
    try:
        orders=expand_repetitions(orders,())
    except Refused:
        return data
    if not all(c.op in TRAVEL for c in orders):
        return data
    suspect=cut or freeze(words)
    challenge=suspect or quoted or '?' in words
    if (len(orders)>1 or quoted or freeze(words) or presentation(words)) and reported(engine,words,current):
        return data
    if len(orders)==1 and suspect:
        narrowed=narrow_motion(engine,words,orders[0].op,current)
        if not narrowed:
            return data
        orders=narrowed,
    if len(orders)==1 or not suspect:
        if not challenge or corroborate(engine,words,orders,current,interrupted=cut):
            data['shipped']=data['revised']=tuple(o.op for o in orders)
        return data
    for name in (['shipped','revised'] if i%2 else ['revised','shipped']):
        start=clock()
        log=Audit(engine)
        before=name=='shipped'
        if not before or corroborate(log,words,orders,current,interrupted=cut):
            reduced=remaining_motion(log,words,orders,current,interrupted=cut)
            # remaining_motion already corroborates the final singleton.
            if reduced and (before or len(reduced)==1 or
                            corroborate(log,words,reduced,current,interrupted=cut)):
                data[name]=tuple(o.op for o in reduced)
        data[name+'_ms']=round(1000*(clock()-start))
        data[name+'_votes']=log.answers
    return data


def run(engine,tag,rows):
    results=[]
    for i,(category,speech,gold) in enumerate(rows):
        result=dict(group=tag,index=i,category=category,goal=gold,**compare(engine,speech,i))
        print(json.dumps(result,ensure_ascii=False),flush=True)
        results.append(result)
    for name in ('shipped','revised'):
        exact=Counter(r['category'] for r in results if r['goal']==r[name])
        wrong=[r['index'] for r in results if r[name] and r[name]!=r['goal']]
        changed=[r['index'] for r in results if r['shipped']!=r['revised']]
        costs=[r[name+'_ms'] for r in results if name+'_ms' in r]
        print(tag,name,sum(exact.values()),dict(exact),'wrong',wrong,'changes',changed,
              'affected',len(costs),'median',median(costs) if costs else None,flush=True)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    from moves import ROWS
    from adjust import ROWS as EXTRA
    assert len(ROWS)==48 and len(EXTRA)==40
    with Engine() as engine:
        engine.prime(PRIME)
        run(engine,'held',EXTRA)
        run(engine,'known',ROWS)
