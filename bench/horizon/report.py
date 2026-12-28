"""Recount the frozen first exposure without any model or application import."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus
from replay import read

DIGEST = '8e5df594d8340c6e84e338b8ac6b918cd273ebc726694c923774d2bd08368229'


def recount():
    raw = read('bench/horizon/shadow-first.jsonl', DIGEST)
    records = [json.loads(line) for line in raw.splitlines()]
    assert len(records) == 121
    cases = list(corpus.study())
    for name in ('one', 'seven', 'held'):
        source = list(corpus.held()) if name == 'held' else [c for c in cases if c.group == name]
        rows = [r for r in records if r.get('dataset') == name and 'flags' in r]
        assert [(r['key'],r['kind']) for r in rows] == [(c.key,c.kind) for c in source]
        total, = [r for r in records if r.get('dataset') == name and 'results' in r]
        assert sum(len(c.frames) for c in source) == total['updates']
        print(name, total['updates'], 'updates', 'median/p95 ms',
              round(total['median_ms'], 2), round(total['p95_ms'], 2))
        for kind, data in total['results'].items():
            group = [r for r in rows if r['kind'] == kind]
            assert all(len(r['flags']) == len(set(r['flags'])) for r in group)
            flags = Counter(f for r in group for f in r['flags'])
            flags['episodes'] = len(group)
            assert flags == Counter(data)
        print('  kind n strict_relation strict_bound strict_screened final_strict')
        for kind in ('continue', 'negative', 'late'):
            def category(r):
                return r['kind'] if r['kind'] in ('continue', 'late') else 'negative'
            group = [r for r in rows if category(r) == kind]
            if not group:
                continue
            flags = Counter(f for r in group for f in r['flags'])
            stages = ('strict_relation', 'strict_bound', 'strict', 'final')
            prefix = {'continue':'linked','negative':'negative','late':'revoked'}[kind]
            print(' ', kind, len(group), *[flags[f'live_{prefix}_{s}'] if s != 'final' else
                                           flags[f'final_{prefix}_strict'] for s in stages])
        for r in rows:
            if 'live_strict' in r['flags'] or 'final_strict' in r['flags']:
                print(' ', r['key'],r['kind'],*[f for f in r['flags'] if f.endswith('_strict')])


if __name__ == '__main__':
    recount()
