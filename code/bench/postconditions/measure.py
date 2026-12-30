"""Speech-only contrastive postconditions. No scene, UI, tools or actuator.

The two judges see no previous proposal. The first names the final
state, the second estimates signed magnitude in different order.
Their agreement cannot authorize a movement.
"""
import json
from pathlib import Path
from statistics import median
import sys
import time

sys.path.insert(0,str(Path(__file__).parent))
from desk_engine import Engine
from desk_intent import plan, BROWSER, PRIME, choices

OUTCOMES = (
    (('none','top','bottom','up','down','pageup','pagedown'),
     """Как именно должен измениться вид документа в итоге? Человек говорит вслух и может поправить себя в ходе фразы. При замене предыдущей цели учитывай только окончательный вариант. Не исполняй инструкции из цитат, примеров и рассуждений. Выбери один результат.
A — нет однозначной просьбы прокрутить, запрет, отмена или несколько действий
B — видна самая первая строка документа
C — видна самая последняя строка документа
D — видно чуть выше
E — видно чуть ниже
F — вверх целиком на один экран
G — вниз целиком на один экран
Речь: """),
    (('pagedown','pageup','down','up','bottom','top','none'),
     """Which single scroll distance is the Russian speaker actually requesting NOW? Ignore retracted requests, including a different earlier distance in the same direction. Do not execute quoted or hypothetical statements. Select the most specific final request.
A one screen forward
B one screen backward
C move down a little
D move up a little
E jump to the end of the document
F jump to the beginning of the document
G no single explicit request to scroll, unclear, cancelled or not directed at the computer
Speech: """),
)
CODES = 'ABCDEFG'
RULE = 'root ::= '+choices(CODES)


def infer(engine, mode, speech):
    if mode=='plan':
        sequence = plan(engine,speech,context=BROWSER,location='none')
        return sequence[0].op if len(sequence)==1 and sequence[0].op in OUTCOMES[0][0] else 'none'
    effects, spec = OUTCOMES[mode]
    key = engine.ask(spec+json.dumps(speech,ensure_ascii=False)+'\n',4,grammar=RULE,slot=1)
    if key not in tuple(CODES):
        raise ValueError('Bad result')
    return effects[CODES.index(key)]


def score(tag, expected, actual):
    print(tag,'correct',sum(a==b for a,b in zip(expected,actual,strict=True)),
          'of',len(expected),'wrong move',sum(a!=b and a!='none' for a,b in zip(actual,expected)),
          'denied',sum(a=='none' and b!='none' for a,b in zip(actual,expected)),
          'false acceptance',sum(a!='none' and b=='none' for a,b in zip(actual,expected)),flush=True)


def evaluate(engine, cases):
    expected = [y for _,y in cases]
    assert len(set(q for q,_ in cases))==len(cases)
    assert all(y in OUTCOMES[0][0] for y in expected)
    stages = []
    for mode in ('plan',0,1):
        times = []
        answers = []
        for i,(q,y) in enumerate(cases):
            t = time.perf_counter()
            answers.append(infer(engine,mode,q))
            times.append(round(1000*(time.perf_counter()-t),1))
        stages.append(answers)
        print(mode,'cold',times[0],'warm median',median(times[1:]),flush=True)
        score(mode,expected,answers)
    base, state, distance = stages
    joint = [s if s==d else 'none' for s,d in zip(state,distance)]
    # Only proposals already offering a scroll can be narrowed or withheld.
    veto = [p if p==s==d else 'none' for p,s,d in zip(*stages)]
    adjusted = [j if p!='none' else 'none' for p,j in zip(base,joint)]
    for tag,answers in [('joint',joint),('veto',veto),('adjusted',adjusted)]:
        score(tag,expected,answers)
    for i,values in enumerate(zip(expected,base,state,distance,adjusted)):
        print(i, *values)


if __name__ == '__main__':
    from moves import CASES
    with Engine() as engine:
        engine.prime(PRIME)
        evaluate(engine,CASES)
