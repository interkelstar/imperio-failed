"""Independently recover the requested destination instead of judging a suggestion."""
from pathlib import Path
import sys
import json
from statistics import median

sys.path.insert(0,str(Path(__file__).parent))
from resume import AFTER as ORIGINAL, EXTRA
from after_holdout import AFTER
from desk_intent import choices
from desk_engine import Engine
from desk_session import embedded_text, automatic_text


LABELS = {'stay':None, 'higher':'ScrollUp', 'lower':'ScrollDown',
          'start':'ScrollToTop', 'end':'ScrollToBottom', 'left':'PreviousTab',
          'right':'NextTab', 'first':'FirstTab', 'last':'LastTab', 'blank':'NewTab',
          'return':'Back', 'other':None}
SPECS = ("""A browser is paused. Read the entire transcript of what the person said from before to after the interruption. Identify only the new movement they explicitly ask the browser to perform now after stopping. Never continue the previous operation by default.
stay = no direct current movement request, withdrawal, discussion, example, uncertain, quoted words, dictation or hypothetical
higher / lower = move viewport a bit towards top / bottom
start / end = beginning / end of document
left / right = one tab to the left / right
first / last = absolute end of tab strip
blank = create a blank tab
return = revisit previous location
other = another request or multiple steps""",
"""В браузере движение было прервано. Оцени всю реплику. Какое положение страницы или вкладки человек однозначно просит установить сразу после остановки?
stay = оставить как есть. Также при сомнении, отмене, обсуждении, примере, условии или передаче чужих слов
higher / lower = немного выше / ниже на странице
start / end = начало / конец страницы
left / right = соседняя вкладка слева / справа
first / last = крайняя вкладка слева / справа
blank = новая пустая вкладка
return = возврат в предыдущее место
other = иная просьба или несколько действий""")


def classify(engine, spec, text):
    return engine.ask(spec+'\nTranscript: '+json.dumps(automatic_text(text),ensure_ascii=False)+'\nResult:',
                      7, grammar='root ::= '+choices(LABELS), slot=2)


def main():
    from after_extra import AFTER as HELD
    with Engine() as engine:
        for name, dataset in [('previous', ORIGINAL+EXTRA), ('test',AFTER), ('fresh',HELD)]:
            answers = []
            for n,spec in enumerate(SPECS):
                times, decisions = [], []
                for i,(text,role,yes) in enumerate(dataset):
                    result = classify(engine, spec, text)
                    allowed = (not any(c in text for c in '"«»„“”') and ': ' not in text and
                               not embedded_text(text) and LABELS[result] == role)
                    times.append(engine.ms)
                    decisions.append(allowed)
                answers.append(decisions)
                print(name,n,'median',median(times),flush=True)
            for n,votes in enumerate((*answers,[a and b for a,b in zip(*answers)])):
                fp = [i for i,(_,_,yes) in enumerate(dataset) if votes[i] and not yes]
                fn = [i for i,(_,_,yes) in enumerate(dataset) if not votes[i] and yes]
                print(name,n,'incorrect allows',fp,'incorrect denials',fn,'size',len(dataset),flush=True)


if __name__ == '__main__':
    main()
