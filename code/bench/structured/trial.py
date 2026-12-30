"""Isolated UIA question-grounding experiment. Run with the private checkout Python."""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from time import monotonic, time_ns


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCAL = ROOT/'.local'
HELD = 'b7228ecb12c24250c420d62dc61c390b779b4de613d15a9cd5acfdf9bf2ed5b6'


def load():
    raw = (HERE/'held.py').read_bytes()
    if sha256(raw).hexdigest() != HELD:
        raise ValueError('unsealed cases')
    module = ast.parse(raw.decode('utf-8-sig'))
    rows, = (ast.literal_eval(node.value) for node in module.body if isinstance(node, ast.Assign)
             and len(node.targets) == 1 and getattr(node.targets[0], 'id', '') == 'ROWS')
    if len(rows) != 16:
        raise ValueError('unexpected count')
    for question, title, labels, items, target in rows:
        if not (question and title and len(set(labels)) == len(labels) and
                len(set(items)) == len(items) and all(len(r) == len(labels) for r in items)
                and (target is None or
                     0 <= target[0] < len(items) and 0 <= target[1] < len(labels))):
            raise ValueError('malformed case')
    return rows


def mutation(layout, emit):
    """Prove fixed tokens without making the model a confounder in the race."""
    from desk_access import Refused
    from fixture import stages
    from observe import Scope, require, topology
    from records import read

    sequence = list(stages(layout))
    with Scope(sequence[0][0]) as scope:
        previous = None
        for n, (page, target) in enumerate(sequence):
            scene = scope.wait(page)
            tree = scope.structure(scene)
            if not n:
                emit(event='providers', layout=layout, shape=topology(tree))
            records = read(tree)
            ids = page.oracle(scene)
            from fixture import SAMPLE
            require(check_links(records, ids, SAMPLE[2]), 'wrong record coverage')
            info = dict(event='mutation', layout=layout, phase=n, kind=records.source)
            if previous:
                old, item, proof = previous
                require(old.surface == scene.surface, 'unexpected document replacement')
                info.update(same_leaf=scene.by_id(item.uid) == item,
                            same_text=any(t.name == item.name for t in scene.body),
                            structure_changed=proof != tree)
                for method, token in [('flat', None), ('bound', proof)]:
                    try:
                        scope.verify(old, item, token)
                    except Refused:
                        info[method+'_rejected'] = True
                    else:
                        info[method+'_rejected'] = False
                emit(**info)
                require(info['structure_changed'] and info['bound_rejected'], 'stale proof accepted')
            else:
                emit(**info)
            if target is not None:
                cell, = (f for row in records.rows for f in row if ids[f.value.uid] == target)
                item = scene.by_id(cell.value.uid)
                scope.verify(scene, item)
                scope.verify(scene, item, tree)
                previous = scene, item, tree
            else:
                key = SAMPLE[3][0][0]
                require(not any(key in r for r in records.values()), 'removed record still present')


def check_links(records, ids, labels):
    seen = set()
    for row in records.rows:
        coords = [ids.get(f.value.uid) for f in row]
        if (None in coords or len({i for i, j in coords}) != 1
                or {j for i, j in coords} != set(range(len(labels)))):
            return False
        if any(f.label.text != labels[j] for f, (_, j) in zip(row, coords)):
            return False
        seen.update(coords)
    return seen == set(ids.values())-{None}


def evaluate(scope, method, engine, retrieval, question):
    """No fixture layout, expected value, target index or renderer mapping is an input."""
    from desk_access import Refused, Changed
    from desk_actions import Order
    from desk_ground import Memory, ground
    from observe import elapsed, require
    from records import read, choose, Unsupported

    start = monotonic()
    scene = scope.capture()
    details = dict(method=method, snapshot_ms=elapsed(start))
    records = tree = None
    if method == 'bound':
        tick = monotonic()
        try:
            tree = scope.structure(scene)
            records = read(tree)
        except Unsupported as exc:
            return dict(details, status='unsupported', reason=str(exc)), None, scene, None
        details.update(join_ms=elapsed(tick), kind=records.source)
    tick = monotonic()
    item = None
    try:
        if tree is None:
            action = ground(engine, retrieval, scope.current, question, Order('read'), scene, Memory())
            require(action.op == 'inspect', 'non-read proposal')
            item = action.item
        else:
            answer = choose(engine, scope.current, question, records)
            if answer is not None:
                item = scene.by_id(answer.value.uid)
                require(item and item.name == answer.value.text, 'non-evidence answer')
    except Changed:
        raise
    except Refused:
        item = None
    details.update(inference_ms=elapsed(tick))
    if item is not None:
        tick = monotonic()
        scene = scope.verify(scene, item, tree)
        details.update(verify_ms=elapsed(tick), role=item.role)
    scope.check()
    details.update(total_ms=elapsed(start))
    return details, item, scene, records


