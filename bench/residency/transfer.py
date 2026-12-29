"""Transfer the frozen A/E comparison to other published synthetic utterances."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
from types import FunctionType, ModuleType, SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = '5d7d6718dc35285670571c06762ed8209b9607df'
PINS = {
    'bench/residency/run.py': 'f5663f165a19a4e50cc073669f5c5b864eefafadb3993147ed1eeadd19e1f681',
    'bench/residency/workload.py': 'e120186be7ec168dbbd4df0be8e58dbd3ed0f1d0526f0552d4bb171dc0aa8d4b',
    'src/next_child.py': '0a7f620155d2aadd402e432d0249a3eb22e346bdd22c3363b8bc257e9b3b61f6',
    'bench/gale_holdout/deck.json': '09e52febe0c59a763e1d174f88ef86bce71a6ae3a6b4f370ddc82fc1280df475',
    'bench/gale_holdout/evidence/trial/receipts.jsonl': '5a71a2d9deb5e04fc21bcd0996fd51adc5810f7d7d40062df23902ea751936ae',
    'bench/ripple_holdout/deck.json': '03c9f77e6031511a13f23fa0f5cf84324d7863d0872d596063d843b5b949b334',
    'bench/ripple_holdout/evidence/trial/receipts.jsonl': '13094011ba4b99efa906fcd8c99de0b5c86618576280c7d7bb3bf8d4840af111',
}
KEYS = ('b950','b983','b943','b958','b980','b979','b947','b989','b955','b949','b946','b982')
PRIMARY = ('b950','b983','b958','b979','b947')
QUESTION = ('b950','b983','b979')
WORKLOAD = 'b300425bb5810b255dedaa990249d742aad8d0c79497c4b9b0b00cb55ee711b4'
HEAD, TAIL = '<|turn>user\n', '<turn|>\n<|turn>model\n'


def read(name, expected, frozen=False):
    if frozen and name.startswith('src/'):
        # Local pinned Git objects only. No checkout or environment changes.
        data = subprocess.check_output(
            ['git','--no-replace-objects','cat-file','blob',BASE+':'+name], cwd=ROOT, timeout=5,
            env=dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0', GIT_ALLOW_PROTOCOL=''))
    else:
        path = ROOT/name
        assert path.resolve(strict=True) == path
        data = path.read_bytes().replace(b'\r\n', b'\n')
    assert sha256(data).hexdigest() == expected, name
    return data


def modules(blobs, frozen):
    """Keep operator-selected pinned modules in this interpreter only."""
    for name in ('next_child', 'desk_engine', 'desk_intent'):
        path = 'src/'+name+'.py'
        assert name not in sys.modules
        mod = ModuleType(name)
        # Engine locates private assets relative to parents[1]. A synthetic
        # source name identifies the archive without impersonating src/.
        mod.__file__ = str(ROOT/('snapshot-'+BASE if frozen else 'src')/(name+'.py'))
        sys.modules[name] = mod
        exec(compile(blobs[path], mod.__file__, 'exec'), vars(mod))
    return sys.modules['desk_engine'], sys.modules['desk_intent']


def recipe(w, api, fmt, key, request, rec, sites):
    _, site, kind, original, route, fact, *_ = request
    speech = next(v[0] for _,event,v in reversed(rec['events']) if event == 'speech' and v[1])
    orders = next(v for _,event,v in reversed(rec['events']) if event == 'plan')
    assert (orders[0] in ('switch','open')) == (key in PRIMARY)
    pages, before = sites[site]['pages'], rec['before']
    tabs = [SimpleNamespace(uid=i+1, name=pages[k][0], selected=k==before['key'], complete_name=True)
            for i,k in enumerate(before['order'])]
    scene = SimpleNamespace(tabs=tabs, selected=next(t for t in tabs if t.selected),
                            incomplete=False, private=False, window='synthetic')
    labels = [text for text,_ in fmt.tab_rows(tabs, SimpleNamespace(tabs=()))]
    c, current, order = w.Capture(), w.current, w.Order
    c.add('plan', api.plan, speech, context=api.BROWSER, current=current, location='none',
          reply='["Wait"]')
    local = kind == 'current'
    if key in PRIMARY:
        commands = tuple(map(order, orders))
        candidate = (order('tab'), *commands[1:])
        c.add('scope', api.resolve_scope, speech, (), 'none', commands, current, reply='["Wait"]')
        c.add('reported', api.reported, speech, current)
        c.add('proposal', api.corroborate, speech, candidate, current, reply='CONTROL')
        assert tuple(name for name,*_ in c.calls[1:]) == w.POLICIES
    elif kind == 'withdraw':
        c.add('reported', api.reported, speech, current)
        c.add('attribution', api.attribution_conflict, speech, current)
        c.add('withdrawal', api.withdrawal_conflict, speech, current)
    elif not local:
        candidate = (order('tab'),order('find')) if kind == 'retrieve' else (order('tab'),)
        if kind in ('repair','retrieve'):
            c.add('reported', api.reported, speech, current)
            c.add('proposal', api.corroborate, speech, candidate, current, reply='CONTROL')
    if route:
        dest = before['key'] if local else route[0]
        title, _, lines = pages[dest]
        if local:
            c.add('question', api.passive_request, speech, current, reply='B')
            c.add('evidence', api.requests_evidence, speech, current)
            c.add('research', api.research_scope, speech, current)
            c.add('byline', api.source_permits, speech, title, current)
        else:
            pos = before['order'].index(dest)
            step = 'SelectTab'
            if len(candidate)>1:
                step += ' (#1 in '+', '.join(api.NAMES[o.op] for o in candidate)+')'
            question = json.dumps(speech, ensure_ascii=False)+'\nStep: '+step
            family = fmt.SOURCE_KIND if len(candidate)>1 and candidate[1].op=='find' else fmt.TAB_KIND
            c.add('catalog', fmt.options, family, labels, current, question, reply=str(pos+1))
            readings = (speech, original) if key in ('b950','b958','b979') else (speech,)
            for text in readings:
                c.add('confirm', fmt.confirm_reference, text, scene, tabs[pos], current, reply=str(pos+1))
            for text in readings:
                c.add('attribution', api.attribution_conflict, text, current)
                c.add('withdrawal', api.withdrawal_conflict, text, current)
    boundary = len(c.calls)
    if route and not local and len(candidate)==1:
        c.add('visit_question', api.visit_question, speech, current, reply='information')
        c.add('visit_goal', api.visit_goal, speech, current, reply=next(iter(api.DEMANDS)))
    if route and route[-1] == 'end':
        c.add('position', api.visit_position, speech, current, reply=next(iter(api.POSITION_STATES)))
    if route and route[-1] == 'fact':
        texts = [p[2] for p in lines]
        n = next(i for i,p in enumerate(lines) if p[0]==fact)
        _, proof = c.add('passage', fmt.OnPage(speech,title).choose, texts, current, reply=str(n+1))
        c.name = 'line'
        c.ask(proof+json.dumps(texts[n], ensure_ascii=False), 5, current=current,
              slot=1, grammar='root ::= "yes" | "no"')
        if local:
            c.add('line_proof', api.line_permits, speech, title, texts[n], current)
            c.add('inquiry', api.inquiry_conflict, speech, current)
            boundary = len(c.calls)
    assert bool(route) != (kind=='withdraw')
    return dict(key=key, calls=c.calls, prepare=fmt.catalog(fmt.TAB_KIND, labels),
                boundary=boundary, words=len(speech.split()))


def tasks(w, api, blobs):
    # Freeze the pure AST formatters against the same source pins even
    # when the later checkout has changed. No live UI module is imported.
    pure = FunctionType(w.pure.__code__, dict(vars(w), pinned=blobs.__getitem__))
    fmt = pure(api)
    cases = {}
    for name in ('gale','ripple'):
        base = f'bench/{name}_holdout/'
        deck = json.loads(blobs[base+'deck.json'])
        rows = {r['key']:r for r in map(json.loads, blobs[base+'evidence/trial/receipts.jsonl'].splitlines())}
        for req in deck['requests']:
            key = req[0]
            if key in KEYS:
                assert key not in cases
                cases[key] = recipe(w, api, fmt, key, req, rows[key], deck['sites'])
    assert set(cases) == set(KEYS) and not set(KEYS).intersection(w.KEYS)
    return [cases[k] for k in KEYS]


def request(prompt, limit, kw):
    """Reconstruct the expected body independently of the measured physical slot."""
    data = prompt if limit else prompt[:600]
    assert '<|' not in data and '|>' not in data
    formatted = HEAD+data+(TAIL+kw.get('prefix','') if limit else '')
    body = dict(prompt=formatted, temperature=0, n_predict=limit, stream=True,
                id_slot=kw.get('slot',0), cache_prompt=True, seed=0)
    if 'grammar' in kw:
        body['grammar'] = kw['grammar']
    if kw.get('attribution') or kw.get('withdrawal'):
        body['logit_bias'] = [['A' if kw.get('attribution') else 'B',4.596]]
    return body


def project(task, checks, initial, *, dry=None):
    """Reconstruct byte charges from the frozen calls and public token counts."""
    reserve = initial.copy()
    touched = set()
    assert set(initial) == {2,*checks} and sum(initial.values()) <= 6144
    if dry is not None:
        dry._head, dry._checks = HEAD, checks
        dry._reserved, dry._used = reserve.copy(), set()
    rows = []
    for name,prompt,limit,kw in task['calls']:
        q = request(prompt, limit, kw)
        logical = q['id_slot']
        size = len(q['prompt'].encode())+limit+32
        assert size < 4096
        target = logical
        if logical in (1,2):
            matches = [k for k,p in checks.items() if k>=5 and prompt.startswith(p)]
            assert len(matches) <= 1
            if matches:
                target, = matches
            elif (logical == 2 and name in ('reported','proposal','purpose')
                  and 15 in touched and size <= reserve[15]):
                target = 15
        slot = target
        if target >= 2:
            charge = max(0, size-reserve[target])
            if sum(reserve.values())+charge > 6144:
                slot = 1
            else:
                reserve[target] += charge
        if slot in checks:
            touched.add(slot)
        if dry is not None:
            assert dry._route(logical, q['prompt'], limit) == slot
            if slot in checks:
                dry._used.add(slot)
            assert dry._reserved == reserve and dry._used == touched
        rows.append((name,logical,target,slot,sum(reserve.values()),q))
    if task['key'] in QUESTION:
        assert [r[2] for r in rows if r[0] in ('attribution','withdrawal','visit_question','visit_goal')][-4:] == [2,5,11,3]
    return rows, [1,0,2,*sorted(touched)]


def check(run, w, engine, api, recipes, designs):
    assert w.digest(recipes) == WORKLOAD
    assert sum(len(v['calls']) for v in recipes) == 121
    assert sum(v['words'] <= 9 for v in recipes) == 6
    assert engine.CONTEXT == 4096 and engine.CHECK_BUDGET == 6144
    run.ledger(engine, designs, w.public(api))
    for arm, checks in designs.items():
        cls = run.profile(SimpleNamespace(Profile=engine.Engine), api, checks, arm=='E')
        # Compare the real routing code with a separate charge reconstruction
        # at both slack and saturation, without constructing a model process.
        used_scope = spilled = False
        for static in (64, 370):
            counts = {i:static for i in (2,*checks)}
            for recipe in recipes:
                rows,_ = project(recipe, checks, counts, dry=object.__new__(cls))
                used_scope |= any(r[0]=='reported' and r[3]==15 for r in rows)
                spilled |= any(r[2]!=r[3] for r in rows)
        assert spilled and used_scope == (arm=='E')


def audit(w, record, recipes, checks):
    assert record['complete']
    prepared = [r for r in record['rows'] if r['phase']=='prepare']
    details = []
    for task, result, header in zip(recipes, record['cases'], prepared, strict=True):
        assert task['key'] == result['key'] == header['group']
        assert header['slot'] == 1
        assert header['request'] == w.digest(request(task['prepare'], 0, dict(slot=1)))
        expected, restore = project(task, checks, record['static'])
        assert result['restored'] == restore
        for row, (name,logical,target,slot,reserve,q) in zip(result['calls'], expected, strict=True):
            assert row['request'] == w.digest(q) and len(row['answer']) == 64
            assert (row['name'],row['logical'],row['target'],row['slot'],row['reserve']) == (
                    name,logical,target,slot,reserve)
        details.append(dict(key=task['key'], touched=restore,
                            slots=[r[3] for r in expected], reserves=[r[4] for r in expected],
                            spill=result['spill']))
    return details


def exercise(run, w, transport, api, args, recipes, designs, pins):
    assert transport.digest(transport.APP) == transport.EXPECTED
    for i, expected in enumerate(transport.WEIGHTS, start=1):
        path = transport.MODEL/f'gemma-4-E4B_q4_0-it-{i:05d}-of-00004.gguf'
        assert transport.digest(path) == expected
    home = Path(tempfile.mkdtemp(dir=transport.LAB, prefix='residency-transfer-'))
    assert home.resolve(strict=True) == home
    print(home, flush=True)
    run.write(home/'inputs.json', dict(source=BASE if args.snapshot else 'working-tree',
                                     order=args.order, workload=WORKLOAD, pins=pins))
    records, ledgers = [], []
    for i, arm in enumerate(args.order):
        directory = home/f'{i}-{arm}'
        directory.mkdir()
        record = run.run_arm(transport, api, directory, arm, designs[arm], recipes)
        ledgers.append(audit(w, record, recipes, designs[arm]))
        records.append(record)
    # Only comparison labels change. Profile, reset and process guards
    # always execute unaltered in run_arm, before this data-only scope.
    with patch.object(run,'KEYS',KEYS), patch.object(run,'PRIMARY',PRIMARY):
        summary = run.compare(records)
        mirror = run.compare(records[2:]) if args.order == 'AEEA' else []
    same = all(r['same'] and all(not d['changed'] for d in r['pairs']) for r in summary)
    both = []
    for half in (summary[:2],mirror):
        if not half:
            continue
        a = next(r for r in half if r['arm']=='A')
        e = next(r for r in half if r['arm']=='E')
        both.append(dict(primary=e['primary'], total_delta=round(e['total']-a['total'],2),
                         primary_tail=median(d['active'] for d in e['pairs'] if d['key'] in QUESTION),
                         slow_controls=[r['key'] for r in e['pairs'] if r['key'] not in PRIMARY
                                        and r['cycle']>250]))
    run.write(home/'summary.json', dict(order=args.order, same=same, delta_vs_first_A=summary,
                                       reverse=mirror, comparisons=both, ledgers=ledgers))
    print('same', same, 'comparisons', both, flush=True)
    if not same:
        raise SystemExit(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--live', action='store_true')
    parser.add_argument('--order', choices=('AE','EA','AEEA'), default='AEEA')
    parser.add_argument('--snapshot', action='store_true', help='Read five pinned src blobs at 5d7d671')
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode
            and Path(sys.executable).resolve() == ROOT/'.local/py/python.exe'):
        raise SystemExit('Use the private development interpreter with -I -B')
    for name in ('bench/residency/run.py','bench/residency/workload.py'):
        read(name, PINS[name])
    sys.path.insert(0,str(HERE))
    import run
    import workload as w
    assert Path(run.__file__).resolve()==HERE/'run.py' and Path(w.__file__).resolve()==HERE/'workload.py'
    pins = {**w.PINS, **PINS}
    blobs = {name:read(name,sha,args.snapshot) for name,sha in pins.items()}
    assert 'desk_actions' not in sys.modules
    with patch.dict(sys.modules, {'desk_actions':SimpleNamespace(Order=w.Order)}):
        engine, api = modules(blobs, args.snapshot)
        recipes = tasks(w, api, blobs)
        layouts = w.layouts(api, engine.Engine._check_prefixes())
        designs = dict(A=layouts['A'], E=layouts['B'].copy())
        assert designs['E'][15] == api.SCOPE_PRIME
        check(run, w, engine, api, recipes, designs)
        print('source', BASE if args.snapshot else 'working-tree', 'workload', WORKLOAD,
              'cases', len(recipes), 'calls', sum(len(t['calls']) for t in recipes), flush=True)
        if args.live:
            import transport
            assert transport.engine is engine and transport.APP == engine.SERVER
            transport.lightweight()
            with transport.owner():
                exercise(run, w, transport, api, args, recipes, designs, pins)


if __name__ == '__main__':
    main()
