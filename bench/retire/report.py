"""Pair completed retire manifests, without loading the desktop or any model."""
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
import sys

DATA = Path(__file__).resolve().parents[2]/'.local/independent'
KEYS = [f'c{i:02}' for i in range(1, 11)]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def journal(manifest, name):
    path = DATA/name
    check(path.resolve(strict=True).parent == DATA.resolve(), 'Unexpected journal location')
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == manifest['files'][name], 'Journal changed')
    rows = [json.loads(line) for line in raw.splitlines()]
    check(len(rows) == len(KEYS), 'Incomplete trial')
    return rows


def delta(end, start):
    if end is not None and start is not None:
        return round(end-start, 2)


def expected_ops(key, route):
    # The caption observer collapses two successive small downward steps.
    if key == 'c06':
        return ['down', 'down', 'up']
    if key == 'c05':
        return ['down', 'top']
    return [dict(end='bottom', down='down').get(step, 'tab') for step in route]


def analyse(row, overlap, timing):
    key = row['case']['key']
    check(key == timing['key'] == overlap['key']
          and row['pcm_sha256'] == overlap['digest'] == timing['pcm']
          and row['times'] == overlap['times'] and row['speech_end'] == overlap['speech_end'],
          'Unmatched case, PCM or observer')
    end = row['speech_end']
    # Missing edges are failures to measure, not zero-duration responses.
    start, release, normal = timing.get('released', (None, None, False))
    if not normal:
        start = release = None
    flushed = timing.get('flushed', (None, None))[1]
    seals = [(t, data[0]) for t, kind, data in row['events'] if kind == 'speech' and data[1]]
    seal, final = seals[-1] if seals else (None, None)
    events = sorted(overlap['events'], key=lambda e: e[0])
    attempts = [(e[0], e[2]) for e in events if e[1] == 'attempting']
    attempt = attempts[0][0] if attempts else None
    ops = [op for _, op in attempts]
    expected = row['case']['transitions']
    wanted = expected_ops(key, expected)
    first = row['times'][0] if row['times'] else None
    last = row['times'][-1] if row['times'] else None
    # Preserve the first external change, even if the scorer later merges
    # down->end or flags an incorrect destination.
    original = [row['before']['key'], row['before']['y']]
    change = next((t for t, item in row['independent'] if item[:2] != original), None)
    plans = [e for e in events if e[1:3] == ['ask', 'PRIME']]
    next_plan = next((e for e in plans if seal is not None and e[0] >= seal), None)
    token = next_plan[5][0] if next_plan and next_plan[5] else None
    decision = next((t for t, event, _ in row['events']
                     if event == 'plan' and seal is not None and t >= seal), None)
    readers = timing['readers']
    draining = release is not None and seal is not None and release <= seal
    after = sum(release <= e[0] < seal for e in plans) if draining else None
    native = sum(release <= e['start'] < seal for e in readers) if draining else None
    drain_cost = (sum(max(0, min(e[3], seal)-max(e[0], release)) for e in plans)
                  if draining else None)
    live = next((e for e in readers if seal is not None and e['start'] >= seal), {})
    # This is supplemental. Keep the final score from continuous/check.py,
    # including its own c05/c06 corrections, not tab_pcm's preliminary score.
    unexpected = (ops != wanted[:len(ops)] or row['route'] != expected[:len(row['route'])]
                  or row['blocked'] or row['reviews']
                  or (not expected and (change is not None or row['sent'] or row['checks'])))
    healthy = bool(normal and seal is not None and flushed is not None and row['full_audio']
                   and not row['timeout'] and not row['faults'])
    clean = bool(row['ok'] and healthy and not unexpected and ops == wanted)
    ms = dict(release_end=delta(release, end), edge_width=delta(release, start),
              seal_release=delta(seal, release), flush_release=delta(flushed, release),
              ask_seal=delta(next_plan[0], seal) if next_plan else None,
              token_seal=delta(token, seal), plan_seal=delta(decision, seal),
              attempt_release=delta(attempt, release), change_release=delta(change, release),
              attempt_end=delta(attempt, end), change_end=delta(change, end),
              first_end=delta(first, end), last_end=delta(last, end), overlap=drain_cost)
    clocks = dict(end=end, release=release, seal=seal, flushed=flushed, attempt=attempt,
                  change=change, first=first, last=last)
    return dict(ok=row['ok'], clean=clean, positive=bool(expected), unexpected=bool(unexpected),
                op_mismatch=ops != wanted, ops=ops, route=row['route'], healthy=healthy,
                unsealed_asks=after, unsealed_readers=native, asks=len(plans),
                finished=sum(e[4] for e in plans), cache=live.get('usage', {}).get('cache_n'),
                early_attempt=attempt is not None and attempt < end,
                early_change=change is not None and change < end,
                peak=row['peak_age_ms'], blocked=len(row['blocked']), reviews=len(row['reviews']),
                full=row['full_audio'], timeout=row['timeout'], faults=len(row['faults']),
                # The stock extra counter also counts the intended duplicate in c06.
                extra=row['extra'], final=final, clocks=clocks, ms=ms)


