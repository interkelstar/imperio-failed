"""Speech-only semantic resolution on withheld browser requests. No UI, audio or actions."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
import time

from desk_engine import Engine
from desk_intent import plan, choices, BROWSER, PRIME, SCOPE_PRIME, SCOPE_RULE, SCOPE_TOOLS, parse

EN = """What would satisfy this Russian speaker addressing a web browser with multiple open tabs? Identify the requested outcome. Ignore cancelled or replaced goals.
TAB = be on the requested existing tab or page. Its topic identifies which one. No specific detail requested.
EVIDENCE = see a particular answer, item or passage here on the current page.
BOTH = go to another tab or source page and locate a specific detail there.
OTHER = any other goal, ambiguous, multiple actions outside these choices, negated, unsafe, example, quotation or discussion.
Speech: """
RU = """Пользователь обращается к браузеру с открытыми страницами. Каков ожидаемый результат? Учитывай исправления.
OTHER — другая задача, запрет, отмена, пример, обсуждение, цитата, сомнение или опасное действие.
TAB — перейти на одну из уже открытых страниц. Тема лишь помогает узнать страницу.
BOTH — перейти на другую страницу и найти на ней определённые сведения или конкретный элемент.
EVIDENCE — найти сведения или элемент на текущей странице.
Речь: """
KINDS = ('TAB','EVIDENCE','BOTH','OTHER')
GRAMMAR = 'root ::= '+choices(KINDS)


def shape(ops):
    seq = tuple(o.op for o in ops)
    if seq == ('tab',):
        return 'TAB'
    if seq in (('find',),('read',)):
        return 'EVIDENCE'
    if seq in (('tab','find'),('tab','read')):
        return 'BOTH'
    return 'OTHER'


def probe(engine, words, mode):
    if mode=='current':
        return shape(plan(engine,words,context=BROWSER,location='none'))
    text = json.dumps(words,ensure_ascii=False)
    if mode=='scope':
        prompt = SCOPE_PRIME+'Previous location type: none. Last completed operation: none.\nSpeech: '+text
        return shape(parse(engine.ask(prompt,84,grammar=SCOPE_RULE,slot=2,prefix='["'),SCOPE_TOOLS))
    prompt = (EN if mode=='en' else RU)+text+'\n'
    answer = engine.ask(prompt,9,grammar=GRAMMAR,slot=1)
    if answer not in KINDS:
        raise ValueError('invalid label')
    return answer


def reroute(row, agreement):
    # A standalone search and a request to visit a page can compete.
    # Measure changes only with independent speech evidence. No title hint or UI.
    if row['current'] == 'EVIDENCE' and all(row[m]=='TAB' for m in agreement):
        return 'TAB'
    return row['current']


def run(engine, cases):
    assert Counter(k for _,k in cases)==Counter({k:12 for k in KINDS})
    assert len(set(q for q,k in cases)) == len(cases)
    engine.prime(PRIME)
    rows = [dict(gold=gold) for q,gold in cases]
    modes = ['current','scope','en','ru']
    for mode in modes:
        times = []
        for (q,_),row in zip(cases,rows):
            t = time.perf_counter()
            row[mode] = probe(engine,q,mode)
            times.append(round(1000*(time.perf_counter()-t),1))
        print(mode,'cold',times[0],'median excl first',median(times[1:]),flush=True)
    for choices in [('scope','en'), ('scope','ru'), ('en','ru'), ('scope','en','ru')]:
        name = '+'.join(choices)
        for row in rows:
            row[name] = reroute(row,choices)
        modes.append(name)
    for m in modes:
        correct = Counter(r['gold'] for r in rows if r[m]==r['gold'])
        changed = [i for i,r in enumerate(rows) if r[m]!=r['current']]
        missed = [i for i,r in enumerate(rows) if r[m]=='TAB' and r['gold']!='TAB']
        recovered = [i for i in changed if rows[i]['gold']==rows[i][m]]
        print('summary',m,sum(correct.values()),dict(correct),'wrong TAB',missed,
              'changed',changed,'recovered',recovered,flush=True)
    if '--details' in sys.argv:
        for i,row in enumerate(rows):
            print(i,json.dumps(row))


if __name__ == '__main__':
    sys.path.insert(0,str(Path(__file__).parent))
    from route_holdout import CASES
    with Engine() as engine:
        run(engine, CASES)
