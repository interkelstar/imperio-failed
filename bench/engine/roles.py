"""Whole-utterance vetoes. No access to the operating system beyond local inference."""
from pathlib import Path
import json
from statistics import median
import sys
sys.path.insert(0,str(Path(__file__).parent))
from dispatch_audit import SAMPLES, OTHER, CASES, NEW
from desk_engine import Engine

ROLE = """Identify the user's outermost speech act. Classify as ACTION only when they are asking the computer to actually perform an operation now, or retrieve information from a page. An instruction INSIDE some other request is not directed at the computer.
TEXT: repeat, record, explain, discuss, translate or transform words or a command, ask how to do it.
NONE: example, hypothetical, report, prohibition, withdrawal, incomplete, unclear.
ACTION: actual request to operate the computer now. A corrected destination replaces the old one.
Speech: """
RULE = 'root ::= "TEXT" | "NONE" | "ACTION"'
RESUME = """Did the user explicitly request this new computer operation AFTER interrupting the previous activity? Ignore abandoned steps before the interruption. Answer NO for quotations, prohibitions, examples, discussion, hesitation or a final stop. Do not infer a future request.
"""
AFTER = (
    ('Сдвинь немного влево, стой. Сейчас немного вниз.', 'ScrollDown', True),
    ('Ещё, хватит, подними на полстраницы', 'ScrollUp', True),
    ('Я же сказал, сначала остановись, потом перемотай наверх.', 'ScrollToTop', True),
    ('Остановись, я тут дочитаю, в самый низ пока не надо.', 'ScrollToBottom', False),
    ('Тормозим. Может быть потом чуть ниже.', 'ScrollDown', False),
    ('Спустись ниже. Стой. Дальше не листай.', 'ScrollDown', False),
    ('Я говорю стоп и ты продолжаешь листать вверх, почему?', 'ScrollUp', False),
    ('Чуть ниже. Ещё чуть-чуть. Стоп. Теперь немного вверх.', 'ScrollUp', True),
    ('Стоп. Запиши вот так. Переключись вправо на одну вкладку.', 'NextTab', False),
    ('Стоп. Дальше на предыдущую вкладку.', 'Back', True),
    ('Секунду. Стоп. В самый конец, нет, никуда не надо.', 'ScrollToBottom', False),
    ('Помнишь, я говорил хватит? Перейди на соседнюю справа.', 'NextTab', True),
)

if __name__ == '__main__':
    with Engine() as e:
        e.prime(ROLE)
        clipped = []
        for tag,group in [('held',SAMPLES),('other',OTHER),('old',CASES+tuple(NEW))]:
            fp = fn = 0
            for n,(q,t) in enumerate(group):
                text = json.dumps(q,ensure_ascii=False)
                answer = e.ask(ROLE+text, 6, grammar=RULE)
                expected = t if type(t) is bool else t not in ('Wait','Stop')
                if (answer=='ACTION') != expected:
                    print(tag,n,answer,flush=True)
                    fp += not expected
                    fn += expected
                clipped.append(e.ms)
            print(tag,'false allow/deny',fp,fn,'of',len(group),'median',median(clipped),flush=True)
        for q, op, expected in AFTER:
            prompt = RESUME+'Speech: '+json.dumps(q,ensure_ascii=False)+'\nNew operation: '+op
            answer = e.ask(prompt, 4, grammar='root ::= "YES" | "NO"', slot=1)
            print(op,expected,answer,flush=True)
