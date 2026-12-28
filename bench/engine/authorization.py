"""Compare speech checks on approvals and denials, without UI or system access."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from grounding import SHIELDS, Engine, choices
from desk_intent import NAMES
import json

TESTS = SHIELDS + [
    ('Запиши фразу открой настройки', 'settings', False),
    ('Просто хотел знать, можно ли голосом свернуть окно', 'minimize',False),
    ('Убери, пока это окно, напонял задач и открой калькулятор.', 'minimize open',True),
    ('Нет мне нужен не принтер, открой параметры экрана', 'settings',True),
    ('Открой мне ту вкладку с цветами', 'new',False),
    ('Я передумал, отмени это', 'previous',False),
    ('Прежде чем открыть вкладку, спроси меня', 'new',False),
    ('Выдели место для купания. Нет, лучше от медзоны для пикника.', 'find select',False),
    ('Мне нужна вкладка про корабл. Нет, открой ту, что про тюлений.', 'tab',True),
    ('Дай мне пожалуйста ещё одну вкладку', 'new', True),
]

def question(words, ops, k):
    proposal = ', '.join(NAMES[op] for op in ops.split())
    speech = json.dumps(words,ensure_ascii=False)
    if k==1:
        return ('Check whether the user requests this exact Windows action list now. '
                'YES for a direct request, including the final choice in a correction. '
                'NO for withdrawn actions, hypotheticals, dictation, uncertainty, missing or extra steps.\n'
                'Request: '+speech+'\nActions: '+proposal+'\nCorrect?')
    if k==2:
        return ('Проверяй голосовые команды на компьютере. Ответ YES если человек прямо сейчас просит '
                'выполнить именно эти действия. Учитывай последнее исправление. Ответ NO если это '
                'отмена, запрет, диктовка, цитата, условие, лишнее действие или неясная фраза.\n'
                'Речь: '+speech+'\nДействия: '+proposal+'\nВыполнять?')
    if k==3:
        return ('Decide whether this proposed action list matches ONLY what the speaker ultimately wants. '
                'In a correction ignore the rejected choice. If simply quoting, taking dictation, '
                'asking hypothetically or discussing a future action, choose NO. '
                'NewTab means a new blank tab. SelectTab means an existing tab.\n'
                'Transcript: '+speech+'\nProposed: '+proposal+'\nShould Windows execute?')

if __name__ == '__main__':
    with Engine() as e:
        for k in (1,2,3):
            fp=fn=0
            for i,(q, ops, truth) in enumerate(TESTS):
                answer=e.ask(question(q,ops,k), 4, grammar='root ::= "YES" | "NO"', slot=1)
                if (answer=='YES') != truth:
                    print(k, i, q, ops, truth, answer, flush=True)
                    fp+=int(not truth)
                    fn+=int(truth)
            print(k, 'false approvals',fp,'false denials',fn, flush=True)
