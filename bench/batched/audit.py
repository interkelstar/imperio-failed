"""Recompute the sealed smoke and full comparisons without opening an inference runtime."""
from collections import Counter
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'latency'))
import handoff

MODES = ('http', 'serial', 'draft', 'fused')
PLANS = ('bottom', 'tab bottom', 'top', 'tab top', 'down', 'down tab', 'tab bottom', 'tab top')
OTHER = {1, 3, 6, 7}
SCROLL = {'up', 'down', 'pagedown', 'pageup', 'top', 'bottom'}


def distribution(rows, first, last):
    v = sorted(row[last]-row[first] for row in rows if first in row and last in row)
    return [len(v), round(median(v), 1), round(v[ceil(.95*len(v))-1], 1)] if v else [0, None, None]


def check_event(event):
    r = dict(event)
    assert r['started'] >= r['onset']
    end = r['deadline']
    assert r['sealed'] == (end is None)
    if 'canceled' in r:
        assert r['canceled'] >= end and 'complete' not in r
    else:
        assert r['plan'][0] == r['op'] and r['complete'] >= r['tool']
    if 'tool' in r:
        assert r['started'] <= r['token'] <= r['tool']
    assert r['fresh'] == ('tool' in r and (end is None or r['tool'] < end))
    check = None
    if 'tool' in r and r['op'] not in SCROLL:
        check = r['tool']
    elif 'tool' in r and r.get('here') == 'HERE':
        check = max(r['tool'], r['source'])
    assert r.get('checked') == check
    return dict(r, tool=check if check is not None else r.get('tool'),
                fresh=check is not None and (end is None or check < end))