def load(path):
    path = path.resolve(strict=True)
    match = re.fullmatch(r'retire-([0-9]+)\.json', path.name)
    check(match and path.parent == DATA.resolve(), 'Expected local retire receipt')
    data = json.loads(path.read_bytes())
    arm = data['arm']
    check(arm in ('A', 'B', 'C') and len(data['rows']) == len(KEYS), 'Invalid arm or case count')
    result, trace = (journal(data, f'{name}-{match[1]}.jsonl') for name in ('continuous', 'overlap'))
    check([r['case']['key'] for r in result] == KEYS and data['passed'] == all(r['ok'] for r in result),
          'Invalid order or score')
    pairs = [(r['case'], r['seed'], r['source'], r['pcm_sha256'], r['speech_end'], r['first_end'],
              r['before']['order'], r['before']['key'], r['before']['y'], r['before']['max_y'], t['backend'])
             for r, t in zip(result, data['rows'])]
    check(len({t['backend'] for t in data['rows']}) == 1, 'Backend switched')
    return ((data['source'], pairs), arm,
            {key:analyse(*rows) for key, rows in zip(KEYS, zip(result, trace, data['rows']))})


def summary(rows, keys):
    values = {}
    for metric in rows[KEYS[0]]['ms']:
        times = [rows[k]['ms'][metric] for k in keys if rows[k]['ms'][metric] is not None]
        if times:
            values[metric] = (round(median(times), 1), len(times))
    return values


def report(paths):
    check(paths and len(set(paths)) == len(paths), 'Supply unique manifests in execution order')
    trials = [load(p) for p in paths]
    inputs, _, reference = trials[0]
    check(all(src == inputs for src, _, _ in trials),
          'Different sources, backend, stimuli, schedule or initial page')
    common = [k for k in KEYS if reference[k]['positive'] and all(t[k]['clean'] for _, _, t in trials)]
    print('Common clean positives', common, 'Methods', inputs[0]['methods'])
    for idx, (_, arm, rows) in enumerate(trials, 1):
        counts = {name:sum(row[name] or 0 for row in rows.values()) for name in (
            'ok', 'clean', 'unexpected', 'op_mismatch', 'healthy', 'early_attempt', 'early_change',
            'full', 'timeout', 'faults', 'reviews', 'blocked', 'extra', 'asks', 'finished',
            'unsealed_asks', 'unsealed_readers')}
        print(idx, arm, paths[idx-1].name, counts)
        print('Peak age ms', max((row['peak'] for row in rows.values() if row['peak'] is not None),
                                 default=None))
        print('All available observations, median ms and n', summary(rows, KEYS))
        print('Paired clean, median ms and n', summary(rows, common))
        print('Different final ASR from first trial',
              [k for k in KEYS if rows[k]['final'] != reference[k]['final']])
        for key, row in rows.items():
            print(key, {k:v for k, v in row.items() if k != 'final'})
        if idx > 1 and common:
            diffs = {k:{'ms':{name:delta(v, reference[k]['ms'][name])
                              for name, v in row['ms'].items()}} for k, row in rows.items()}
            print('Paired changes from trial 1, median ms and n', summary(diffs, common))
    print('Missing A/B/C', sorted(set('ABC')-{arm for _, arm, _ in trials}))


if __name__ == '__main__':
    report([Path(p).resolve() for p in sys.argv[1:]])
