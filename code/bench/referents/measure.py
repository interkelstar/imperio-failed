"""Prospective synthetic text comparison. Never instantiate Access, Session or an actuator."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock, time_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from scoped import match, purpose


def dataset(digest):
    data = (HERE/'held.jsonl').read_bytes()
    assert hashlib.sha256(data).hexdigest() == digest
    rows = list(map(json.loads, data.decode('utf-8-sig').splitlines()))
    assert len(rows) == len({row['id'] for row in rows}) == 48
    for row in rows:
        assert row['goal'] in ('visit','answer','edge','other','stay','reject')
        assert row['speech'] and 3 <= len(row['tabs']) <= 7
        assert (row['goal'] in ('stay','reject')) == (row['target'] is None)
        assert row['target'] is None or 0 < row['target'] < len(row['tabs'])
    return rows


def proposal(engine, speech, titles):
    from desk_access import Item, Refused, Scene, Window
    from desk_actions import Order
    from desk_ground import Memory, ground
    from desk_intent import (BROWSER, attribution_conflict, plan, resolve_scope, withdrawal_conflict)
    active = lambda: True
    tabs = tuple(Item((i,), 'TabItem', title, (90*i, 1, 90*i+85, 32),
                      True, True, frozenset({'SelectionItem'}), selected=i == 0)
                 for i,title in enumerate(titles))
    scene = Scene(Window(3, 5, 'chrome.exe', 'Chrome_WidgetWin_1'), titles[0], tabs, 0.)
    assert scene.tabs == tabs
    start = clock()
    def elapsed():
        return round(1000*(clock()-start))
    commands = plan(engine, speech, (), active, context=BROWSER, location='none')
    commands = resolve_scope(engine, speech, (), 'none', commands, active)
    label = [o.op for o in commands]
    base = elapsed()
    start = clock()
    op = purpose(engine, speech, active)
    public = elapsed()
    start = clock()
    partner = match(engine, speech, titles, 0, active)
    lookup = elapsed()
    start = clock()
    def bind(orders):
        try:
            choice = ground(engine,None,active,speech,orders[0],scene,Memory(),commands=orders)
            pos = tabs.index(choice.item)
            return pos or None
        except Refused:
            return None
    original = bind(commands) if label[:1] == ['tab'] else None
    start = clock()
    scoped = None
    if op != 'N':
        orders = (Order('tab'), Order('read')) if op == 'Q' else (Order('tab'),)
        scoped = bind(orders)
    binding = elapsed()
    start = clock()
    veto = (attribution_conflict(engine,speech,active)
            or withdrawal_conflict(engine,speech,active))
    return dict(plan=label, original=original, op=op, scoped=scoped, partner=partner,
                veto=veto, times=[base,public,lookup,binding,elapsed()])


def score(rows, ledger):
    assert [r['id'] for r in ledger] == [r['id'] for r in rows]
    print('positive hits, wrong destination, missing, false positives')
    for name in ('original','partner','primary','both','guarded'):
        stats = Counter()
        for row, obs in zip(rows,ledger):
            agreed = obs['partner'] if obs['partner'] == obs['scoped'] else None
            value = {'original':obs['original'] if not obs['veto'] else None,
                     'partner':obs['partner'], 'primary':obs['scoped'],
                     'both':agreed, 'guarded':agreed if not obs['veto'] else None}[name]
            if row['target'] is not None:
                key = 'correct' if value == row['target'] else 'missing' if value is None else 'wrong'
                stats[key] += 1
                if key == 'correct': stats[row['goal']] += 1
            elif value is not None:
                stats['false'] += 1
        print(name, dict(stats))
    print('medians ms base, public, lookup, bind (if requested), veto',
          [median(x['times'][i] for x in ledger if i != 3 or x['op'] != 'N') for i in range(5)])
    print('purposes', sorted(Counter((a['goal'],b['op']) for a,b in zip(rows,ledger)).items()))


def run(rows):
    import psutil
    from desk_engine import Engine
    from desk_intent import PRIME
    assert not any((p.info['name'] or '').lower() in ('imperio.exe','llama-server.exe','llama-app.exe')
                   for p in psutil.process_iter(['name']))
    journal = ROOT/'.local'/f'referents-{time_ns()}.jsonl'
    print(journal,flush=True)
    records = []
    with journal.open('x',encoding='utf-8',newline='\n') as stream, Engine(backend='vulkan') as engine:
        engine.prime(PRIME)
        for row in rows:
            result = dict(id=row['id'], **proposal(engine,row['speech'],row['tabs']))
            records.append(result)
            print(json.dumps(result,ensure_ascii=False),file=stream,flush=True)
            print(row['id'], result['op'],result['times'],flush=True)
            engine.forget()
    return records


if __name__ == '__main__':
    method, seal, *rest = sys.argv[1:]
    inputs = dataset(seal)
    if method == 'trial' and not rest:
        events = run(inputs)
    elif method == 'audit' and len(rest) == 1:
        events = list(map(json.loads,Path(rest[0]).read_text('utf-8').splitlines()))
    else:
        raise ValueError('Expected trial or audit with reservation digest')
    score(inputs,events)
