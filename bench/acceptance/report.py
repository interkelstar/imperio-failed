"""Summarize synthetic acceptance journals without importing the application."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def describe(name, rows):
    passed = [r for r in rows if r['ok']]
    early = sum(bool(r.get('early')) for r in passed)
    scripted = sum(any(accept for _, _, accept in r.get('reviews', [])) for r in passed)
    abstain = sum(not r['case']['transitions'] for r in passed)
    print(f'{name}   {len(passed)}/{len(rows)} passed   {scripted} with scripted approval'
          f'   {abstain} deliberate no-ops   {early} early successes')
    for metric in ('first_visible_ms', 'last_visible_ms', 'peak_age_ms', 'peak_lag_ms'):
        values = [r[metric] for r in (rows if metric.startswith('peak') else passed)
                  if r.get(metric) is not None]
        if values:
            print(f'  {metric:<17} n={len(values):>2}   min {min(values):7.1f}'
                  f'   median {median(values):7.1f}   max {max(values):7.1f}')


def report(path):
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    manifest = path.with_suffix('.manifest.json')
    if manifest.exists():
        meta = json.loads(manifest.read_bytes())
        if not (meta['complete'] and meta['cases'] == [r['case']['key'] for r in rows]
                and sha256(path.read_bytes()).hexdigest() == meta['sha256']):
            raise RuntimeError('Incomplete run or inconsistent journal')
        print('Packaged', meta['packaged'], 'decoder', meta['decoder'], 'seed', meta['seed'])
    else:
        print('No manifest. Treat as historical evidence only.')
    for row in rows:
        case = row['case']
        expected = ' '.join(case['transitions']) or '-'
        actual = ' '.join(row.get('route', ())) or '-'
        status = 'pass' if row['ok'] else row.get('kind', 'fail')
        print(f"{case['key']} {status:<14} {expected:<19} {actual:<19}",
              row.get('sent', []), row.get('blocked', []), row.get('faults', []))
    for name, prefix in [('Qt', 'q'), ('Chrome', 'b'), ('All', '')]:
        group = [r for r in rows if r['case']['key'].startswith(prefix)]
        if group:
            describe(name, group)
    for key in ('faults', 'blocked', 'extra', 'timeout', 'early'):
        print(key, [r['case']['key'] for r in rows if r.get(key)])
    if any('full_audio' in r for r in rows):
        print('Incomplete audio', [r['case']['key'] for r in rows if r.get('full_audio') is False])


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Pass the path to one synthetic journal.')
    report(Path(sys.argv[1]))
