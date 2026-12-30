"""Replay admission choices on released synthetic records, never an actuator.

The two historical proposals lack today's withdrawal vote. Every fit below
is a conditional timing projection. No estimate here can license an action.
"""
import ast
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys

STUDY = Path(__file__).resolve().parents[1] / 'batched'
sys.path.insert(0, str(STUDY))
import retention
import witness_rules as rules


def load(name, digest):
    raw = (STUDY / 'evidence' / name).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f'Unexpected log {name}')
    return [json.loads(row) for row in raw.splitlines()]


def stats(values):
    return [round(f(values), 2) for f in (min, median, max)]


def measured(records):
    """Keep the original calibration pairs. Split immediately BEFORE pattern lookup."""
    clocks = {}
    for r in records:
        if r['group'] != 'calibration':
            continue
        first, second = r['reads']
        assert r['start'] <= first[0] < first[1] <= r['lookup'] <= r['issued']
        assert r['issued'] < second[0] < second[1] < r['boundary']
        clocks[r['index']] = r['lookup']-r['start'], r['boundary']-r['lookup']
    assert sorted(clocks) == list(range(16))
    print('UIA total, first read, rest (min/median/max ms)',
          stats([sum(t) for t in clocks.values()]), *map(stats, zip(*clocks.values())))
    return clocks


def opportunities(case, run):
    """Inspect every update including missed ones. Recheck the historical witness."""
    assert rules.fingerprint(case) == run['digest']
    history = rules.History('seven')
    free = 0.
    for i, ((onset, words), row) in enumerate(zip(case.live, run['records'], strict=True)):
        cpu, event = row['cpu'], row['event']
        prior = history.publication(i, words, cpu['target'], (case.key,))
        assert prior == row['prior']
        history.result(words, cpu['target'], (case.key,), event)
        if event:
            assert (event['onset'], event['deadline']) == (onset, case.ends[i])
            assert event['started'] >= max(free, cpu['finish'])
            transfer = event['started'] - max(free, cpu['finish'])
            free = event.get('complete', event.get('canceled'))
        if prior is None:
            continue
        assert cpu['state'] == 'matched' and cpu['finish'] < case.ends[i]
        assert event and event['coissued'] and event['cost']['first_width'] == 2
        # A dropped update has no target authority. Account for the CPU
        # history even when the speculative GPU attempt would not run.
        yield dict(event=event, prior=prior, target=cpu['target'],
                   cpu=cpu['finish'], transfer=transfer)


def project(chain, extra, *, drop):
    """Shift the same recorded service costs until the first usable pair.

    Drop only speculative GPU work on publications arriving while the
    previous kernel is running. Nothing survives as an execution permit.
    """
    free = 0.
    admitted = []
    for observation in chain:
        event = observation['event']
        if drop and event['onset'] < free:
            continue
        started = max(free, observation['cpu']) + observation['transfer']
        if started >= event['deadline']:
            continue
        admitted.append(event['index'])
        if not event['progress']:
            # Censored calls in these chains ended during the first batch.
            # Do not silently interpret an unknown output as a known veto.
            assert event['cost']['batches'] == 1 and 'joint_ready' not in event
            assert started + event['cost']['first_batch_us']/1000 + extra >= event['deadline']
            free = started + event['canceled'] - event['started'] + extra
            continue
        assert event['joint_label'] == 'A' and event['op'] == 'tab'
        assert all(ops == ['tab'] for _, ops in event['progress'])
        assert event['progress'][0][0] >= event['tool']
        pair = max(event['progress'][0][0], event['joint_ready']) - event['started']
        # There is no information about new output after the historical
        # expiry. Never credit a longer prefix of the decoder than observed.
        known = event['deadline'] - event['started']
        end = min(event['deadline'], started + known + extra)
        return admitted, started + pair + extra, end, pair
    return admitted, None, None, None


