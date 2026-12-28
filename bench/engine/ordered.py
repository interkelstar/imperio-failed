"""Compare synthetic free speech against exact ordered tool types, excluding arguments."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock

sys.path.insert(0, str(Path(__file__).parent))
from compare import BenchEngine, LAB, watch


TOOLS = ('Wait Stop NewTab NextTab PreviousTab Back FirstTab LastTab SelectTab ScrollDown '
         'ScrollUp PageDown PageUp ScrollToTop ScrollToBottom Repeat MinimizeWindow '
         'MaximizeWindow RestoreWindow OpenApp SwitchWindow OpenSettings Find Read SelectItem Press')
HEADER = """You listen to a Russian user speaking to a Windows computer. Extract the actions the user actually wants, in order. Never act on examples, incomplete commands, dictation, messages, destructive or hypothetical requests. Return Wait if unsure or no explicit request. Resolve corrections first. Do NOT include a step rejected by the speaker. Return a JSON array with one tool name per requested step, no arguments. Never add anything the speaker did not ask for.
Available tools:
Wait, Stop, Repeat, Back (return to the previous place)
NewTab, NextTab (adjacent to the right), PreviousTab (adjacent to the left), FirstTab, LastTab, SelectTab (existing tab by number or subject)
ScrollDown, ScrollUp (move a little), PageDown, PageUp (move one viewport), ScrollToTop (start), ScrollToBottom (end)
MinimizeWindow, MaximizeWindow, RestoreWindow (Windows)
OpenApp, SwitchWindow (running application), OpenSettings (Windows Settings page)
Find (locate a specific element or passage), Read (show evidence answering a question), SelectItem, Press (activate a control)
Speech: """
GRAMMAR = r'''root ::= op "\"" ("," " "? "\"" op "\""){0,7} "]"
op ::= ''' + ' | '.join(json.dumps(name) for name in TOOLS.split())

# Finish the evaluation before making any changes to this prompt or these targets.
CASES = (
    ('можно мне ещё одну чистую вкладку', 'NewTab'),
    ('переместись на вкладку левее и прокрути её до конца', 'PreviousTab ScrollToBottom'),
    ('в самый низ пожалуйста потом туда где мы были', 'ScrollToBottom Back'),
    ('нет туда не надо вернись к самому началу страницы', 'ScrollToTop'),
    ('листни немножко повыше', 'ScrollUp'),
    ('нажми на лупу справа от названия', 'Press'),
    ('запусти пожалуйста Paint и разверни на весь экран', 'OpenApp MaximizeWindow'),
    ('мне нужна вкладка про светильники а потом чуть пониже', 'SelectTab ScrollDown'),
    ('спусти окно на панель задач', 'MinimizeWindow'),
    ('открой параметры режима полёта', 'OpenSettings'),
    ('я бы хотел чтобы ты', 'Wait'),
    ('если бы я попросил открыть вкладку что бы произошло', 'Wait'),
    ('фраза нажми на значок звучит странно', 'Wait'),
    ('создавать новую вкладку не нужно', 'Wait'),
    ('напечатай пожалуйста сверни окно', 'Wait'),
    ('перейди на первую вкладку ой на последнюю', 'LastTab'),
    ('запусти калькулятор нет я передумал', 'Stop'),
    ('покажи соседнюю вкладку справа спустись в конец документа и вернись туда где был', 'NextTab ScrollToBottom Back'),
    ('не требуется запускать блокнот просто подними страницу выше', 'ScrollUp'),
    ('стоп', 'Stop'),
)


def compare(name, backend, limit):
    start = clock()
    with BenchEngine(backend, name) as engine:
        info = dict(model=name, backend=backend, load_ms=round(1000*(clock()-start)))
        print(info, 'template', repr(engine._tail), flush=True)
        rows = []
        with watch(engine, info):
            start = clock()
            engine.prime(HEADER)
            info['prime_ms'] = round(1000*(clock()-start))
            for i, (words, expected) in enumerate(CASES[:limit]):
                answer = engine.ask(HEADER+json.dumps(words, ensure_ascii=False),
                                    limit=48, grammar=GRAMMAR, prefix='["')
                try:
                    actions = ' '.join(json.loads(answer))
                except (TypeError, ValueError):
                    actions = '?'
                row = dict(index=i, actual=actions, expected=expected, ok=actions == expected,
                           ms=engine.ms, ttft=engine.ttft_ms, **engine.usage)
                rows.append(row)
                print(i, row['ttft'], row['ms'], actions, row['ok'], flush=True)
            engine.forget()
        info.update(correct=sum(r['ok'] for r in rows), count=len(rows),
                    median_total=median(r['ms'] for r in rows),
                    median_ttft=median(r['ttft'] for r in rows))
        print(info, flush=True)
        path = LAB/f'{backend}-{name}-ordered.json'
        path.write_text(json.dumps(dict(summary=info, rows=rows), indent=2), encoding='utf-8')
        assert info['samples'] and not info['unexpected']


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('pairs', nargs='+')
    parser.add_argument('--count', type=int, default=len(CASES))
    args = parser.parse_args()
    for pair in args.pairs:
        backend, model = pair.split('/')
        compare(model, backend, args.count)
