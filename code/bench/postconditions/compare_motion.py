"""Replay a distance-sensitive policy on older independent cases.

Test motion proposals after a visit only. The projected bar position
can withhold a whole-screen or absolute move but never grant a move.
Keep the existing distance check for a smaller step. The comparisons
are on known inputs, after reading the 72-row development result.
"""
from pathlib import Path
from statistics import median
import json
import sys
import time

sys.path.insert(0,str(Path(__file__).parent))
from viewport import Engine, PRIME, TRAVEL, BROWSER, plan, resolve_scope, visit_goal, ask, POSITION, STATES
from residual_cases import CASES


def measure():
    assert len(CASES)==48
    with Engine() as engine:
        engine.prime(PRIME)
        costs=[]
        results=[]
        for i,(tag,speech,want,_) in enumerate(CASES):
            raw=plan(engine,speech,context=BROWSER,location='none')
            bound=resolve_scope(engine,speech,(),'none',raw,lambda:True)
            move='none'
            if (len(bound)>=2 and bound[0].op in ('tab','next','previous','first','last')
                    and bound[1].op in TRAVEL):
                move=bound[1].op
            category=precise='none'
            if move!='none':
                category=visit_goal(engine,speech,lambda:True)
                start=time.perf_counter()
                precise=ask(engine,POSITION+', '.join(STATES)+'.\nРечь: ',speech,STATES)
                costs.append(round(1000*(time.perf_counter()-start)))
            current=move if category==TRAVEL.get(move) else 'none'
            exact=move if move==precise else 'none'
            limited=current if TRAVEL.get(move)=='partial' else exact
            results.append(dict(index=i,group=tag,gold=want,move=move,category=category,
                                exact=exact,precise=precise,current=current,limited=limited))
            print(json.dumps(results[-1]),flush=True)
        for k in ('move','current','exact','limited'):
            planned=[r for r in results if r[k]!='none']
            print('summary',k,'right',len([r for r in planned if r[k]==r['gold']]),
                  'wrong',[r['index'] for r in planned if r[k]!=r['gold']])
        print('median',median(costs))


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    measure()
