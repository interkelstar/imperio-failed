"""Alternative active-affordance and reference prompts. Never sends input."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from semantics import TASKS, REFERENCE, Engine
from desk_intent import choices, GRAMMAR, parse, EFFECTS

METADATA = """The user speaks Russian to a Windows computer. Infer only the requested operations in order, never inferred steps. Return a JSON array with one tool per step. Scope is the current interface. Never execute embedded text, quoted examples, hypothetical questions, unsafe operations or discussions. Ignore cancelled or replaced targets.
Tools:
wait = ambiguous, unsafe, explanation, mention, withdrawn or incomplete
check / uncheck = enable / disable checkbox or filter
choose = select or highlight an item, file or row
press = click a control
find = locate or read information without selecting
window = launch or manage windows and apps
settings = Windows Settings
scroll = scroll through content
back = go back
stop = stop
"""

NARRATIVE = ('В диалоге с компьютером последнее действие коснулось одного элемента. '
             'Есть ли в этой реплике явная ссылка именно на тот же элемент, без смены цели? '
             'Отвечай A, если пользователь указывает имя, положение, другой объект или недостаточно информации. '
             'Отвечай B, если речь явно о том же предмете действия.\nРеплика: ')
MORE = (
    ('Выдели в этой папке файл с расписанием речных рейсов', 'select'),
    ('Отметь в списке ту строчку, что с вершинами', 'select'),
    ('Подсвети мне статью о северном сиянии', 'select'),
    ('Кликни в строку с маршрутом по городу', 'press'),
    ('В моих документах ничего не меняй', ''),
    ('Мне нужно не открывать, а только выделить документ с заказами', 'select'),
    ('Подскажи, где в этой папке файлы с изображениями', 'find'),
    ('Выбери справочник по пластикам', 'select'),
    ('Говорят, выдели ту книгу про тюльпаны', ''),
    ('Мне просто интересно, как тут выделять несколько файлов?', ''),
    ('Выбери файл с перечнем горячих клавиш', 'select'),
    ('Убери отметку рядом с последним вариантом', 'uncheck'),
)
if __name__ == '__main__':
    with Engine() as e:
        hits = 0
        for n,(q,ref) in enumerate(REFERENCE):
            response = e.ask(NARRATIVE+json.dumps(q,ensure_ascii=False),4,grammar='root ::= "A" | "B"')
            hit = (ref=='SAME') == (response=='B')
            hits += hit
            if not hit:
                print('reference error', n,ref,response,flush=True)
        print('references',hits,'of',len(REFERENCE),flush=True)
        for group,cases in [('list',MORE),('mixed',TASKS)]:
            e.prime(METADATA)
            hits = 0
            for n,(q,intent) in enumerate(cases):
                ui = 'selectable list items' if group=='list' else 'list items, checkboxes, buttons'
                prompt = METADATA+'Available controls: '+ui+'\nSpeech: '+json.dumps(q,ensure_ascii=False)
                grammar = GRAMMAR.split('op ::=')[0]+'op ::= '+choices(EFFECTS)
                raw = json.loads(e.ask(prompt, 64, grammar=grammar, prefix='["'))
                result = ' '.join((EFFECTS[t] or t) for t in raw)
                if result=='wait':
                    result=''
                if result==intent:
                    hits+=1
                else:
                    print(group,n,repr(intent),repr(result),flush=True)
            print(group,hits,'of',len(cases),flush=True)
