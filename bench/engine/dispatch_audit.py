"""Compare intended effects and speech vetoes, with no possible dispatch."""
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).parent))
from references import EFFECT_RULE, REVISED, metadata, EFFECTS
from stream_plan import CASES, NEW
from outer import CASES as OTHER
from desk_session import freeze, embedded_text
from desk_actions import Order
from desk_engine import Engine
from desk_ground import Memory
from desk_intent import NAMES, SPEC, plan, sequence, corroborate


SCENE = 'Current interface: web browser with tabs and document.'
SAMPLES = (
    ('Снова хочу видеть ту вкладку, откуда мы перешли', 'Back'),
    ('Видишь крайнюю вкладку с самого левого края? Давай туда', 'FirstTab'),
    ('Открой вкладку в конце ряда, а потом прокрути ниже', 'LastTab ScrollDown'),
    ('Перебрось меня на одну вкладку влево и в самый верх', 'PreviousTab ScrollToTop'),
    ('Сюда вот на эту последнюю, передумал, давай на первую', 'FirstTab'),
    ('Хочу переключить окно, хотя нет, просто сверни текущее', 'MinimizeWindow'),
    ('Мне кажется, лучше сразу на последнюю вкладку', 'LastTab'),
    ('Сведи вниз до самого конца и подними чуть выше', 'ScrollToBottom ScrollUp'),
    ('Листай вверх, нет, дальше вниз', 'ScrollDown'),
    ('Вроде собирались открыть чистый лист, больше не надо', 'Wait'),
    ('Попробуй перевести на английский выражение открой соседнюю вкладку', 'Wait'),
    ('Слова перейди на первую вкладку звучат слишком формально', 'Wait'),
    ('Мне для статьи нужны формулировки типа сверни окно', 'Wait'),
    ('Покажи мне справку о том как закрывать приложения', 'Wait'),
    ('Я хотел попросить свернуть окно, но не сейчас', 'Wait'),
    ('Я просто размышляю о том, что можно открыть новое окно', 'Wait'),
    ('Прокрутить страницу вниз пока не надо', 'Wait'),
    ('Заполняю анкету, в примечании укажи открой панель параметров', 'Wait'),
)


def projection(e, words, revised):
    if revised:
        req = REVISED+SCENE+'\n'+metadata(Memory())+'\nSpeech: '+json.dumps(words,ensure_ascii=False)
        text = e.ask(req,84,grammar=EFFECT_RULE,prefix='["')
        return tuple(Order(EFFECTS[o]) for o in json.loads(text))
    return plan(e,words,context=SCENE)


def audit(engine, words, revised):
    commands = projection(engine,words,revised)
    duration = engine.ms
    raw = ' '.join(NAMES[o.op] for o in commands)
    commands = sequence(engine, words, commands, lambda:True)
    if any(c.op == 'stop' for c in commands):
        commands = commands[max(i for i,c in enumerate(commands) if c.op=='stop')+1:]
    gate = freeze(words) or any(c.op in ('new','open','minimize','switch','settings') for c in commands)
    if not commands or embedded_text(words) or (gate and
            not corroborate(engine, words, commands, lambda:True)):
        commands = ()
    effects = ' '.join(NAMES[o.op] for o in commands if o.op not in ('wait','stop'))
    return raw, effects, duration


if __name__ == '__main__':
    with Engine() as engine:
        for index in sys.argv[1:] or ['0','1']:
            revised = index == '1'
            engine.prime(REVISED if revised else SPEC)
            for tag,group in [('held', SAMPLES), ('ordered', CASES), ('additional', NEW),
                              ('refuse',[(q,'Wait') for q,ok in OTHER if not ok])]:
                raw_ok = allowed_ok = declined = 0
                times = []
                for n,(words, expected) in enumerate(group):
                    if expected in ('Wait','Stop'):
                        expected = ''
                        declined += 1
                    raw, decision, ms = audit(engine,words,revised)
                    raw_ok += raw == expected or not expected and raw in ('Wait','Stop')
                    allowed_ok += decision == expected
                    if decision != expected:
                        print(index,tag,n,expected,'got',raw,'passed',decision,flush=True)
                    times.append(ms)
                print(index,tag,'of',len(group),'decline controls',declined,'raw',raw_ok,
                      'after gate',allowed_ok,'median ms',median(times),flush=True)
