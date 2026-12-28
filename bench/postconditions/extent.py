"""Replace opaque letters with named destinations in two alternative projections."""
from pathlib import Path
import sys
import time
from statistics import median
import json

sys.path.insert(0,str(Path(__file__).parent))
from measure import Engine, choices, score

EXTENT = """Identify the final desired viewport in a Russian request. The speaker may revise the amount, direction or both. Respect only the last intended result. Use NoMove if no single unambiguous scroll is requested now, including withdrawals, quotations and discussions. Pick exactly one final state.
DocumentStart or DocumentEnd: go all the way to an edge.
LittleHigher or LittleLower: move the view by a small amount.
FullScreenHigher or FullScreenLower: shift by a full viewport.
Utterance: """
STATES = dict(DocumentStart='top',DocumentEnd='bottom',LittleHigher='up',LittleLower='down',
              FullScreenHigher='pageup', FullScreenLower='pagedown',NoMove='none')
VIEW = """Как должна в итоге выглядеть страница? Выбери только последнее пожелание пользователя с учётом всех его уточнений. Учитывай как величину, так и направление. Отменённые действия не нужны. Если это пример, пересказ, отказ, неясная фраза или несколько действий, оставь страницу без изменений.
Возможные итоги: """
NAMES = {'без изменений':'none','немного выше':'up','немного ниже':'down',
         'самое начало документа':'top','самый конец документа':'bottom',
         'выше на целый экран':'pageup','ниже на целый экран':'pagedown'}


def estimate(engine, speech, english):
    options = STATES if english else NAMES
    question = EXTENT if english else VIEW+', '.join(options)+'.\nРечь: '
    key = engine.ask(question+json.dumps(speech,ensure_ascii=False)+'\n',12,
                     grammar='root ::= '+choices(options),slot=1)
    return options[key]


if __name__ == '__main__':
    from moves import CASES
    log, = (Path(__file__).parents[1]/'orbit_holdout/evidence').glob('trial-*.jsonl')
    incident, = [v[0] for row in map(json.loads,log.read_bytes().splitlines()) if row['case']['key']=='b184'
                 for _,k,v in row['events'] if k=='speech' and v[1]]
    stages = []
    gold = [y for _,y in CASES]
    with Engine() as engine:
        for mode in (True,False):
            times = []
            stage = []
            for speech, _ in CASES:
                t = time.perf_counter()
                stage.append(estimate(engine,speech,mode))
                times.append(round(1000*(time.perf_counter()-t),1))
            stages.append(stage)
            score(mode,gold,stage)
            print('cold',times[0],'median',median(times[1:]),'incident',estimate(engine,incident,mode),flush=True)
    joint = [s if s==d else 'none' for s,d in zip(*stages)]
    score('joint',gold,joint)
    for i,values in enumerate(zip(gold,*stages,joint)):
        print(i, *values)
