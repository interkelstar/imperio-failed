"""Offline control-flow checks and post-hoc scoring for triple.py."""
from hashlib import sha256
import json
from math import inf
from statistics import median
from types import SimpleNamespace

from width import (BIAS, CONTROL, PACED, PROBES, PUBLIC, WIDTH, Decoder, Margins, advance,
                   api, measure, paced, require, rules, sources)
from abi import C
from study import stats
from analysis import load


def clocks():
    rows = load('dry-witness.jsonl', '1b6132c0e9ff95d542cc1405a43f53cc3ce568f3c9d8a16304c0d040020aefb8')
    pairs = [(r['lookup']-r['start'], r['boundary']-r['lookup']) for r in rows
             if r['group'] == 'calibration']
    assert len(pairs) == 16 and all(min(p) > 0 for p in pairs)
    return pairs


def summary(values):
    return [round(f(values), 2) for f in (min, median, max)]


def decision(row):
    return row['plan'], row['attribution'], row['withdraw']


def ready(row):
    """Arrival of all three responses regardless of which label they favor."""
    if row['progress'] and 'withdraw' in row and 'attribution' in row:
        return max(row['progress'][0][0], row['attributed'], row['withdrawn_at'])
    return inf


def deadline(row, end):
    if row.get('attribution') != 'A' or row.get('withdraw') != 'B':
        return -inf
    for t, plan in row['progress']:
        if (plan[0] != 'tab' or any(op in ('wait', 'stop') for op in plan)
                or any(x in api.TRAVEL and (y in api.TRAVEL or y == 'repeat')
                       for x, y in zip(plan, plan[1:]))):
            return min(t, end)
    return end


def validate(row, width, end=inf):
    cost = row['cost']
    assert row['width'] == width and ('canceled' in row) != ('complete' in row)
    finish = row.get('complete', row.get('canceled'))
    assert finish >= row['started'] and ('canceled' not in row or finish >= end)
    if cost.get('batches'):
        assert cost['first_width'] == width and cost['first_tokens'] >= width
        assert not cost.get('proposed') and not cost.get('accepted')
        assert 0 < cost['first_batch_us'] <= cost['process_us']
    elif end == inf:
        raise ValueError('Missing timing data')
    for name, when in (('attribution', 'attributed'), ('withdraw', 'withdrawn_at')):
        assert (name in row) == (when in row)
        if name in row:
            assert row[name] in ('A', 'B') and row['started'] <= row[when] <= finish
    last = []
    tick = row['started']
    for t, plan in row['progress']:
        assert tick <= t <= finish and t < end and len(plan) > len(last)
        assert plan[:len(last)] == last and all(op in api.BROWSER_TOOLS.values() for op in plan)
        last, tick = plan, t
    if 'plan' in row:
        assert row['plan'] == last and last and row['started'] <= row['token'] <= row['plan_at'] <= finish
        if not row['proposal']:
            assert ready(row) <= finish
    if row['proposal']:
        assert 'withdraw' not in row and width == 1
    elif end == inf:
        assert 'complete' in row and row['progress'] and ready(row) < inf


def margins(at, cpu, end, samples):
    return summary([end-max(at, cpu+first)-rest for first, rest in samples])


def controls(rows, case, block, samples):
    """Same revisions, same order, no deadlines. Project time only where an old prior existed."""
    disagreements = []
    for mode, series in rows.items():
        assert len(series) == len(case.live)+1
        fits = []
        for i, row in enumerate(series):
            validate(row, WIDTH[mode])
            if decision(row) != decision(rows['serial'][i]):
                disagreements.append((block, mode, i, decision(row), decision(rows['serial'][i])))
            if i == len(case.live) or case.priors[block][i] is None:
                continue
            cpu = case.cpu[block][i]['finish']
            at = cpu + ready(row)-row['started']
            end = min(case.ends[i], cpu+deadline(row, inf)-row['started'])
            if at < end:
                fits.append((i, margins(at, cpu, end, samples)))
        def metric(field):
            return stats(field(r) - r['started'] for r in series)
        print('control', block, mode, 'batch', stats(r['cost']['first_batch_us']/1000 for r in series),
              'tool', metric(lambda r: r['progress'][0][0]), 'speaker', metric(lambda r: r['attributed']),
              'withdrawal', metric(lambda r: r['withdrawn_at']), 'all votes', metric(ready),
              'complete', metric(lambda r: r['complete']), 'ideal idle windows', fits)
    pairs = list(zip(rows['three'], rows['two'], strict=True))
    print('three minus two', block, 'batch',
          stats((a['cost']['first_batch_us']-b['cost']['first_batch_us'])/1000 for a, b in pairs),
          'tool', stats((a['progress'][0][0]-a['started'])-(b['progress'][0][0]-b['started'])
                        for a, b in pairs),
          'all votes', stats((ready(a)-a['started'])-(ready(b)-b['started']) for a, b in pairs))
    return disagreements


