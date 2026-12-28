"""Independent Russian descriptions of tab relationships and repair spans."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from relations import TAB, REPAIR, RETURN, choices, Engine, json

GROUPS = [
    ('Как выбирается нужная вкладка в начале просьбы, с учётом исправлений?',
     {'adjacent': 'соседняя, сдвиг на одну позицию',
      'end':'крайняя вкладка всего списка, первая или последняя',
      'history':'возврат туда, где находились', 'other':'по теме, номеру или неясно'}, TAB),
    ('Что пользователь имеет в виду? Различай самоисправление и последовательные шаги.',
     {'sequence':'нужно выполнить оба действия', 'correction':'передумал, нужна только последняя цель'}, REPAIR),
    ('Какая вкладка нужна в итоге?',
     {'adjacent':'соседняя слева или справа по порядку', 'return':'вернуться туда где были раньше'}, RETURN),
]


def study(e):
    for k,(prompt,labels,group) in enumerate(GROUPS):
        for style in ('letter','number'):
            success = 0
            keys = list('ABCD' if style=='letter' else '1234')[:len(labels)]
            options = '\n'.join(f'{a}. {b}' for a,b in zip(keys, labels.values()))
            for n,(q, truth) in enumerate(group):
                text = (prompt+'\n'+options+'\nРечь: '+json.dumps(q,ensure_ascii=False)+'\nОтвет:')
                answer = e.ask(text,4,grammar='root ::= '+choices(keys),slot=1)
                value = list(labels)[keys.index(answer)]
                if value != truth:
                    print(k,style,n,truth,value,flush=True)
                success += value==truth
            print(k,style,success,len(group),flush=True)


if __name__ == '__main__':
    with Engine() as e:
        study(e)
