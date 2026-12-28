"""Compare interpretations of synthetic navigation references. No desktop access."""
from dataclasses import replace
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reference_cases import CASES, HISTORY, LAST, TITLES
from desk_access import Item, Refused, Scene, Window
from desk_actions import Order, Result
from desk_engine import Engine
from desk_ground import Memory, ground
from desk_intent import GRAMMAR, SPEC, TOOLS, choices, context_for, plan, sequence


# Isolate nomenclature and bounded history metadata. Retain all other tools.
RENAMED = dict(previous='OneTabLeft', next='OneTabRight', first='LeftmostTab',
               last='RightmostTab', back='HistoryReturn')
EFFECTS = {RENAMED.get(op, name): op for name, op in TOOLS.items()}
LABELS = {op: name for name, op in EFFECTS.items()}
REVISED = (SPEC[:SPEC.index('Wait, Stop, Repeat, Back')] +
           'Wait, Stop, Repeat, HistoryReturn (revisit the previous place by time, regardless of position)\n'
           'NewTab (create a blank tab), OneTabRight and OneTabLeft (exactly one step from active), '
           'LeftmostTab and RightmostTab (absolute ends of the strip), '
           'SelectTab (existing tab by number, subject or original identity)\n' +
           SPEC[SPEC.index('ScrollDown, ScrollUp'):])
EFFECT_RULE = GRAMMAR.split('op ::=')[0]+'op ::= '+choices(EFFECTS)

# Independent temporal vs spatial projection. No sample commands, screen
# strings, numbers, expected destinations or primary proposal enter the prompt.
RELATIONS = """Describe only the intended tab or window visits in chronological order.
Russian speech can revise a destination. Omit rejected choices. Use one label per visit.
LEFT and RIGHT are one adjacent tab. FIRST and LAST are absolute left and right ends.
RETURN revisits the place occupied immediately before the current one, independent of position.
ORIGIN refers to the original tab where the history began. TARGET is by subject or number.
REPEAT repeats the last operation. NONE for no clear request, negation, quotation or uncertainty.
Return labels separated by spaces."""
LINKS = {'LEFT': 'previous', 'RIGHT': 'next', 'FIRST': 'first', 'LAST': 'last',
         'RETURN': 'back', 'ORIGIN': 'tab', 'TARGET': 'tab', 'REPEAT': 'repeat'}
LINK_RULE = 'root ::= "NONE" | link (" " link){0,7}\nlink ::= '+choices(LINKS)
NAV = frozenset((*LINKS.values(), 'switch'))
WINDOW = Window(-1, -1, 'msedge.exe', 'Chrome_WidgetWin_1')
OTHER = Window(-2, -2, 'other.exe', 'Fixture')
INVENTORY = ((OTHER, 'Редактор'), (Window(-3, -3, 'third.exe', 'Fixture'), 'Справочник'))


def fixture(history):
    items = tuple(Item((chr(65+i),), 'TabItem', name, (80*i, 0, 80*i+75, 20),
                       True, True, frozenset({'SelectionItem'}), selected=i == 4)
                  for i, name in enumerate(TITLES))
    scene = Scene(WINDOW, 'Fixture', items, 0.)
    memory = Memory(window=WINDOW, last=LAST[history],
                    tabs=tuple((key,) for key in HISTORY[history]),
                    previous=OTHER if history == 'window' else None)
    return scene, memory


def metadata(memory):
    scope = 'tab' if memory.tabs else 'window' if memory.previous else 'none'
    prior = LABELS[memory.last] if memory.last else 'none'
    return f'Previous location type: {scope}. Last completed operation: {prior}.'


def proposal(engine, case, variant, base):
    scene, memory = fixture(case.history)
    speech = json.dumps(case.words, ensure_ascii=False)
    if variant == 'standard':
        history = (Order(memory.last),) if memory.last else ()
        orders = plan(engine, case.words, history, context=context_for(scene))
    elif variant == 'effects':
        prompt = REVISED+context_for(scene)+'\n'+metadata(memory)+'\nSpeech: '+speech
        text = engine.ask(prompt, 84, grammar=EFFECT_RULE, prefix='["')
        orders = tuple(Order(EFFECTS[o]) for o in json.loads(text))
    else:
        # Refine only a proposed navigation plan of matching length. Never
        # create a step or transfer a tab operation to a window or vice versa.
        if not base or any(o.op not in NAV for o in base):
            return base, 0
        prompt = RELATIONS+'\n'+metadata(memory)+'\nSpeech: '+speech
        result = engine.ask(prompt, 24, grammar=LINK_RULE).split()
        if len(result) != len(base) or 'NONE' in result:
            return (), engine.ttft_ms
        orders = []
        for i, (link, old) in enumerate(zip(result, base)):
            op = LINKS[link]
            old_window = old.op == 'switch' or old.op == 'back' and not i and memory.previous
            if old_window and link == 'TARGET':
                op = 'switch'
            new_window = op == 'switch' or op == 'back' and not i and memory.previous
            if bool(old_window) != bool(new_window) or op == 'repeat' and old.op != 'repeat':
                return (), engine.ttft_ms
            orders.append(Order(op))
        return tuple(orders), engine.ttft_ms
    ttft = engine.ttft_ms
    return sequence(engine, case.words, orders, lambda: True), ttft


def trace(engine, case, orders):
    scene, memory = fixture(case.history)
    visited = []
    for i, order in enumerate(orders):
        if order.op in ('stop', 'wait'):
            continue
        if order.op not in NAV:
            visited.append('!'+order.op)
            break
        try:
            action = ground(engine, None, lambda: True, case.words, order, scene,
                            memory, commands=orders, index=i)
        except Refused:
            break
        if action.op == 'switch':
            visited.append('O' if action.window == OTHER else 'X')
            after = Scene(action.window, 'Fixture', (), 0.)
        elif action.op == 'tab':
            visited.append(action.item.uid[0])
            after = replace(scene, items=tuple(replace(t, selected=t.uid == action.item.uid)
                                                for t in scene.items))
        else:
            visited.append('!'+action.op)
            break
        memory.remember(scene, order, Result(after), action)
        scene = after
    return ' '.join(visited)


def run():
    start = clock()
    base = {}
    with patch('desk_ground.inventory', return_value=INVENTORY), \
            Engine('vulkan', cancelled=lambda: clock()-start > 120) as engine:
        for variant, prefix in [('standard', SPEC), ('effects', REVISED), ('projection', RELATIONS)]:
            engine.prime(prefix)
            rows = []
            for idx, case in enumerate(CASES):
                begin = clock()
                orders, first = proposal(engine, case, variant, base.get(idx))
                if variant == 'standard':
                    base[idx] = orders
                plan_ms = round(1000*(clock()-begin))
                got = trace(engine, case, orders)
                rows.append(dict(index=idx, family=case.family, expect=case.trace, got=got,
                                 plan=' '.join(o.op for o in orders), correct=got == case.trace,
                                 ttft=first, plan_ms=plan_ms, total_ms=round(1000*(clock()-begin))))
                print(variant, json.dumps(rows[-1]), flush=True)
            active = [r for r in rows if r['ttft']]
            print(variant, 'exact', sum(r['correct'] for r in rows),
                  'wrong_nonempty', sum(bool(r['got']) and not r['correct'] for r in rows),
                  'active', len(active), 'median_ttft_plan_total',
                  *(median(r[k] for r in active) for k in ('ttft', 'plan_ms', 'total_ms')),
                  'elapsed_s', round(clock()-start, 1), flush=True)


if __name__ == '__main__':
    run()