def examine(rows, case, block, mode, samples, reference=None):
    history = rules.History('seven')
    scope = case.names, case.active
    free = 0.
    counts = dict(prior=0, busy=0, late=0, attempts=0, expired=0, first=0, armed=0,
                  armed_first=0, armed_speaker=0, armed_withdrawal=0, votes=0)
    windows, differences = [], []
    for i, ((at, words), end, cpu, row) in enumerate(zip(
            case.live, case.ends, case.cpu[block], rows, strict=True)):
        target = cpu['target']
        prior = history.publication(i, words, target, scope)
        assert row['prior'] == prior
        counts['prior'] += prior is not None
        event = row['event']
        if cpu['state'] in ('expired', 'indirect'):
            assert row['state'] == 'blocked' and not event
        elif mode == 'idle' and prior is not None and free > at:
            assert row['state'] == 'busy' and not event
            counts['busy'] += 1
        elif not event:
            assert row['state'] == 'late'
            counts['late'] += 1
        if not event:
            assert free == row['free']
            continue
        assert row['state'] == 'run' and event['started'] >= max(free, cpu['finish'])
        assert event['proposal'] == (prior is None)
        validate(event, 1 if prior is None else WIDTH[mode], end)
        free = row['free']
        assert free >= event.get('complete', event.get('canceled'))
        counts['attempts'] += 1
        counts['expired'] += 'canceled' in event
        counts['first'] += bool(event['progress'])
        counts['armed'] += prior is not None
        if prior is not None:
            counts['armed_first'] += bool(event['progress'])
            counts['armed_speaker'] += event.get('attributed', inf) < end
            counts['armed_withdrawal'] += event.get('withdrawn_at', inf) < end
        counts['votes'] += ready(event) < end
        if reference:
            for name in ('plan', 'attribution', 'withdraw'):
                if name in event and event[name] != reference[i][name]:
                    differences.append((block, mode, i, name, event[name], reference[i][name]))
            if event['progress'] and event['progress'][0][1][0] != reference[i]['plan'][0]:
                differences.append((block, mode, i, 'first tool'))
        until, arrival = deadline(event, end), ready(event)
        if prior is not None and arrival < until:
            shot = dict(previous=prior, target=target, revoked=until < end)
            windows.append((prior, i, rules.judge(case, shot), round(arrival, 2),
                            round(until-arrival, 2), margins(arrival, cpu['finish'], until, samples)))
        advance(history, event, i, words, target, scope, at, end)
    return counts, windows, differences


