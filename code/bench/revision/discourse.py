"""Calibrate reported-speech vetoes with natural labels and no UI access."""
from pathlib import Path
import sys
import json
from statistics import median
sys.path.insert(0,str(Path(__file__).parent))
from frame import HELD, PUBLISHED
from desk_engine import Engine
from desk_intent import choices
from desk_session import automatic_text

VARIANTS = [
    ('Who actually gives the instruction in this Russian speech? Consider all sentences together. '
     'Respond user for a direct current request to the assistant. Respond other if the user is presenting '
     'an example or reporting, quoting, translating, explaining or dictating an instruction. '
     'Pay attention to any introduction, even before a full stop.', ('user','other')),
    ('Есть ли в высказывании указание на то, что команда приведена для примера, '
     'диктуется как текст или пересказывается, а не адресована собеседнику? '
     'Учитывай весь текст, в том числе самое начало. Ответь да или нет.', ('нет','да')),
    ('You are listening for quotations in speech. Is there evidence that the speaker is referring to '
     'an instruction from a different source, giving an example of a command or quoting someone? '
     'ASR can put a period instead of a colon before a quotation. Output yes only for evidence '
     'of quotation, no for a direct request.', ('no','yes')),
]


def run(e, group, samples, i):
    description, labels = VARIANTS[i]
    wrong, veto, costs = [], [], []
    head = description+'\nSpeech: '
    e.prime(head)
    for k,speech,expected in samples:
        answer = e.ask(head+json.dumps(automatic_text(speech),ensure_ascii=False)+'\nAnswer:', 6,
                       grammar='root ::= '+choices(labels))
        if (answer==labels[1]) != expected:
            (wrong if expected else veto).append(k)
        costs.append(e.ms)
    print(group, i, 'ms',median(costs), 'missed',wrong, 'false veto',veto, flush=True)


if __name__ == '__main__':
    with Engine() as engine:
        for i in range(len(VARIANTS)):
            run(engine, 'regression', PUBLISHED+HELD, i)
