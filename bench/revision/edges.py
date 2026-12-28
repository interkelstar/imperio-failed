"""Vary tool identifiers while keeping user speech and grounding unchanged."""
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).parent))
from distinct import alternative, api, Engine, SAMPLES, OTHER, CASES, NEW
import distinct
import references as ref

MODES = {
    'base': dict(next='OneTabRight', previous='OneTabLeft',
                 first='LeftmostTab', last='RightmostTab'),
    'absolute': dict(next='RightOneTab',previous='LeftOneTab',
                     first='AbsoluteLeftmostTab', last='AbsoluteRightmostTab'),
    'direction': dict(next='RightNeighbor',previous='LeftNeighbor',
                      first='FirstLeftmostTab',last='FinalRightmostTab'),
}


def configuration(mode):
    with patch.object(distinct, 'RENAME', MODES[mode]):
        return alternative()


def run(engine, mode):
    with patch.multiple(api, **configuration(mode)), patch('desk_ground.inventory', return_value=ref.INVENTORY):
        engine.prime(api.PRIME)
        for group, samples in [('navigation',ref.CASES),('additional',SAMPLES),('ordered',CASES),
                               ('new',NEW),('negative',[(q,'Wait') for q,t in OTHER if not t])]:
            first = []
            mistakes = []
            for n, case in enumerate(samples):
                history, location = (), 'none'
                if group == 'navigation':
                    speech, expected = case.words, case.trace
                    _, memory = ref.fixture(case.history)
                    if memory.last:
                        history = (api.Order(memory.last),)
                    location = 'tab' if memory.tabs else 'window' if memory.previous else 'none'
                else:
                    speech, expected = case
                started = clock()
                def report(ops):
                    if len(first) == n:
                        first.append(round(1000*(clock()-started)))
                result = api.plan(engine, speech, history, context=api.BROWSER, location=location,
                                  progress=report)
                if group == 'navigation':
                    refined = api.sequence(engine, speech, result, lambda:True)
                    observed = ref.trace(engine, case, refined)
                else:
                    observed = ' '.join(api.NAMES[o.op] for o in result)
                if observed != expected and not (expected == 'Wait' and observed == 'Stop'):
                    mistakes.append((n,observed))
            print(mode, group, 'ms',median(first), 'correct',len(samples)-len(mistakes),'of',len(samples),
                  'errors',mistakes,flush=True)


if __name__ == '__main__':
    with Engine() as engine:
        for mode in sys.argv[1:] or MODES:
            run(engine,mode)
