"""Independent postcondition projections after a visit. No UI, audio or action."""
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
from desk_intent import (BROWSER, PRIME, choices, plan, resolve_scope, TRAVEL, visit_goal)
from desk_engine import Engine

SCALE = """A user speaks Russian to a browser. Suppose the requested tab has just been selected. How far, if at all, did they actually ask to scroll that document? Apply their final correction. Tab position and document position are independent.
boundary: reach an absolute end of the document in either direction, regardless of length.
viewport: move by the height of one screen.
small: move a short or unspecified relative distance.
stay: no clear request for movement on that page, cancelled, hypothetical or reported.
Request: """
LABELS = {'boundary':'edge','viewport':'page','small':'partial','stay':'none'}

POSITION = """Определи положение документа после перехода на запрошенную вкладку. Расположение самой вкладки здесь не важно. Выбери результат прокрутки, о котором в итоге просит человек. Учитывай последнее исправление. При отмене, пересказе, неясной цели или отсутствии просьбы о прокрутке оставь прежнее положение.
Варианты ответа: """
STATES = {'достигнута нижняя граница документа':'bottom',
          'достигнута верхняя граница документа':'top',
          'сдвиг на высоту окна вниз':'pagedown','сдвиг на высоту окна вверх':'pageup',
          'небольшой сдвиг вниз':'down','небольшой сдвиг вверх':'up','прежнее положение':'none'}


def ask(engine,prefix,words,labels):
    prompt=prefix+json.dumps(words,ensure_ascii=False)+'\n'
    key=engine.ask(prompt,18,grammar='root ::= '+choices(labels),slot=1)
    return labels[key]


def trial(engine,words):
    raw=plan(engine,words,context=BROWSER,location='none')
    bound=resolve_scope(engine,words,(),'none',raw,lambda:True)
    ops=tuple(o.op for o in bound)
    move='none'
    if (len(ops)>=2 and ops[0] in ('tab','next','previous','first','last') and ops[1] in TRAVEL):
        move=ops[1]
    t0=clock()
    ordinary=visit_goal(engine,words,lambda:True)
    t1=clock()
    scale=ask(engine,SCALE,words,LABELS)
    t2=clock()
    exact=ask(engine,POSITION+', '.join(STATES)+'.\nРечь: ',words,STATES)
    t3=clock()
    amount=TRAVEL.get(move)
    existing=amount==ordinary
    agrees=move==exact
    # Compare both substitutions and strict dual checks. No alternative
    # can add, reverse, prolong or invent a proposed movement.
    return dict(ops=ops,raw=move,ordinary=ordinary,scale=scale,exact=exact,
                existing=move if existing else 'none',
                distance=move if scale==amount else 'none',
                destination=move if agrees else 'none',
                dual=move if agrees and scale==amount else 'none',
                confirm=move if existing and agrees else 'none',
                second=move if existing or agrees and scale==amount else 'none',
                delay=[round(1000*(b-a)) for a,b in zip((t0,t1,t2),(t1,t2,t3))])


def measure():
    from collections import Counter
    sys.path.insert(0,str(Path(__file__).parent))
    from destination_blind import ROWS
    assert len({q for k,q,t in ROWS})==72
    for group in ('relative','named','repair','stay'):
        assert Counter(t for k,q,t in ROWS if k==group)==(
            dict(none=18) if group=='stay' else dict.fromkeys(TRAVEL,3))
    rows=[]
    with Engine() as engine:
        engine.prime(PRIME)
        for i,(tag,speech,want) in enumerate(ROWS):
            rows.append(dict(group=tag,index=i,want=want,**trial(engine,speech)))
            print(json.dumps(rows[-1]),flush=True)
    for k in ('raw','existing','distance','destination','dual','confirm','second'):
        ok=Counter(r['group'] for r in rows if r[k]==r['want'])
        wrong=[r['index'] for r in rows if r[k] not in ('none',r['want'])]
        print('summary',k,'correct',sum(ok.values()),dict(ok),'wrong',len(wrong),wrong)
    print('median',list(map(median,zip(*(r['delay'] for r in rows)))))


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    measure()