def audit(data, smoke, corrected=False, modes=MODES):
    records = [json.loads(line) for line in data.splitlines()]
    assert records[0]['group'] == 'abi' and records[0]['weights'] and records[-1]['group'] == 'done'
    static = [r for r in records if 'mode' not in r]
    assert [r['group'] for r in static] == ['abi', 'server', 'placement', 'direct', 'placement', 'done']
    for pos, runtime in [(2, 'http'), (4, 'dll')]:
        p = static[pos]
        assert p['runtime'] == runtime and p['samples'] > 0 and p['peak_engine_pct'] > 0
        assert p['unexpected_tcp'] == 0 and not p['errors'] and not p['pdh_errors']
    assert static[3]['layers'] == [43, 43] and static[3]['vulkan_model_mib'] > 0
    cases = [] if smoke else list(handoff.episodes(('b74', 'b77', 'b97')))
    assert set(r['mode'] for r in records if 'mode' in r) == set(modes)
    for mode in modes:
        groups = [r for r in records if r.get('mode') == mode]
        tests = [r for r in groups if r['group'] == 'probe']
        assert len(tests) == (2 if smoke else 8)
        assert [r['group'] for r in groups] == (['probe']*len(tests) + ['probe_difference']*3 +
                                                ['fixed'] + ['episode']*len(cases) +
                                                ['live', 'sealed', 'direct_cost'])
        fixed = groups[len(tests)+3]
        counts = Counter()
        for i, t in enumerate(tests):
            assert t['id'] == i and t['checks_done'] == max(t['source'], t['strip'], t['tool'])
            assert t['complete'] >= t['checks_done'] and t['joint'] == (mode == 'fused')
            assert t['here'] in ('HERE', 'OTHER') and t['catalog'] in ('VETO', 'SILENT')
            check_event(t)
            if corrected and mode != 'http':
                assert t['cost']['first_width'] == (3 if mode == 'fused' else 1)
            good = i not in OTHER
            allowed = t['here'] == 'HERE' and t['catalog'] == 'SILENT'
            truth = dict(plan_ok=t['plan'] == PLANS[i].split(),
                         here_ok=(t['here'] == 'HERE') == good,
                         veto_ok=(t['catalog'] == 'SILENT') == good,
                         missed_both=not good and allowed, false_block=good and not allowed)
            assert all(t[k] == value for k, value in truth.items())
            counts.update(truth)
        assert all(fixed[k] == value for k, value in counts.items())
        if mode == 'http':
            reference = tests
        for delta in groups[len(tests):len(tests)+3]:
            k = delta['field']
            assert delta['from_http'] == [i for i, (a, b) in enumerate(zip(tests, reference)) if a[k] != b[k]]
        live, sealed, replacements = [], [], []
        bound_pairs, proposals = [], {}
        for episode, row in zip(cases, groups[len(tests)+4:-3], strict=True):
            assert row['case'] == episode.key
            events = row['events']
            assert events[-1]['sealed'] and events[-1]['onset'] == episode.seal
            assert events[-1]['index'] == len(episode.live)
            timeline = [t for t, _ in episode.live] + [episode.end]
            for a, b in zip(events, events[1:]):
                i = a['index']
                assert i < b['index'] and (a['onset'], a['deadline']) == (timeline[i], timeline[i+1])
                assert b['started'] >= a.get('canceled', a.get('complete'))
                if 'canceled' in a and not b['sealed']:
                    replacements.append(dict(b, expiry=a['deadline']))
            live += events[:-1]
            sealed += events[-1:]
            base = handoff.score(episode, events)
            checked = handoff.score(episode, [check_event(r) for r in events])
            assert all(row[k] == value for k, value in base.items())
            assert row['checked_pairs'] == checked['paired'] and row['checked_spare_100'] == checked['spare_100']
            proposals[episode.key] = events[-1]['plan']
            if corrected and mode != 'http':
                # Conditional timing ceiling on the actual visited revisions.
                # Pretend every synchronized first batch immediately emits the
                # desired tool and skip *all* source, ASR and dispatch overhead.
                optimistic = []
                for r in events[:-1]:
                    if 'first_batch_us' not in r['cost']:
                        assert not r['fresh'] and 'canceled' in r and 'batches' not in r['cost']
                        optimistic.append(r)
                        continue
                    when = r['started'] + r['cost']['first_batch_us']/1000
                    optimistic.append(dict(r, tool=when, fresh=when < r['deadline'],
                                           op='down' if episode.key == 'b97' else 'tab'))
                bound = handoff.score(episode, optimistic + [events[-1]])
                bound_pairs.append((episode.key, bound['paired'], bound['spare_100']))
        timing, final, cost = groups[-3:]
        assert timing['n'] == len(live) and timing['successors'] == len(replacements)
        assert timing['fresh'] == sum(r['fresh'] for r in live)
        assert timing['canceled'] == sum('canceled' in r for r in live)
        assert timing['missed_token'] == sum('token' not in r for r in live)
        if mode == 'http':
            reference_plans = proposals
        assert timing['different_final'] == [k for k in proposals if proposals[k] != reference_plans[k]]
        for group, rows in [(fixed, tests), (timing, live), (final, sealed)]:
            for k, value in group.items():
                if '_to_' in k:
                    a, b = k.split('_to_')
                    assert value == distribution(replacements if a == 'expiry' else rows, a, b)
        direct = sum((Counter(r['cost']) for r in tests+live+sealed), Counter())
        assert cost == dict(mode=mode, group='direct_cost', **direct)
        if corrected and mode != 'http' and live:
            started = [r for r in live if 'first_batch_us' in r['cost']]
            delays = [r['cost']['first_batch_us']/1000 for r in started]
            assert all(0 < r['cost']['first_batch_us'] <= r['cost']['process_us'] and
                       r['cost']['first_width'] == (2 if r['joint'] else 1)
                       for r in started + sealed)
            print('Observed scheduling diagnostic', mode, 'live first batch median ms',
                  round(median(delays), 1), 'before deadline',
                  sum(r['started']+dt < r['deadline'] for r,dt in zip(started, delays)), '/', len(delays),
                  'joint live batches', sum(r['joint'] for r in live),
                  'optimistic pairs / spare 100', bound_pairs)
        print(mode, dict(counts), 'fresh', timing['fresh'], '/', len(live),
              'late exits', timing['deadline_to_canceled'], 'seal', final['onset_to_complete'])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    hashes = (HERE/'evidence/SHA256SUMS').read_text('ascii').splitlines()
    assert {entry.split()[1] for entry in hashes} == {
        'smoke-01.jsonl', 'full-01.jsonl', 'full-02.jsonl', 'full-03.jsonl'}
    assert len(hashes) == 4
    published = {}
    for digest, name in (entry.split() for entry in hashes):
        raw = (HERE/'evidence'/name).read_bytes()
        assert sha256(raw).hexdigest() == digest
        print(name, digest)
        audit(raw, name.startswith('smoke'), name in ('full-02.jsonl', 'full-03.jsonl'))
        rows = [json.loads(line) for line in raw.splitlines()]
        if name == 'full-03.jsonl':
            assert next(r['singleton'] for r in rows if r['group'] == 'direct')
            assert rows[-1]['singleton_accepted'] > 0 and rows[-1]['singleton_fallback'] > 0
        if name in ('full-02.jsonl', 'full-03.jsonl'):
            published[name] = {(r['mode'], r['group'], r.get('id', r.get('case'))):
                               [r.get(k) for k in ('plan', 'here', 'catalog', 'final')]
                               for r in rows if r['group'] in ('probe', 'episode')}
    a, b = published['full-02.jsonl'], published['full-03.jsonl']
    assert a.keys() == b.keys()
    print('Changed fixed judgments or sealed plans', [key for key, value in a.items() if b[key] != value])
