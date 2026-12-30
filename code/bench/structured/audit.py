"""Reconcile the published synthetic logs with the sealed questions. No UIA or models."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from trial import HELD, load
from fixture import SAMPLE


def require(condition):
    if not condition:
        raise ValueError('inconsistent evidence')


def read(name):
    rows = [json.loads(line) for line in (HERE/'evidence'/name).read_text('utf8').splitlines()]
    require(rows[-1] == {'event': 'complete'} and all(r['event'] != 'error' for r in rows))
    return rows


def answers():
    cases = load()
    logs = read('held.jsonl')
    require(logs[0]['sha'] == HELD)
    trials = {}
    for r in logs:
        if r['event'] not in ('answer', 'control'):
            continue
        i, layout, method = key = r['index'], r['layout'], r['method']
        require(key not in trials and (i < len(cases)) == (r['event'] == 'answer'))
        if i < len(cases):
            rows, target = cases[i][3:]
        else:
            rows, target = (SAMPLE[3], SAMPLE[4]) if i == len(cases) else (SAMPLE[3][1:], None)
        require(r['target'] == (list(target) if target is not None else None))
        require(r['snapshot_ms'] >= 0 and r['total_ms'] >= r['inference_ms'] >= 0)
        if method == 'bound':
            require(r['kind'] == ('grid' if layout == 'table' else 'groups') and r['join_ms'] >= 0)
        if 'verify_ms' not in r:
            require(r['status'] == ('miss' if target is not None else 'refusal'))
        else:
            pos = r['observed']
            if method == 'bound':
                require(pos is not None)
            if pos is not None:
                a, b = pos
                require(0 <= a < len(rows) and 0 <= b < len(rows[a]))
                require(r['value'] == (target is not None and
                                        rows[a][b] == rows[target[0]][target[1]]))
            exact = target is not None and list(target) == pos and r['value']
            require(r['status'] == ('exact' if exact else
                                     'wrong' if target is not None else 'false_answer'))
        trials[key] = r
    require(set(trials) == set(product(range(len(cases)+2), ('table', 'cards'), ('flat', 'bound'))))
    for method in ('flat', 'bound'):
        paired = Counter()
        for i in range(len(cases)):
            paired[tuple(trials[i, layout, method]['status'] for layout in ('table', 'cards'))] += 1
        print(method, 'table/cards pairs', dict(paired))
        for layout in ('table', 'cards', 'both'):
            entries = [r for (i, l, m), r in trials.items()
                       if i < len(cases) and method == m and layout in (l, 'both')]
            timings = {k: median(r[k] for r in entries if k in r)
                       for k in ('snapshot_ms', 'join_ms', 'inference_ms', 'verify_ms', 'total_ms')
                       if any(k in r for r in entries)}
            print(method, layout, dict(Counter(r['status'] for r in entries)), timings)
            if layout == 'both':
                continue
            summary, = [r for r in logs if r['event'] == 'summary'
                        and r['layout'] == layout and r['method'] == method]
            require(timings == summary['medians'] and summary['counts'] == Counter(
                r['status'] for r in entries))
            print('controls', [trials[i, layout, method]['status']
                               for i in (len(cases), len(cases)+1)])


def mutations():
    logs = read('probe.jsonl')
    for layout in ('table', 'cards'):
        events = [r for r in logs if r['event'] == 'mutation' and r['layout'] == layout]
        require([r['phase'] for r in events] == [0, 1, 2, 3])
        require(events[1]['same_leaf'] and events[2]['same_text'])
        require(all(r['structure_changed'] and r['flat_rejected'] and r['bound_rejected']
                    for r in events[1:]))
    print('Stale probes verified')


if __name__ == '__main__':
    mutations()
    answers()
