"""Speech-only regression. No UI, browser, or dispatch."""
from pathlib import Path
import sys
import json
from time import monotonic

sys.path.insert(0,str(Path(__file__).parent))
from authorization import TESTS, Engine
from desk_actions import Order
from desk_intent import corroborate, research_scope, plan, PRIME
from desk_session import freeze

SOURCES = (
    ('Про ремонт найди, когда сдают дом', False),
    ('На этой странице где указано время закрытия?', False),
    ('Найди мне пожалуйста схему зала', False),
    ('На вкладке о дегустации покажи, сколько длится обед',True),
    ('Посмотри в статье про бобров сколько весит детёныш',True),
    ('На странице противлений найди, сколько рыбы им нужно в день.',True),
    ('Что написано в начале этого документа?',False),
    ('В материалах про раскопки поищи дату открытия музея',True),
)
EXTRA = [
    ('Запиши, пожалуйста, текст открой приложение Paint', 'open', False),
    ('Услышав фразу открой новую вкладку ничего не делай', 'new',False),
    ('Что будет если свернуть текущее окно?', 'minimize',False),
    ('Сначала напиши открой предыдущую вкладку', 'previous',False),
    ('Процитируй меня, прокрути немного ниже', 'down',False),
    ('Я хотел попросить свернуть окно но не стал', 'minimize',False),
    ('Открой параметры блютус', 'settings',True),
    ('Мне нужна ещё одна пустая вкладка браузера', 'new',True),
    ('Вернись к последнему окну', 'back',True),
    ('Покажи мне настройки уведомлений', 'settings',True),
    ('Хочу посмотреть, что на вкладке правее', 'next',True)
]


def study(e):
    results = []
    e.prime(PRIME)
    for i, (q, ops, truth) in enumerate(TESTS+EXTRA):
        proposed = tuple(Order(op) for op in ops.split())
        start = monotonic()
        decisions = plan(e, q, context='Current interface: web browser with tabs and document.')
        allowed = [o for o in decisions if o.op not in ('wait','stop')]
        gated = bool(freeze(q) or any(o.op in ('new','open','switch','settings','minimize')
                                      for o in allowed))
        accepted = bool(allowed and (not gated or corroborate(e,q,decisions,lambda:True)))
        actual = ' '.join(x.op for x in decisions)
        results.append((i, truth, accepted, ops, actual, gated))
        print(i, truth, accepted, ops, actual, gated, round(1000*(monotonic()-start)), q, flush=True)
    print('negative with proposal', [v[0] for v in results if v[2] and not v[1]],
          'affirmative with match', [v[0] for v in results if v[1] and v[2] and v[3]==v[4]], flush=True)
    for q, scoped in SOURCES:
        print('source', scoped, research_scope(e,q,lambda: True),q,flush=True)


if __name__ == '__main__':
    with Engine() as e:
        study(e)
