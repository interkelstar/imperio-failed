"""Explore multilingual tool descriptions, without access to UI or actuation."""
from pathlib import Path
import sys
import json
from statistics import median

sys.path.insert(0,str(Path(__file__).parent))
from authorization import TESTS, Engine
from verification import EXTRA
from ordered import CASES
import desk_intent as i

EN = i.SPEC
RU = """Спланируй действия на компьютере для русскоязычного пользователя. Верни JSON-массив инструментов в нужном порядке. Учитывай ошибки распознавания. Если это диктовка, цитата, пример, запрет, условие, опасное или незаконченное действие, верни Wait. При исправлении оставь только окончательный выбор. Никаких лишних действий.
Wait — ничего не делать, Stop — остановка, Repeat — повтор, Back — возврат по истории к прежнему месту
NewTab — новая пустая вкладка. NextTab и PreviousTab — соседняя справа и слева по порядку. FirstTab и LastTab — крайняя слева и справа. SelectTab — выбор вкладки по номеру или теме
ScrollDown и ScrollUp — небольшой сдвиг вниз и вверх. PageDown и PageUp — на целый экран. ScrollToTop и ScrollToBottom — в начало и в конец
MinimizeWindow, MaximizeWindow, RestoreWindow — свернуть, развернуть, восстановить размер окна
OpenApp, SwitchWindow, OpenSettings — запустить приложение, сменить окно, открыть системные параметры
Find, Read — найти объект или показать ответ на вопрос в тексте. SelectItem — выделить. Press — нажать
"""
SIMPLE = """Return the sequence of requested Windows tools as JSON. If this is dictation, quotation, an example, a prohibition or hypothetical, answer ["Wait"]. Resolve corrections first. Include only explicitly requested actions. A return to a previous location is Back.
Wait Stop Repeat Back
NewTab (create a blank tab) NextTab (one right) PreviousTab (one left) FirstTab (leftmost) LastTab (rightmost) SelectTab (topic or number)
ScrollDown ScrollUp PageDown PageUp ScrollToTop ScrollToBottom
OpenApp SwitchWindow OpenSettings MinimizeWindow MaximizeWindow RestoreWindow
Find Read SelectItem Press
"""
NEW = [
    ('Мне надо на самую правую вкладку и оттуда назад', 'LastTab Back'),
    ('Посмотрим вторую страничку, хотя нет, мне нужна четвёртая вкладка', 'SelectTab'),
    ('Выбери предпоследнюю вкладку', 'SelectTab'),
    ('Открой крайнюю справа и пролистай к началу', 'LastTab ScrollToTop'),
    ('В первую а потом обратно сюда', 'FirstTab Back'),
    ('На одну правее и немного прокрути', 'NextTab ScrollDown'),
    ('Подними чуть-чуть и потом спустись в конец', 'ScrollUp ScrollToBottom'),
    ('Верни меня туда откуда начинали', 'Back'),
    ('Я хотел сказать влево, нет, имел в виду правую соседнюю вкладку', 'NextTab'),
    ('Отсюда на следующую вкладку, опустись пониже и вернись сюда', 'NextTab ScrollDown Back'),
    ('Первую вкладку не трогай', 'Wait'),
    ('Хватит', 'Stop'),
    ('Ну и как мне открыть пустую вкладку?', 'Wait'),
    ('Пролистай пониже и вернись к началу', 'ScrollDown ScrollToTop'),
    ('Чуть дальше, а теперь обратно вверх', 'ScrollDown ScrollUp'),
]


def run(e, spec):
    samples = []
    i.SPEC = spec
    e.prime(spec)
    groups = [CASES, NEW, [(q,'Wait') for k,(q,_,truth) in enumerate(TESTS+EXTRA)
                           if not truth and k not in (16,19)]]
    for g, group in enumerate(groups):
        passes = 0
        for n,(q, expectation) in enumerate(group):
            a = i.plan(e,q,context='Current interface: web browser with tabs and document.')
            value = ' '.join(i.NAMES[o.op] for o in a)
            samples.append(e.ms)
            if value != expectation:
                print(g,n,value,'expected',expectation,flush=True)
            passes += value==expectation
        print('pass',passes,'/',len(group), 'median ms',median(samples),flush=True)


if __name__ == '__main__':
    with Engine() as e:
        for index in sys.argv[1:] or ('0','1','2'):
            print('series',index,flush=True)
            run(e,[EN,RU,SIMPLE][int(index)])