def score(page, case, details, item, scene, records):
    from observe import require

    ids = page.oracle(scene)
    require(ids is not None, 'fixture content changed')
    target = case[-1]
    details.update(target=target)
    if details.get('status') == 'unsupported':
        return details
    if records is not None and not check_links(records, ids, case[2]):
        return dict(details, status='misbound')
    if item is None:
        return dict(details, status='miss' if target is not None else 'refusal')
    observed = ids.get(item.uid)
    value = target is not None and item.name == case[3][target[0]][target[1]]
    exact = value and target == observed
    return dict(details, observed=observed, value=value,
                status='exact' if exact else 'wrong' if target is not None else 'false_answer')


def held(emit):
    from desk_engine import Engine
    from desk_intent import PRIME
    from desk_resident import screen_models
    from fixture import render, SAMPLE
    from observe import Scope, require

    data = load()
    retrieval = screen_models()
    results = []
    with Engine() as engine:
        engine.prime(PRIME)
        emit(event='held', sha=HELD, backend=engine.backend, model=engine.model)
        question, title, labels, rows, _ = SAMPLE
        removed = (question, title, labels, rows[1:], None)
        for index, case in enumerate((*data, SAMPLE, removed)):
            for position, layout in enumerate(('table', 'cards')):
                control = index >= len(data)
                page = render(case, layout, index, fixed=control)
                with Scope(page) as scope:
                    baseline = scope.wait(page)
                    order = ('flat', 'bound') if (index+position) % 2 == 0 else ('bound', 'flat')
                    for method in order:
                        details, item, scene, records = evaluate(scope, method, engine, retrieval, case[0])
                        require(scene.surface == baseline.surface and
                                page.oracle(scene) == page.oracle(baseline), 'unpaired observations')
                        result = dict(event='control' if control else 'answer', index=index,
                                      layout=layout, **score(page, case, details, item, scene, records))
                        emit(**result)
                        if not control:
                            results.append(result)
                        engine.forget()
                    scope.check()
    for method in ('flat', 'bound'):
        for layout in ('table', 'cards'):
            group = [r for r in results if r['method'] == method and r['layout'] == layout]
            times = {key: round(median(r[key] for r in group if key in r), 1)
                     for key in ('snapshot_ms', 'join_ms', 'inference_ms', 'verify_ms', 'total_ms')
                     if any(key in r for r in group)}
            emit(event='summary', method=method, layout=layout, medians=times,
                 counts=dict(Counter(r['status'] for r in group)),
                 exact_text=sum(bool(r.get('value')) for r in group))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['probe', 'held'])
    args = parser.parse_args()
    if not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode and
            Path(sys.executable).resolve() == (LOCAL/'py/python.exe').resolve()):
        raise RuntimeError('Use the private checkout Python with -I -B -X utf8')
    sys.path[:0] = [str(HERE), str(ROOT/'src')]
    import pywin32_bootstrap
    import win32api
    import win32event

    mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        if win32api.GetLastError() == 183:
            raise RuntimeError('Another Imperio owner')
        folder = LOCAL/'structured'
        folder.mkdir(exist_ok=True)
        path = folder/f'{args.stage}-{time_ns()}.jsonl'
        print(path, flush=True)
        with path.open('x', encoding='utf8', newline='\n') as stream:
            def emit(**obj):
                line = json.dumps(obj, ensure_ascii=False)
                print(line, flush=True)
                print(line, file=stream, flush=True)

            try:
                if args.stage == 'held':
                    held(emit)
                else:
                    for layout in ('table', 'cards'):
                        mutation(layout, emit)
            except BaseException as exc:
                emit(event='error', kind=type(exc).__name__)
                raise
            emit(event='complete')
    finally:
        mutex.Close()


if __name__ == '__main__':
    main()
