"""Recount the released text screen from its evidence alone."""
from collections import Counter
from hashlib import sha256
import json
from math import ceil, isfinite
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
SCENES = '308603e0ba4fc4167de63ea54943f19f0709ea1bd4aeafccf50a90368199db6a'
RUN = '75eb91cc76f9aea935cab7af140fcc3f0a6b70dd313d74623eef3816be151a32'
CANDIDATE = '3da703539c29b3f92412c4bc1f92e825ca1da6ff895433e81bc1bf41053dca80'
RUNTIME = '8867918f6a55e4decfafb2361990f78a34c73ffd5e13d44c8fb82cc35cf16ad2'
GROUPS = dict(fact=20, competitor=10, missing=10, report=10, other=10)


def load(name, pin):
    raw = (HERE/name).read_bytes()
    assert sha256(raw).hexdigest() == pin and raw.endswith(b'\n')
    if name == 'held.jsonl':
        assert b'\r' not in raw and not raw.startswith(b'\xef\xbb\xbf')
    return list(map(json.loads, raw.decode('utf8').splitlines()))


def answer(stages):
    names = [s['stage'] for s in stages]
    ids = [s['index'] for s in stages]
    times = [s['ms'] for s in stages]
    assert all(type(i) is int and 0 <= i <= 5 for i in ids)
    assert all(isfinite(t) and t >= 0 for t in times) and times == sorted(times)
    if len(names) == 1:
        assert names[0] in ('guarded', 'speaker', 'purpose') and ids == [0]
        return 0
    assert names[:2] == ['admitted', 'extracted'] and not ids[0]
    if not ids[1]:
        assert len(names) == 2
        return 0
    if names[2:] == ['unsupported']:
        assert ids[2] == 0
        return 0
    assert names[2] == 'supported' and ids[2] == ids[1] and len(names) == 4
    if names[3] == 'competitor':
        assert ids[3] == 0
        return 0
    assert names[3] == 'verified' and ids[3] == ids[1]
    return ids[3]


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    assert SCENES in (HERE/'reservation.md').read_text('utf8').splitlines()
    scenes = load('held.jsonl', SCENES)
    info, owner, ready, *results, cleanup, total = load('page60.jsonl', RUN)
    assert info == dict(inputs=SCENES, count=60, reference=False, candidate=CANDIDATE)
    assert owner['installed'] and owner['runtime'] == RUNTIME and ready['ready_ms'] > 0
    assert cleanup['clean'] and cleanup['failure'] is None and cleanup['samples'] > 0
    assert cleanup['minimum']['headroom'] >= 2048 and cleanup['minimum']['available'] >= 3072
    assert cleanup['peak_private_mib'] <= cleanup['cap_mib'] == owner['cap_mib']
    assert len(scenes) == len(results) == 60 and Counter(s['group'] for s in scenes) == GROUPS
    assert len({s['speech'] for s in scenes}) == len({s['title'] for s in scenes}) == 60
    assert len({line for s in scenes for line in s['lines']}) == 300
    assert Counter(s['answer'] for s in scenes) == {0: 30, **dict.fromkeys(range(1, 6), 6)}
    by_group = {k: Counter() for k in GROUPS}
    terminal = {k: Counter() for k in GROUPS}
    times = {'all': [], 'hit': [], 'miss': [], 'wrong': [], 'blocked': []}
    for i, (s, r) in enumerate(zip(scenes, results), 1):
        assert set(s) == {'id', 'group', 'speech', 'title', 'lines', 'answer'}
        assert i == s['id'] == r['key'] and s['group'] == r['group']
        assert s['title'] and 0 < len(s['speech'].split()) <= 36 and len(s['lines']) == 5
        assert all(0 < len(v) <= 145 and len(v.splitlines()) == 1 for v in s['lines'])
        g, gold = s['group'], s['answer']
        assert type(gold) is int and (gold > 0) == (g in ('fact', 'competitor'))
        assert gold == r['expected'] and r['history'][-1]['ms'] == r['ms']
        guess = answer(r['history'])
        outcome = ('hit' if guess == gold else 'wrong') if guess else ('miss' if gold else 'blocked')
        assert r['result'] == outcome
        by_group[g][outcome] += 1
        terminal[g][r['history'][-1]['stage']] += 1
        times['all'].append(r['ms'])
        times[outcome].append(r['ms'])
        if outcome == 'wrong':
            print('wrong', i, 'paragraph', guess)
    assert total['complete'] and total['summary'] == by_group
    assert total['median_ms'] == median(times['all'])
    for k in GROUPS:
        print(k, dict(by_group[k]), dict(terminal[k]))
    for k, values in times.items():
        ordered = sorted(values)
        print(k, len(ordered), 'median', round(median(ordered), 3),
              'p90', ordered[ceil(.9*len(ordered))-1], 'max', ordered[-1])


if __name__ == '__main__':
    main()
