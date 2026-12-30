"""Replay a conservative speech-only veto on two separate old sets.

Zero title-based permissions. The extractive model can only remove an
already proposed identity. No desktop or actuator. Never use a second
choice to redirect a user's operation after disagreement.
"""
import ast
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
from desk_session import freeze, presentation, automatic_text, quotation

HERE = Path(__file__).parent
sys.path.insert(0,str(HERE))
from reformulate import Engine, PRIME, choose, projection, extract


def material():
    path=HERE.parent/'listener/held.py'
    held=ast.literal_eval(ast.parse(path.read_bytes()).body[0].value)
    for i,(tag,speech,titles,active,target) in enumerate(held):
        if tag in ('compound','other'):
            continue
        yield 'listener',i,tag,speech,titles,active,target
    from competition_cases import CASES
    for i,(tag,speech,titles,active,step,target) in enumerate(CASES):
        if step=='tab':
            yield 'competition',i,tag,speech,titles,active,-1 if target is None else target


def check():
    rows=list(material())
    print('summary',Counter((k,t) for k,i,t,*_ in rows))
    for group,i,tag,speech,titles,active,target in rows:
        assert 0<=active<len(titles) and -1<=target<len(titles) and target!=active


def run():
    rows=[]
    with Engine() as engine:
        engine.prime(PRIME)
        for group,i,tag,speech,titles,active,target in material():
            start=clock()
            ops,role=projection(engine,speech)
            first=clock()
            words=automatic_text(speech)
            original=-1
            gated=-1
            check=role=='single' and (freeze(words) or presentation(words) or quotation(speech)
                                      or len(ops)>1)
            if role=='single':
                original=choose(engine,words,titles,active)
            second=clock()
            if check and original>=0:
                subject=extract(engine,speech)
                if subject and original==choose(engine,subject,titles,active):
                    gated=original
            else:
                gated=original
            end=clock()
            row=dict(group=group,key=i,tag=tag,target=target,original=original,gated=gated,
                     role=role,checked=check and original>=0,delay=[round(1000*(b-a))
                         for a,b in zip((start,first,second),(first,second,end))])
            rows.append(row)
            print(json.dumps(row),flush=True)
    for group in ('listener','competition'):
        group_rows=[r for r in rows if r['group']==group]
        costs=[r['delay'][-1] for r in group_rows if r['checked']]
        for name in ('original','gated'):
            print('summary',group,name,
                  'correct',Counter(r['tag'] for r in group_rows if r[name]==r['target']),
                  'wrong',[(r['key'],r['tag']) for r in group_rows if r[name] not in (-1,r['target'])],
                  'calls',len(costs),'median',median(costs) if costs else None)


if __name__=='__main__':
    check()
    if sys.argv[1:]==['--measure']:
        run()
