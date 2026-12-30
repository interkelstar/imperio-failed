"""Reconcile a complete floor run with published clocks. No execution APIs."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import probe  # imports the static ledger and pure helpers only


APP = '4ba77989e44a6d80b0730e4b2a9289013f5a3d34959afb3f3cddc2e2a8624d7f'
FULL = 'd2df21a948a32af56be505b0bcd95d33588929ba35a22d1759323e326513116d'
MODES = ('ordinary', 'ideal')
TRIAL = 'revision-floor-taa116an'
EVIDENCE = {
    'profile.json': '9cc1f32b378ce149eac8b5c33a013c793abc946bc749ee6293cf5d7be3edf8bd',
    'summary.json': 'cb042a2c9b04731f52546a41d771342fb7c1121f391847454eae623f5c64cff0',
}


def load(folder, file):
    p = folder/file
    assert p.resolve(strict=True) == p and p.is_file() and p.stat().st_size < 32*1024*1024
    data = p.read_bytes()
    digest = sha256(data).hexdigest()
    if folder.name == TRIAL:
        assert digest == EVIDENCE[file]
    print(file, digest)
    return json.loads(data)


def validate(p, summary):
    assert p['complete'] is True and p['full'] is True and p['arm'] == 'A'
    assert p['app'] == APP and p['backend'] in ('cpu', 'vulkan')
    assert p['pins'] == {**probe.stock.PINS, **probe.ledger.PINS, probe.ledger.JOURNAL: probe.ledger.COMPASS}
    assert p['watch']['samples'] and not p['watch']['unexpected']
    assert p['memory']['samples'] and not p['memory']['error']
    if p['backend'] == 'vulkan':
        assert any(p['watch']['engines'].values())
    prompts, clocks = probe.ledger.workload(True)
    assert p['workloads'] == probe.digest(prompts) == FULL
    sequence = list(prompts)
    if p['reverse']:
        sequence.reverse()
    assert [r['key'] for r in p['cases']] == sequence
    streams = defaultdict(list)
    for r in p['rows']:
        if r['kind'] == 'stream':
            streams[r['group']].append(r)
    assert len(streams) == 2*len(prompts)
    for c in p['cases']:
        a, b = (c[m] for m in MODES)
        for mode, value in zip(MODES, (a, b)):
            rows = streams[c['key']+'-'+mode]
            assert value['mode'] == mode and 0 <= value['first'] <= value['plan'] <= value['elapsed']
            assert type(value['speaker']) is bool and type(value['withdrawal']) is bool
            assert [r['slot'] for r in rows] == list(probe.SLOTS)*(2 if mode == 'ideal' else 1)
            for warm in rows[:-3]:
                proof = warm['receipt']
                assert proof['assigned'] and proof['terminal'] and not proof['text']
                assert proof['tokens'] == proof['sampled'] == warm['usage']['predicted_n']
                assert not proof['tokens'] or proof['tokens'] == 1 and proof['stop_match']
            calls = rows[-3:]
            assert [r['phase'] for r in calls] == ['plan', 'speaker', 'withdrawal']
            assert value['signatures'] == [probe.digest((r['signature'], r['answer'])) for r in calls]
            assert value['fresh'] == [r['usage']['prompt_n'] for r in calls]
            assert value['reused'] == [r['usage']['cache_n'] for r in calls]
            assert calls[1]['answer'] == probe.t_hash('B' if value['speaker'] else 'A')
            assert calls[2]['answer'] == probe.t_hash('A' if value['withdrawal'] else 'B')
        assert c['different'] == [s for s, x, y in zip(probe.SLOTS, a['signatures'], b['signatures']) if x != y]
        totals = lambda v: [x+y for x, y in zip(v['fresh'], v['reused'])]
        assert c['warm'] == (totals(a) == totals(b) and max(b['fresh']) <= 1 and min(b['reused']) > 0)
    assert summary == probe.evaluate(p['cases'], clocks)
    return clocks


def proposed(v):
    return bool(v['orders']) and not set(v['orders']).intersection(('wait', 'stop'))


def passed(v):
    return proposed(v) and not v['speaker'] and not v['withdrawal']


def tallies(clocks, values, rejected=()):
    """Intersect decisions and time on the same revision before counting turns."""
    groups = defaultdict(list)
    for c in clocks:
        rows = [(w, values[w['name']]) for w in c['windows']]
        budget = 'width' if c['group'] == 'Cirrus' else 'after_votes'
        expected = c['expected']
        fits = [(w, v) for w, v in rows if v['elapsed']+150 < w[budget]]
        eligible = [(w, v) for w, v in rows if passed(v) and v['orders'][0] == expected]
        match = [(w, v) for w, v in eligible if v['elapsed']+150 < w[budget]]
        groups[c['group']].append(dict(
            key=c['key'], present=bool(rows), timely=bool(fits),
            no_proposal=any(not proposed(v) for w, v in fits),
            vetoed=any(proposed(v) and not passed(v) for w, v in fits),
            exposed=any(passed(v) and v['orders'][0] != expected for w, v in fits),
            any_exposure=any(passed(v) and v['orders'][0] != expected for w, v in rows),
            matching=bool(eligible), on_time=bool(match),
            stable=any(w['name'] not in rejected for w, v in match),
            exact=any(w.get('exact') for w, v in match),
            callback=any(v['first']+150 < w[budget] for w, v in eligible),
            no_tail=any(v['elapsed']-v['plan']+v['first']+150 < w[budget] for w, v in eligible),
            free_ui=any(v['elapsed'] < w[budget] for w, v in eligible),
            paid_setup=any(v['elapsed']+v['prefill']+150 < w[budget] for w, v in eligible),
            slack=max((w[budget]-150-v['elapsed'] for w, v in eligible), default=None)))
    return groups


def describe(groups):
    for label, rows in groups.items():
        counts = {k:sum(r[k] for r in rows) for k, v in rows[0].items() if type(v) is bool}
        if label != 'Cirrus':
            del counts['exact']
        margins = {r['key']:round(r['slack'], 2) for r in rows if r['slack'] is not None}
        print(label, len(rows), counts, 'best matching margin ms', margins)


def nearby(clocks, values):
    """Expose the specific opportunities behind small counts. Never print speech."""
    for c in clocks:
        for w in c['windows']:
            v = values[w['name']]
            budget = w.get('after_votes', w['width'])
            if not (v['elapsed'] < budget or v['first']+150 < budget and passed(v)
                    and v['orders'][0] == c['expected']):
                continue
            print('window', w['name'], v['orders'], 'passes', passed(v),
                  'available', round(budget, 3), 'first', v['first'], 'plan', v['plan'],
                  'full', round(v['elapsed'], 3), 'margin', round(budget-150-v['elapsed'], 3),
                  'no-tail margin', round(budget-150-v['elapsed']+v['plan']-v['first'], 3))


def checks():
    # Exact deadline is late. Neither a vetoed proposal in the wide window
    # nor a valid answer in a different, narrow window earns a matching turn.
    case = dict(key='test', group='split-positive', expected='previous',
                windows=[dict(name='a', width=400, after_votes=300),
                         dict(name='b', width=400, after_votes=250)])
    v = dict(orders=['previous'], elapsed=100, first=20, plan=40,
             speaker=False, withdrawal=False, prefill=80)
    ordinary = dict(a=dict(v, withdrawal=True), b=v)
    flags = tallies([case], ordinary)[case['group']][0]
    assert flags['vetoed'] and flags['matching'] and flags['no_tail'] and not flags['on_time']
    moved = dict(a=v, b=v)
    ok = tallies([case], moved)[case['group']][0]
    assert ok['on_time'] and ok['stable'] and not ok['paid_setup'] and ok['slack'] == 50
    assert not tallies([case], moved, {'a'})[case['group']][0]['stable']
    negative = tallies([dict(case, expected=None)], moved)[case['group']][0]
    assert negative['exposed'] and not negative['matching']


def witnesses(values, rejected):
    """Only price pairs in the frozen Cirrus eligibility set. Never impute unseen calls."""
    import report
    assert Path(report.__file__).resolve() == probe.ledger.ROOT/'bench/admission/report.py'
    turns, _ = report.cirrus()
    totals = defaultdict(list)
    fields = ('second', 'unpriced', 'priced', 'prior_first', 'prior_plan', 'both_full', 'exact_both',
              'stable_both', 'stable_exact')
    for turn in turns:
        exact = set(report.scored(turn, exact=True))
        flags = set()
        for i, j in report.scored(turn):
            first, second = turn.live[i], turn.live[j]
            b = values[f'{turn.key}-{j}']
            if not (passed(b) and b['orders'][0] == 'tab' and b['elapsed']+150 < second.due-second.start):
                continue
            flags.add('second')
            a = values.get(f'{turn.key}-{i}')
            if a is None:
                flags.add('unpriced')
                continue
            flags.add('priced')
            if not proposed(a) or a['orders'][0] != 'tab':
                continue
            room = first.due-first.start
            if a['first'] < room:
                flags.add('prior_first')
            if a['plan'] < room:
                flags.add('prior_plan')
            if passed(a) and a['elapsed'] < room:
                flags.add('both_full')
                if (i, j) in exact:
                    flags.add('exact_both')
                if not rejected.intersection((f'{turn.key}-{i}', f'{turn.key}-{j}')):
                    flags.add('stable_both')
                    if (i, j) in exact:
                        flags.add('stable_exact')
        for key in flags:
            totals[key].append(turn.key)
    print('Cirrus earlier publication', {f:totals[f] for f in fields})


def main():
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and len(sys.argv) == 2 and re.fullmatch('revision-floor-[a-z0-9_]{8}', sys.argv[1])):
        raise SystemExit('Use -I -B -S and one revision-floor run directory basename')
    folder = probe.ledger.ROOT/'.local/engine-lab'/sys.argv[1]
    checks()
    profile, summary = load(folder, 'profile.json'), load(folder, 'summary.json')
    clocks = validate(profile, summary)
    print(profile['backend'], 'paired ms', summary['paired_ms'], 'differences', summary['differences'],
          'partial', summary['partial'])
    samples = profile['memory']['timeline']
    print('sampled minima MiB', {k:min(s[k] for s in samples) for k in ('available', 'headroom')})
    rejected = set(summary['differences']).union(summary['partial'])
    for mode in MODES:
        values = {r['key']:r[mode] for r in profile['cases']}
        print(mode, summary[mode]['medians'])
        describe(tallies(clocks, values, rejected))
        witnesses(values, rejected)
        nearby(clocks, values)
        for key in sorted(rejected.union({'dispatch-16'}, (f'split-21-{n}' for n in range(12, 17)))):
            v = values[key]
            print(key, v['orders'], 'speaker', v['speaker'], 'withdrawal', v['withdrawal'])
    if rejected:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
