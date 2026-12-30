"""Recount one published synthetic journal without application or replay imports."""
from collections import Counter
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median

FOLDER = Path(__file__).resolve().parents[2]/'.local/hypotheses-1798524072467166600'
PIN = '3ad2876689cc69393daecdd27f21f4e1c48ee08adb5874e54eeaada8138b5d5d'


def read(name, pin):
    data = (FOLDER/name).read_bytes()
    if sha256(data).hexdigest() != pin:
        raise ValueError(name)
    return data


def times(label, values):
    x = sorted(values)
    print(label, len(x), *(round(v, 1) for v in (median(x), x[ceil(.9*len(x))-1], x[-1])))


def words(s):
    return ''.join(c if c.isalnum() else ' ' for c in s.casefold().replace('ё', 'е')).split()


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    meta = json.loads(read('manifest.json', PIN))
    data = {n: read(n, meta['files'][n]) for n in ('summary.json', 'rows.jsonl', 'resources.jsonl')}
    scores = json.loads(data['summary.json'])['scores']
    rows = list(map(json.loads, data['rows.jsonl'].splitlines()))
    events = list(map(json.loads, data['resources.jsonl'].splitlines()))
    assert len(rows) == len(scores) == 24 and sum(r['frames'] for r in rows) == 2527
    counts, dual, delays = Counter(), Counter(), []
    for r, s in zip(rows, scores):
        key, speech, drafts = r['key'], r['speech'], r['proposals']
        last, wire = speech[-1], r['wire'][-1]
        assert key == s['key'] and not (r['sent'] or r['count'] or r['timeout'] or r['faults'])
        assert r['empty_jobs'] and r['expected_sha'] == r['decoded_sha']
        assert last['value']['sealed'] and last['value']['epoch'] == r['epoch']
        assert not any(a['key'][1] == last['key'][1] for a in speech[:-1])
        assert not any(p['key'] == last['key'] for p in drafts if not p['sealed'])
        if wire['refinement']:
            other, = wire['refinement']
            dual['changed' if words(wire['text']) != words(other) else 'same'] += 1
        if s['lost_guard']:
            assert wire['refinement'] and words(wire['text']) != words(other)
            assert last['value']['lost_guard'] and not any(a['value']['lost_guard'] for a in speech[:-1])
            assert s['final'] is None
            print('guard', key, wire['text'], '/', other)
        else:
            assert drafts[-1]['sealed'] and drafts[-1]['key'] == last['key'] and drafts[-1]['complete']
            assert s['final'] == drafts[-1]['ops'] and s['ready_ms'] == drafts[-1]['ms']
        flags = set()
        for p in drafts:
            early = p['ms'] < r['duration'] and not p['released']
            active = any(op not in ('wait', 'stop') for op in p['ops'])
            current = p['current']
            for name, test in [('all', True), ('current', current), ('early', early),
                               ('early current', early and current), ('early active', early and active),
                               ('early active current', early and active and current),
                               ('early active current complete', early and active and current and p['complete'])]:
                if test:
                    flags.add(name)
                    counts[name] += 1
            if early and active and current:
                delay = next(a['ms'] - p['ms'] for a in speech
                             if a['ms'] > p['ms'] and a['key'] != p['key'])
                delays.append(delay)
                print('early', key, p['revision'], round(p['ms'], 1), round(delay, 1),
                      p['ops'], p['complete'], p['key'][1])
            if early and not current and p['complete'] and active and p['ops'] == s['expected']:
                print('obsolete match', key, p['revision'], p['live_revision'])
        counts.update('clips '+name for name in flags)
    print(counts, dual)
    times('until different key', delays)
    for group in ('independent', 'dependent', 'negative', 'missing'):
        selected = [s for s in scores if s['cohort'] == group]
        print(group, len(selected), Counter((s['exact_text'], s['final_active'], s['exact_shape'])
                                            for s in selected))
    for feature in ('sealed_after_end_ms', 'first_active_ms', 'after_end_ms', 'since_seal_ms'):
        times(feature, [s[feature] for s in scores if s[feature] is not None])
    times('active', [s['after_end_ms'] for s in scores if s['final_active']])
    times('matching', [s['after_end_ms'] for s in scores if s['exact_shape']])
    times('forget', [e['elapsed'] for e in events if e['event'] == 'forget_end'])
    print('min RAM, commit headroom', *(min(e[k] for e in events) for k in ('available', 'headroom')))


if __name__ == '__main__':
    main()
