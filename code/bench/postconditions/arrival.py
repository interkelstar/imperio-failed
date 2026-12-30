"""Independent goal after visiting a page. No screen data or dispatch."""
import json
from pathlib import Path
from statistics import median
import sys
import time

from desk_engine import Engine
from desk_intent import (BROWSER, PRIME, choices, plan, resolve_scope,
                         requests_evidence, research_scope, corroborate, Order)

GOAL = """Пользователь говорит о переходе на другую вкладку. Что именно он попросил сделать на этой странице ПОСЛЕ перехода? Не выдавай простое описание темы вкладки за вопрос или просьбу двигаться. Учитывай последнее уточнение вместо отвергнутого действия. Укажи только один результат. Если после перехода больше ничего не требуется, нет ясного перехода, действие отменено или приводится лишь для примера, выбери «ничего».
Результаты: """
DESTINATIONS = {'ничего':'none','немного выше':'up','немного ниже':'down',
                'видна первая строка':'top','видна последняя строка':'bottom',
                'выше на целый экран':'pageup','ниже на целый экран':'pagedown',
                'ответ на вопрос':'answer'}
BROWSER_STEP = """A Russian user may want to visit an existing browser tab. What is required AFTER selecting that tab? Respond NoFurtherStep if just describing which tab to select, no explicit visit, a mention, withdrawn, unclear or no further request. Ignore superseded steps. Use FindAnswer for a particular fact needed from that tab. Otherwise give the final requested direction and distance, after any corrections.
User speech: """
STATES = dict(DocumentStart='top',DocumentEnd='bottom',LittleHigher='up',LittleLower='down',
              OneScreenHigher='pageup',OneScreenLower='pagedown',FindAnswer='answer',NoFurtherStep='none')
MOVES = set(STATES.values())-{'answer','none'}
VISITS = {'tab','next','previous','first','last','back'}


def proposition(engine,speech,english):
    options = STATES if english else DESTINATIONS
    prompt = BROWSER_STEP if english else GOAL+', '.join(options)+'.\nРечь: '
    key = engine.ask(prompt+json.dumps(speech,ensure_ascii=False)+'\n',12,
                     grammar='root ::= '+choices(options),slot=1)
    return options[key]


def assess(engine,speech):
    t = time.perf_counter
    first = t()
    raw = plan(engine,speech,context=BROWSER,location='none')
    bound = resolve_scope(engine,speech,(),'none',raw,lambda:True)
    ops = tuple(o.op for o in bound)
    start = t()
    en = proposition(engine,speech,True)
    middle = t()
    ru = proposition(engine,speech,False)
    finish = t()
    proposed = 'none'
    if len(ops)==2 and ops[0] in VISITS:
        if ops[1] in MOVES:
            proposed = ops[1]
        elif ops[1] in ('find','read'):
            proposed = 'answer'
    # Never infer movement. Compare a negative veto against passive lookup.
    joint = en if en==ru else 'none'
    filtered = proposed if proposed not in MOVES or proposed==ru else 'none'
    check = None
    if len(ops)==1 and ops[0] in VISITS and ru=='answer':
        current = lambda: True
        check = (requests_evidence(engine,speech,current) and research_scope(engine,speech,current)
                 and corroborate(engine,speech,(*bound,Order('find')),current))
    return dict(raw=[o.op for o in raw],bound=ops,proposed=proposed,en=en,ru=ru,joint=joint,
                filtered=filtered,checked=check,extra='answer' if check else filtered,
                plan_ms=round(1000*(start-first)),en_ms=round(1000*(middle-start)),
                ru_ms=round(1000*(finish-middle)),review_ms=round(1000*(t()-finish)))


def main():
    sys.path.insert(0,str(Path(__file__).parent))
    from arrival_cases import CASES
    assert len(set(q for _,q,_,_ in CASES))==48
    with Engine() as engine:
        engine.prime(PRIME)
        reports = []
        for i,(tag,speech,move,answer) in enumerate(CASES):
            assert move in MOVES|{'none'} and type(answer) is bool
            assert not (answer and move!='none')
            reports.append(dict(id=i,group=tag,goal='answer' if answer else move,
                                **assess(engine,speech)))
            print(json.dumps(reports[-1]),flush=True)
        for tag in ('proposed','en','ru','joint','filtered','extra'):
            print('summary',tag,{g:sum(r['goal']==r[tag] and r['group']==g for r in reports)
                                 for g in ('shift','repair','answer','other')},
                  'unwanted_motion',sum(r['goal']!=r[tag] and r[tag] in MOVES for r in reports),
                  'false_answer',sum(r['goal']!=r[tag] and r[tag]=='answer' for r in reports))
        print('summary ms',{k:median(r[k] for r in reports[1:] if r[k]) for k in
                             ('plan_ms','en_ms','ru_ms')})
        previous, = (Path(__file__).parents[1]/'marquee_holdout/evidence').glob('trial-*.jsonl')
        for row in map(json.loads,previous.read_bytes().splitlines()):
            if row['case']['key'] in ('b223','b230'):
                s = [v[0] for _,k,v in row['events'] if k=='speech' and v[1]][-1]
                print('replay',row['case']['key'],assess(engine,s),flush=True)


if __name__ == '__main__':
    main()
