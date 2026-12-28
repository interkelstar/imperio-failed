"""Verify the single-token comparison and pair timings on identical requests."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'src')]
from audit import audit, check_event
from study import after_veto, handoff, LIVE, stats

MODES = ('http', 'serial', 'one')


def event(mode, row, gate):
    check_event(row)
    if 'tool' in row:
        assert 1 <= row['pieces'] <= row['chunks']
    if gate and row['sealed'] and (row['op'] in LIVE or 'catalog' in row):
        assert row['attribution'] in ('A', 'B')
        assert row['plan_done'] <= row['checking'] <= row['attributed'] <= row['complete']
    if row.get('op') in LIVE and row.get('attribution') == 'A' and 'checked' in row:
        assert row['after_veto'] == max(row['attributed'], row['checked'])
    else:
        assert 'after_veto' not in row
    c = Counter(row['cost'])
    if mode != 'http':
        assert 0 <= c['ambiguous'] <= c['sampled_first'] <= c['browser'] <= 1
        assert 0 <= c['same_id'] <= min(c['eligible'], c['sampled_first'])
        assert c['eligible'] <= c['browser']
        assert c['lookahead'] == (c['eligible'] if mode == 'one' else 0)
        assert c['second_row'] <= c['accepted'] <= c['same_id']
        assert c['accepted'] + c['mismatch'] <= c['proposed'] <= c['lookahead']
        if row['sealed']:
            assert c['sampled_first'] == 1
            assert c['second_row'] == c['same_id'] * (mode == 'one')
            assert c['accepted'] + c['mismatch'] == c['lookahead']


def comparison(reference, candidate, name):
    assert reference.keys() == candidate.keys()
    fields = ('plan', 'here', 'catalog', 'attribution')
    differences = {k: [key for key, r in reference.items() if r.get(k) != candidate[key].get(k)]
                   for k in fields}
    print(name, 'different decisions', differences)
    for subset, keep in [('all', lambda c: True), ('eligible on control', lambda c: c['eligible']),
                         ('ID matched on control', lambda c: c['same_id'])]:
        rows = [(r, candidate[key]) for key, r in reference.items() if keep(Counter(r['cost']))]
        if not rows:
            continue
        print(name, subset, 'two-piece tools', sum(a['pieces'] == 2 for a, _ in rows),
              'tool ms', stats(a['tool'] for a, _ in rows), stats(b['tool'] for _, b in rows),
              'paired delta ms', {k: stats(b[k]-a[k] for a, b in rows if k in a and k in b)
                                  for k in ('token', 'tool', 'plan_done', 'attributed', 'complete')})
    return not any(differences.values())


def run(data, smoke, paired):
    lines = data.splitlines()
    records = [json.loads(line) for line in lines]
    original = b'\n'.join(line for line, row in zip(lines, records)
                          if row['group'] != 'uninterrupted')
    audit(original, smoke, corrected=True, modes=MODES)
    direct, = [r for r in records if r['group'] == 'direct']
    assert direct['singleton'] and direct['sequences'] == 5
    assert direct['preflight_direct'] == direct['preflight_server']
    gate = direct['attribution_bias'] is not None
    assert len(direct['preflight_direct']) == (2 if gate else 0)
    print('Attribution preflight', direct['preflight_direct'], 'bias', direct['attribution_bias'])
    cases = [] if smoke else list(handoff.episodes(('b74', 'b77', 'b97')))
    fixed, full = {}, {}
    for mode in MODES:
        groups = [r for r in records if r.get('mode') == mode]
        tests = [r for r in groups if r['group'] == 'probe']
        live, available = [], []
        fixed[mode] = {('fixed', r['id']): r for r in tests}
        summaries = [r for r in groups if r['group'] == 'episode']
        for case, summary in zip(cases, summaries, strict=True):
            events = summary['events']
            counts = after_veto(case, events)
            assert summary['after_veto_pairs'] == counts['paired']
            assert summary['after_veto_spare_100'] == counts['spare_100']
            print(mode, case.key, 'withdrawn', case.revoked, 'raw/HERE/after veto/100 ms',
                  summary['paired'], summary['checked_pairs'], counts['paired'], counts['spare_100'])
            live.extend(events[:-1])
            fixed[mode][(case.key, 'seal')] = events[-1]
        full[mode] = {}
        extras = [r for r in groups if r['group'] == 'uninterrupted']
        for case, group in zip(cases if paired else [], extras, strict=True):
            assert group['case'] == case.key and len(group['events']) == len(case.live)+1
            for i, row in enumerate(group['events']):
                assert row['index'] == i and row['onset'] == 0 and row['sealed']
                full[mode][(case.key, i)] = row
        for row in [*fixed[mode].values(), *full[mode].values(), *live]:
            event(mode, row, gate)
        for row in live:
            if row.get('after_veto', float('inf')) < row['deadline']:
                available.append(row)
        print(mode, 'live earliest veto-cleared types, without target or UIA', len(available),
              'of', len(live), 'attribution service ms',
              stats(r['attributed']-r['checking'] for r in live if 'attributed' in r))
        for name, rows in (('live', live), ('paired', full[mode].values())):
            c = sum((Counter(r['cost']) for r in rows), Counter())
            if c:
                print(mode, name, {k: c[k] for k in ('browser', 'sampled_first', 'ambiguous',
                      'eligible', 'lookahead', 'same_id', 'second_row', 'mismatch')})
    ok = True
    for name, groups in [('fixed and seals', fixed), ('uninterrupted', full)]:
        if groups['http']:
            for a, b in [('http', 'serial'), ('serial', 'one')]:
                ok &= comparison(groups[a], groups[b], name+' '+b+' minus '+a)
    return ok


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    parser.add_argument('--smoke', action='store_true')
    parser.add_argument('--paired', action='store_true')
    args = parser.parse_args()
    raw = args.log.read_bytes()
    print(args.log, sha256(raw).hexdigest())
    raise SystemExit(0 if run(raw, args.smoke, args.paired) else 2)
