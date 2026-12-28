"""Evaluate the external purpose of a correction on frozen text. No action or screen."""
import argparse
import json
from pathlib import Path
import sys
from statistics import median

sys.path.insert(0,str(Path(__file__).parent))
from desk_engine import Engine
from desk_intent import choices

LABELS = ('replace', 'multiple', 'decline')
TEMPLATES = (
    """A user speaks Russian to their computer. How many operations are they requesting now, after all corrections?
replace: one single actual new request, the old one was withdrawn or replaced.
multiple: at least two operations remain in effect, even if a part was corrected.
decline: no new explicit request, last command cancelled, ambiguous, quoting, writing or explaining words, hypothetical or merely describing something.
Choose based on the outer meaning. Words inside an example are never requests.""",
    """Сколько действий нужно действительно выполнить прямо сейчас по этой реплике? Учитывай только окончательное намерение. Исправленные и отменённые действия не нужны.
replace — просьбу заменили другой, в итоге осталась ровно одна явная просьба.
multiple — всё ещё просят выполнить два или больше действий.
decline — не просят действовать сейчас, неясно, отказ, диктовка, цитата, пример, обсуждение или вопрос о словах.""",
    """Does the Russian speaker actually want a single new instruction carried out after withdrawing a previous option?
A = yes, one clear replacement request remains.
B = no, the speaker still wants more than one step.
C = no, withdrawn or unclear. Also for reported speech, quotation, text, examples and hypotheticals.
Determine the actual intent of the whole statement, not the last imperative in isolation.""",
)


def predict(engine, mode, text):
    labels = ('A','B','C') if mode == 2 else LABELS
    prompt = TEMPLATES[mode]+'\nUser: '+json.dumps(text,ensure_ascii=False)+'\nAnswer:'
    output = engine.ask(prompt, 8, grammar='root ::= '+choices(labels), slot=1)
    return LABELS[labels.index(output)]


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', type=int, choices=range(len(TEMPLATES)), nargs='+', default=range(len(TEMPLATES)))
    args = parser.parse_args()
    from repairs_holdout import CASES
    with Engine() as engine:
        for mode in args.mode:
            results = []
            for n, (speech, expected) in enumerate(CASES):
                label = predict(engine, mode, speech)
                results.append((n, expected, label, engine.ms))
            print('mode', mode, 'ms', median(r[-1] for r in results),'correct',
                  sum(a == b for _,a,b,t in results), 'of', len(results),flush=True)
            for target in LABELS:
                print(target, 'as', {v:sum(a==target and b==v for _,a,b,t in results) for v in LABELS},
                      'mistakes', [n for n,a,b,t in results if a==target and b!=a], flush=True)
