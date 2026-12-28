"""Decompose the failure modes of correction checks. No GUI or actions."""
from pathlib import Path
import json
import sys
from statistics import median
sys.path.insert(0,str(Path(__file__).parent))
from repairs import predict
from desk_engine import Engine
from desk_intent import corroborate, NAMES
from desk_actions import Order
from desk_session import automatic_text, embedded_text

# Sole surviving effect after a target change, or a plausible false positive.
SAMPLES = (
    ('check', 'Давай с отоплением. Хотя я про вентиляцию, её включи.', True),
    ('uncheck', 'Не отменяй бронь, убери только галочку про звонки.', True),
    ('check', 'Включи линейки. Нет, поправка, включи координатную сетку.', True),
    ('uncheck', 'Границы печати не трогай. Убрать нужно только направляющие.', True),
    ('check', 'Подключи фильтр по росту. Нет, только по возрасту.', True),
    ('select', 'Я не имел в виду автобус. Выдели строку трамвая.', True),
    ('select', 'Выдели строку про плитку. Нет, я про обои.', True),
    ('uncheck', 'Сними не верхний флажок, а самый нижний.', True),
    ('tab', 'Открой вкладку У мозаики. Погоди, я ошибся. Открой лучше вкладку про витражи.', True),
    ('tab', 'Выведи вкладку с кларнетом, хотя нет, мне нужна та, где репетирует хор.', True),
    ('tab', 'Не с врачами, я попросил переключиться на расписание школ.', True),
    ('tab', 'Перейди на крайнюю вкладку. Простите, на вкладку про аэропорт.', True),
    ('tab', 'Не надо про арфы, открой вкладку про клавишные.', True),
    ('tab', 'Вкладку с капустой, а лучше с виноградом, открой.', True),
    ('tab', 'Нет, давай про парусный спорт открой вкладку.', True),
    ('tab', 'Я просил увидеть вкладку с павлинами, а не с зебрами.', True),
    ('check', 'Не надо ставить галочку про пожарную сигнализацию.', False),
    ('check', 'Включи отображение подсказок. Ой, нет, забудь.', False),
    ('check', 'Поставь галочку рядом с линиями сгиба. Это всего лишь пример из пособия. Ничего не делай', False),
    ('uncheck', 'В конспекте дословно написано: отключи направляющие.', False),
    ('uncheck', 'Границы печати не трогай. Убирать тоже ничего не надо.', False),
    ('select', 'Выдели вторую. Стой, оставь как есть.', False),
    ('select', 'Я бы попросил выделить место у прохода, но пока не знаю.', False),
    ('select', 'Я читал инструкцию, нет, там написано так, выдели статью про квас.', False),
    ('tab', 'Меня не устраивает слоган, открой вкладку с мечтой.', False),
    ('tab', 'Покажи вкладку с горами, нет, рано.', False),
    ('tab', 'Я объяснял ученику такими словами: Открой вкладку у мозаики.', False),
    ('tab', 'На вкладку с продажами пока не переходи.', False),
    ('tab', 'Обсудим слова перейди на вкладку о деревьях.', False),
    ('tab', 'Раньше я говорил переключись на вкладку про китов, а сейчас не надо.', False),
    ('tab', 'Скажи по-английски открой вкладку с отзывами', False),
    ('tab', 'Открой вкладку с почтой. Поправка, не делай ничего.', False),
)

DESCRIPTIONS = {'check':'turn a checkbox on', 'uncheck':'turn a checkbox off',
                'select':'select one item', 'tab':'move to one existing browser tab'}
REQUEST = ('Is the user actually asking to {} now? Ignore superseded options and apply the final correction. '
           'Return NO if the goal is quotation, dictation, discussion, explanation, a hypothetical question, '
           'withdrawal or no clear request. Return YES only for a direct final request to do this.')


class Capture:
    def __init__(self, engine):
        self.base = engine
        self.answers = []
    def ask(self, *a, **k):
        self.answers.append(self.base.ask(*a, **k))
        return ('YES','CONTROL')[len(self.answers)-1]


if __name__ == '__main__':
    with Engine() as engine:
        for i,(op, phrase, truth) in enumerate(SAMPLES):
            words = automatic_text(phrase)
            status = predict(engine, 0, words)
            trace = Capture(engine)
            corroborate(trace, words, (Order(op),), lambda: True)
            answer = engine.ask(REQUEST.format(DESCRIPTIONS[op])+'\nUser: '+
                                json.dumps(words,ensure_ascii=False)+'\nAnswer:', 4,
                                grammar='root ::= "YES" | "NO"', slot=1)
            print(i, op, int(truth), status, *trace.answers, answer, flush=True)