def evaluate(chain, case, clocks, loads, block):
    marked = [r for r in chain if r['event']['progress']]
    assert len(marked) == 1
    event = marked[0]['event']
    witness = marked[0]['prior']
    assert case.live[witness][0] >= case.anchor and marked[0]['target'] == case.expected
    assert case.correction is None
    submitted = event['started'] - event['onset']
    assert event['deadline'] < case.end
    print('trace', case.key, block, 'pair', witness, event['index'],
          'waiting', round(submitted, 2), 'audio left at expiry', round(case.end-event['deadline'], 2))
    pair_cost = None
    for extra in loads:
        for drop in (False, True):
            admitted, ready, end, cost = project(chain, extra, drop=drop)
            label = 'drop' if drop else 'queue'
            if ready is None:
                print(round(extra, 2), label, admitted, 'miss')
                continue
            if not drop and extra == 0:
                assert abs(ready-event['progress'][0][0]) < .001
                pair_cost = cost
            sequential = [end-ready-first-rest for first, rest in clocks.values()]
            parallel = [end-max(ready, marked[0]['cpu']+first)-rest for first, rest in clocks.values()]
            print(round(extra, 2), label, admitted, 'serial', stats(sequential),
                  'overlap', stats(parallel), 'fits', sum(v > 0 for v in parallel))
    assert pair_cost is not None
    return pair_cost


def dry(records, clocks, cost):
    """Check all dry trials, then separately ask about text-only headroom."""
    template = retention.read('witness_phrases.py',
                              '591963121d5ab622df2c54886b684bc225156c70ef4a6e1af881c09a4de2899a')
    refs = ast.literal_eval(ast.parse(template).body[0].value)
    for mode in ('one', 'seven'):
        runs = [r for r in records if r['group'] == 'trial' and r['mode'] == mode]
        assert sorted(r['index'] for r in runs) == list(range(16))
        assert not any(x['target'] is not None or x['prior'] is not None
                       for r in runs for x in r['records'])
        print('dry', mode, 'confirmed targets', 0)
        for r in sorted(runs, key=lambda x: x['index']):
            i = r['index']
            group = [k for k in runs if k['first'] == r['first']]
            if len(group) < 3:
                assert refs[i][0] == 'quoted'
                continue
            assert len({tuple(k['order']) for k in group}) == 1
            start = retention.distinguish(r, group)
            end = min(r['end'], r['release'])
            # Hindsight and free perfect target. Even the CPU lane,
            # recovery from revoked work and the third vote cost zero.
            widths = [min(x['revised'], end)-x['onset'] for x in r['records']
                      if not x['sealed'] and start <= x['onset'] < end]
            remaining = max(widths, default=0.) - cost - clocks[i][1]
            print('geometry', mode, i, refs[i][0], refs[i][3], round(remaining, 2))


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    timed = load('witness.jsonl', '829f8574016cf5980aca7b122f07e9ead40dd331859f3dac81f02e0a5dc746a1')
    records = load('dry-witness.jsonl', '1b6132c0e9ff95d542cc1405a43f53cc3ce568f3c9d8a16304c0d040020aefb8')
    clocks = measured(records)
    cases = {c.key: c for c in rules.cases()}
    # Width two minus one is a sensitivity input. Width three is unmeasured.
    added = sorted((a['cost']['first_batch_us']-b['cost']['first_batch_us'])/1000
                   for c in cases.values() for a, b in zip(c.both[:-1], c.serial[:-1], strict=True))
    p95 = added[ceil(.95*len(added))-1]
    print('second lane extra ms', len(added), median(added), p95)
    # Last value is the published standalone withdrawal median, charged
    # to every attempt as a high-cost sensitivity, never as a decision.
    loads = (0., median(added), p95, 177.)
    runs = [r for r in timed if r.get('mode') == 'seven' and r['group'] == 'replay']
    assert sorted(r['key'] for r in runs) == sorted(list(cases)*2)
    costs = []
    for r in runs:
        case = cases[r['key']]
        chain = list(opportunities(case, r))
        if chain:
            costs.append(evaluate(chain, case, clocks, loads, r['block']))
        else:
            print('no prior', case.key, r['block'])
    print('median service proxy ms', round(median(costs), 2))
    dry(records, clocks, median(costs))


if __name__ == '__main__':
    main()
