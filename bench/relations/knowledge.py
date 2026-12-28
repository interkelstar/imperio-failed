"""Can a browser goal be missing a requested answer? No screen or actuator."""
from collections import Counter
import json
from pathlib import Path
import sys
from statistics import median
import time

from desk_engine import Engine
from desk_intent import (BROWSER, PRIME, choices, corroborate, plan, research_scope,
                         requests_evidence, resolve_scope, Order)


TARGETS = ('видимая страница', 'другая страница', 'нет вопроса')
PROMPT = """Пользователь управляет браузером голосом. Нужно ли найти ответ на конкретный вопрос или показать определённые сведения? Если да, укажи источник этих сведений.
видимая страница — ответ требуется здесь, на уже открытой перед пользователем странице.
другая страница — просят перейти на указанную страницу и узнать у неё конкретные сведения.
нет вопроса — пользователь лишь указывает, какую вкладку открыть, или не просит отыскать сведения сейчас. Также выбери для отмены, обсуждения текста, примеров и неясной речи.
Реплика: """
RULE = 'root ::= '+choices(TARGETS)


def assess(engine, speech):
    def current():
        return True
    t = time.perf_counter
    begin = t()
    raw = plan(engine,speech,context=BROWSER,location='none')
    bound = resolve_scope(engine,speech,(),'none',raw,current)
    stops = [i for i,o in enumerate(bound) if o.op=='stop']
    ops = tuple(o.op for o in bound[(stops[-1]+1 if stops else 0):])
    base = t()
    fact = requests_evidence(engine,speech,current)
    source = research_scope(engine,speech,current)
    old = t()
    goal = engine.ask(PROMPT+json.dumps(speech,ensure_ascii=False)+'\nОтвет:',14,
                      grammar=RULE,slot=1,current=current)
    assert goal in TARGETS
    second = t()
    # Do not silently convert an unrelated plan or a stop to permission.
    candidate = 'THEN' if ops in (('read',),('find',)) and source or ops==('tab',) and fact else ''
    checked = bool(candidate) and corroborate(engine,speech,(Order('tab'),Order('find')),current)
    return dict(raw=[o.op for o in raw],ops=ops,disputed=bound!=raw,
                interrupted=bool(stops), fact=fact, named=source, checked=checked,
                need=('NOW','THEN','OTHER')[TARGETS.index(goal)],
                planning=round(1000*(base-begin)),scope=round(1000*(old-base)),
                separate=round(1000*(second-old)),review=round(1000*(t()-second)))


def projected(row, mode):
    ops = tuple(row['ops'])
    single = ops in (('read',), ('find',))
    if mode=='base':
        if single and row['named'] and not row['question']:
            return 'THEN'
    elif single and row['named'] and not row['question']:
        if not (row['checked'] and row['fact'] and row['need']=='THEN'):
            return 'HOLD'
        return 'THEN'
    if mode in ('observe','complete') and not row['interrupted'] and not row['disputed']:
        if ops==('wait',) and row['question'] and row['fact'] and row['need']=='NOW' and not row['named']:
            return 'NOW'
        if (ops==('tab',) and row['fact'] and row['need']=='THEN' and row['named']
                and (row['checked'] or mode=='observe')):
            return 'THEN'
    if single:
        if row['question'] and (row['named'] or not row['fact']):
            return 'HOLD'
        return 'NOW'
    if ops in (('tab','find'), ('tab','read')):
        return 'THEN'
    if ops==('tab',):
        return 'VISIT'
    return 'HOLD' if ops in ((), ('wait',)) else 'OTHER'


def main():
    sys.path.insert(0,str(Path(__file__).parent))
    from knowledge_cases import CASES
    assert Counter(g for _,g in CASES)==Counter(dict.fromkeys(('NOW','THEN','VISIT','HOLD'),12))
    assert len({q for q,_ in CASES})==len(CASES)
    with Engine() as engine:
        engine.prime(PRIME)
        data = []
        for i,(q,goal) in enumerate(CASES):
            row = dict(id=i,gold=goal,question='?' in q,**assess(engine,q))
            data.append(row)
            print(json.dumps(row),flush=True)
    for mode in ('base','restricted','observe','complete'):
        pairs = [(r['gold'],projected(r,mode)) for r in data]
        changed = [r['id'] for r in data if projected(r,mode)!=projected(r,'base')]
        print('projection',mode,'correct',sum(g==p for g,p in pairs),'matrix',dict(Counter(pairs)),
              'changed',changed,'added cross-page',sum(p=='THEN' and g!='THEN' for g,p in pairs))
    print('medians',{k:median(r[k] for r in data[1:] if r[k]) for k in ('planning','scope','separate','review')})


if __name__ == '__main__':
    main()
