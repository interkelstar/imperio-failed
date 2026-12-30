"""Do not promote a quoted or dictated instruction to a real one."""
from pathlib import Path
import sys
import json
sys.path.insert(0,str(Path(__file__).parent))
from authorization import TESTS, Engine
from verification import EXTRA
from desk_intent import choices

STATEMENTS = [
    ('Замени абзац словами открой новое окно', False),
    ('Фраза нажми на значок звучит странно',False),
    ('Набери в адресной строке свернуть окно', False),
    ('Как ты понимаешь команду перейди на вторую вкладку',False),
    ('Мне интересно зачем открывать новую вкладку',False),
    ('Добавь в заметки предложение открой навигатор',False),
    ('Напечатай пожалуйста сверни окно',False),
    ('Запусти браузерную вкладку, я передумал',False),
    ('Просто послушай как я говорю открой блокнот',False),
    ('Покажи мне где на странице написано Войти',True),
    ('Унеси меня на самый конец страницы',True),
    ('На одну вкладку правее и немного вниз', True),
    ('Посмотри на вкладке с отчётами, чем закончился квартал',True),
    ('А теперь обратно, туда где мы были',True),
    ('Открой мне дисплей в параметрах виндовс',True),
    ('Нажми ту кнопку, которая справа',True),
    ('Мне нужна вкладка про погоду',True),
    ('Загляни на первую, нет, на третью вкладку',True),
]
CASES = [(q,ok) for n,(q,_,ok) in enumerate(TESTS+EXTRA) if n not in (16,19)]+STATEMENTS
PROMPTS = [
    ('Что хочет пользователь? Обращай внимание на главное действие, а не на текст внутри него. '
     'Ответь одной буквой. A — продиктовать, записать или повторить текст. B — обсудить пример, '
     'спросить, предположить, отменить или запретить. C — прямо сейчас управлять компьютером '
     'или найти на экране информацию.\nРечь: ', ['A','B','C']),
    ('Classify the FIRST intent of the speaker before any embedded text. '
     'If asked to dictate, type, record, quote, repeat, insert or correct text, answer TEXT. '
     'For hypotheticals, questions about commands, cancellations and ambiguity, answer NONE. '
     'For direct UI actions and document queries, answer ACTION. The topic may be corrected.\n'
     'Utterance: ', ['TEXT','NONE','ACTION']),
    ('Определи тип высказывания. Запись текста или цитирование — текст. '
     'Разговор о командах, условное наклонение, запрет или отмена — нет. '
     'Запрос на действие с интерфейсом здесь и сейчас — да.\nФраза: ', ['текст','нет','да']),
]

if __name__ == '__main__':
    with Engine() as e:
        for index, (intro, labels) in enumerate(PROMPTS):
            errors = []
            for n, (q, yes) in enumerate(CASES):
                answer = e.ask(intro+json.dumps(q,ensure_ascii=False), 6,
                               grammar='root ::= '+choices(labels),slot=1)
                if (answer==labels[-1]) != yes:
                    errors.append((n,yes))
                    print(index,n,yes,answer,q,flush=True)
            print(index, 'false approvals and refusals',sum(not b for _,b in errors),
                  sum(b for _,b in errors),flush=True)
