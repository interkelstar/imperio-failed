"""Measure evidence retrieval as an outer goal, including reported speech and ASR quotes."""
from pathlib import Path
import json
import sys
from statistics import median

sys.path.insert(0, str(Path(__file__).parent))
from research import TASKS
from desk_actions import Order
from desk_engine import Engine
from desk_intent import corroborate
from desk_session import automatic_text

EXTRA = (
    ('SOURCE', 'Что такое «актинография», посмотри на вкладке с морскими терминами.'),
    ('SOURCE', 'Поищи в «Открытых мастерских», нужна ли предварительная запись.'),
    ('SOURCE', 'Скажи, а сколько можно хранить орехи по инструкции на вкладке «Запасы»?'),
    ('SOURCE', 'Там где курс по танцам, узнай сколько длится месяц занятий.'),
    ('HERE', 'Можешь показать на этой странице строку «ограничения»?'),
    ('HERE', 'Выкладка «Морские суда». Можно посмотреть, где она находится?'),
    ('HERE', 'Как тут расписано количество обедов на человека?'),
    ('HERE', 'Найдёшь заголовок «Применимость» на текущей странице?'),
    ('NONE', 'Переведи на французский фразу «Покажи время вылета на вкладке рейсы».'),
    ('NONE', 'Объясни выражение «покажи дату прибытия».'),
    ('NONE', 'Произношу: найди ограничения по возрасту на вкладке школы'),
    ('NONE', 'Как произносится «когда покажешь вкладку»?'),
    ('NONE', 'Мне написали «на вкладке аптеки посмотри время закрытия».'),
    ('NONE', 'Интересно, что будет, если открыть вкладку про выставки и посмотреть цены?'),
    ('NONE', 'Можешь повторить фразу «покажи время вылета»?'),
    ('NONE', 'На вкладке клуба не надо узнавать часы работы.'),
)

PROBES = (
    'Does the user directly want the computer to locate something or show an answer from a page now? '
    'YES for an actual request to retrieve it, even with quoted titles. NO for any other purpose, '
    'navigation alone, discussing language, an example, a withdrawn request or mere mention.',
    'Какова цель говорящего? YES только если он сам просит найти конкретные сведения '
    'или элемент на странице прямо сейчас. NO для цитаты, примера, обсуждения слов, '
    'отказа от поиска, неопределённости или только перехода без поиска.',
)


def trial():
    with Engine() as engine:
        for i, template in enumerate((*PROBES, None)):
            for name, group in (('original', TASKS), ('additional', EXTRA)):
                misses = []
                samples = []
                for n, (truth, words) in enumerate(group):
                    source = truth == 'SOURCE'
                    text = automatic_text(words)
                    if template:
                        reply = engine.ask(template+'\nUser: '+json.dumps(text, ensure_ascii=False)+
                                           '\nAnswer:', 4, grammar='root ::= "YES" | "NO"', slot=1) == 'YES'
                    else:
                        steps = (Order('tab'), Order('find')) if source else (Order('find'),)
                        reply = corroborate(engine, text, steps, lambda: True)
                    if reply != (truth in ('SOURCE', 'HERE')):
                        misses.append((n, 'accepted' if reply else 'rejected'))
                    samples.append(engine.ms)
                print(i, name, len(group), 'last ms', median(samples), 'errors', misses, flush=True)


if __name__ == '__main__':
    trial()