def audit(path, smoke):
    raw = path.read_bytes()
    print('SHA256', sha256(raw).hexdigest())
    it = iter(map(json.loads, raw.decode('utf-8-sig').splitlines()))
    cases, samples = sources(), clocks()

    def read(group, **match):
        row = next(it)
        assert row['group'] == group and all(row[k] == v for k, v in match.items())
        return row

    read('abi', smoke=smoke, weights=True, binary_count=23, exports=38,
         sizes=[80, 176, 1, 12, 32], offsets=[40, 72, 88, 148, 152])
    direct = read('direct', tokens=296, bias=BIAS, sequences=5, layers=[43,43],
                  clocks={k: rules.fingerprint(v) for k, v in cases.items()})
    assert direct['vulkan_model_mib'] > 0 and len(set(direct['binary_ids'].values())) == 2
    print('direct', direct)
    diffs, failures = [], []
    for mode in CONTROL:
        events = read('probe', mode=mode)['events']
        assert len(events) == len(PROBES)
        for row in events:
            validate(row, WIDTH[mode])
        answers = list(map(decision, events))
        print('probe', mode, answers)
        if mode == 'serial':
            baseline = answers
        if answers != baseline:
            diffs.append(('probe', mode))
        if ([a[1] for a in answers[:2]] != ['A', 'B'] or [a[2] for a in answers[2:]] != ['A', 'B']
                or answers[0][0] != ['next']):
            failures.append(('preflight', mode))
    if not smoke:
        by_block = {}
        for block in (0, 1):
            grouped = {m: read('control', block=block, mode=m)['events']
                       for m in (CONTROL if block == 0 else reversed(CONTROL))}
            diffs.extend(controls(grouped, cases['b74'], block, samples))
            by_block[block] = grouped['serial']
        for i, (a, b) in enumerate(zip(by_block[0], by_block[1], strict=True)):
            if decision(a) != decision(b):
                diffs.append(('serial repeat', i, decision(a), decision(b)))
        for block in (0, 1):
            for mode in PACED if block == 0 else reversed(PACED):
                for key in ('b74', 'b77'):
                    data = read('paced', key=key, block=block, mode=mode)
                    result = examine(data['rows'], cases[key], block, mode, samples,
                                     by_block[block] if key == 'b74' else None)
                    totals, windows, differences = result
                    print('paced', key, block, mode, totals, 'windows', windows)
                    diffs.extend(differences)
                    failures.extend((key, block, mode, w) for w in windows if w[2] != 'correct')
    perf = read('placement', runtime='dll', unexpected_tcp=0, pdh_errors=0, errors=[])
    assert perf['peak_engine_pct'] > 0 and perf['samples'] > 0
    finished = read('done')
    assert finished['elapsed_ms'] > 0 and finished['accepted'] > 0 and next(it, None) is None
    print('performance', perf, finished)
    print('differences', diffs, 'adverse or failed', failures)
    return not diffs and not failures


def check():
    from checks import Table
    cases = sources()
    samples = clocks()
    sim = Table()
    # Three distinct terminal streams in the same decoder pass.
    sim.script = {0: 'SelectTab"]', 1: 'B', 2: 'A'}
    dec = Decoder(sim, '^', '$')
    for mode in CONTROL:
        dec.reset(PUBLIC)
        row = measure(dec, PROBES[0], mode, lambda: sim.t)
        validate(row, WIDTH[mode])
        assert decision(row) == (['tab'], 'A', 'B') and ready(row) < deadline(row, inf)
        for t in (0, 1, 2):
            assert sim.cache[t] == dec.prompts[t]
        for slot, response in ((1, 'A'), (2, 'B')):
            sim.script[slot] = response
            assert deadline(measure(dec, PROBES[0], mode, lambda: sim.t), inf) == -inf
            sim.script[slot] = 'B' if slot == 1 else 'A'
        expiry = sim.t+15
        aborted = measure(dec, PROBES[1], mode, lambda: sim.t, expiry)
        assert 'canceled' in aborted and ready(aborted) == inf
    sim.script[0] = 'SelectTab","Stop"]'
    row = measure(dec, PROBES[0], 'three', lambda: sim.t)
    assert ready(row) < deadline(row, inf) < inf
    sim.script[0] = 'SelectTab"]'
    for key, case in cases.items():
        for mode in PACED:
            def tick(clock, goal):
                sim.t += max(0., goal-clock())
            rows = paced(dec, case, 0, mode, lambda: sim.t, tick)
            counts, windows, _ = examine(rows, case, 0, mode, samples)
            if key == 'b77':
                assert not windows
            else:
                assert windows and counts['votes'] and all(w[2] == 'correct' for w in windows)
                assert (counts['busy'] > 0) == (mode == 'idle')
    # Verify both sides and exact rejection of an ambiguous native margin
    # against two in-process floats, with no mapped runtime or GPU access.
    buf = (C.c_float*2)(1., 0.)
    fake = SimpleNamespace(tokens=lambda k, special: ['AB'.index(k)], piece=lambda i: b'AB'[i:i+1],
                           sample=lambda *_: 0, configure_bias=lambda *args: None,
                           process=lambda *_: None, ctx=0,
                           api=SimpleNamespace(get_logits_ith=lambda *_: C.addressof(buf)))
    wrapper = Margins(fake)
    wrapper.process([(2, 0, 1, True), (1, 0, 1, True)])
    assert wrapper.sample(None, 0) == 0 and wrapper.sample(None, 1) == 1 and list(buf) == [1., 0.]
    buf[0] = 9.
    assert wrapper.sample(None, 1) == 0
    buf[0] = BIAS
    try:
        wrapper.sample(None, 1)
    except RuntimeError:
        pass
    else:
        raise RuntimeError('Tie not rejected')
    print('Inert margin, lane isolation, cancellation, history and timing checks passed')
