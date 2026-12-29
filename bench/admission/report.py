"""Read only pinned public synthetic ledgers. Pure standard library, no desktop imports."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
import json
from math import ceil, inf
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
LOCAL = '.local/independent/'
CIRRUS = 'bench/cirrus_holdout/'
BATCH = 'bench/batched/evidence/'
SIGNED = (
    ('Installed 0.2.28', '1798512697638074600', '1798512697629560400',
     '9d881518eecd4d16e0c86590fe0e2dddce016f723b87d0dbaad1f973ae537ecb',
     'b8cdd74ac161daa2a7ae19e06bca33a105538181fd26004a78a397c82fa34691'),
    ('Development C', '1798513387234694000', '1798513387234694000',
     'adeb5394d503af18feda5bcb27e6e6d874174c6785f19920dfd7d7a4366503f9',
     '0f72b71591d90f68c49dd5d4880827c6b61b85c1c2099b6032b202447db064aa'),
)
# Post-hoc offsets in the stimulus and the live ASR. None = no full target before end.
# A distorted name still earns time in the generous column. These never schedule work.
ANCHORS = {
    'b2101': (5, None), 'b2105': (7, 2699.93), 'b2106': (7, None),
    'b2109': (6, 2694.81), 'b2110': (15, None), 'b2111': (4, None),
    'b2114': (5, 2357.02), 'b2115': (10, 3623.86), 'b2116': (7, 3308.63),
    'b2120': (7, 3355.23), 'b2122': (7, 2422.11),
}
# Original destination in the four dry positive branches. Others are controls for it.
DRY = {0: 6, 5: 6, 10: 5, 15: 6}
UI = 150.


def require(ok):
    if not ok:
        raise ValueError('Ledger or timing invariant failed')


def load(name, pin, *, lines=True):
    blob = (ROOT/name).read_bytes()
    require(sha256(blob).hexdigest() == pin)
    return [json.loads(row) for row in blob.splitlines()] if lines else json.loads(blob)


def norm(text):
    return ''.join(c if c.isalnum() else ' ' for c in text.casefold().replace('ё', 'е')).split()


@dataclass(frozen=True)
class Stamp:
    start: float
    due: float
    words: str


@dataclass(frozen=True)
class Turn:
    key: str
    live: tuple
    # Retrospective scoring metadata only.
    first: float
    second: float
    exact: tuple = ()


def timeline(events, end):
    updates = []
    for t, text, sealed in events:
        if t >= end or sealed:
            end = min(end, t)
            break
        if not updates or text != updates[-1][1]:
            updates.append((t, text))
    times = [t for t, _ in updates] + [end]
    require(all(a < b for a, b in zip(times, times[1:])))
    return tuple(Stamp(t, times[i+1], words) for i, (t, words) in enumerate(updates))


def speech(row):
    require(row['full_audio'] and not row['timeout'] and not row['faults'] and row['peak_age_ms'] < 850)
    end = min(row['speech_end'], row.get('release_ms', inf))
    return timeline(((t, *data) for t, kind, data in row['events'] if kind == 'speech'), end)


def cirrus():
    deck = load(CIRRUS+'deck.json', 'b549a7586c64c529a4771a1aade15a3e7aa4e05f3addcfea6b9465eb6284972d', lines=False)
    data = load(CIRRUS+'evidence/trial/receipts.jsonl',
                'c72e2a83b0a2714080a78b6b82b28af0803a701bbf1496d9733c393226a993e7')
    requests = {r[0]: r for r in deck['requests']}
    require(len(data) == 24 and [r['key'] for r in data] == list(requests))
    require([r['key'] for r in data if 'events' not in r] == ['b2107'])
    cases, controls = [], []
    for r in data:
        key = r['key']
        if not key.startswith('b') or 'events' not in r:
            continue
        live = speech(r)
        require(not r['early'] and r['group'] == requests[key][2])
        if key in ANCHORS:
            n, t = ANCHORS[key]
            reference = tuple(norm(requests[key][3])[:n])
            require(t is None or any(v.start == t for v in live))
            cases.append(Turn(key, live, t or inf, t or inf, reference))
        else:
            controls.append(Turn(key, live, 0, 0))
    require(len(cases) == 11 and len(controls) == 6)
    return cases, controls


def dry():
    rows = load(BATCH+'dry-witness.jsonl', '1b6132c0e9ff95d542cc1405a43f53cc3ce568f3c9d8a16304c0d040020aefb8')
    checks = {r['index']: r['boundary']-r['start'] for r in rows if r['group'] == 'calibration'}
    require(len(checks) == 16 and min(checks.values()) > 0)
    runs, targets = [], 0
    for mode in ('one', 'seven'):
        table = {r['index']: r for r in rows if r['group'] == 'trial' and r['mode'] == mode}
        require(set(table) == set(range(16)))
        cases, controls = [], []
        for i, r in sorted(table.items()):
            rec = r['records']
            targets += sum(x['target'] is not None for x in rec)
            require(r['peak_age'] < 850 and len(r['onsets']) == 1 and rec[-1]['sealed'])
            live = timeline(((x['onset'], x['words'], x['sealed']) for x in rec), min(r['end'], r['release']))
            if i not in DRY:
                controls.append(Turn(str(i), live, 0, 0))
                continue
            # Optimistic text separation from other endings with identical opening PCM.
            alternatives = [a for a in table.values() if a['first'] == r['first'] and a['index'] != i]
            require(len(alternatives) >= 2 and all(a['order'] == r['order'] for a in alternatives))
            other = [''.join(norm(a['records'][-1]['words'])) for a in alternatives]
            prefix = norm(rec[-1]['words'])[:DRY[i]]
            first = next((v.start for v in live if v.start >= r['first_end']
                          and norm(v.words)[:len(prefix)] == prefix), inf)
            second = next((v.start for v in live if v.start >= r['correction'] and
                           not any(a.startswith(''.join(norm(v.words))) for a in other)), inf)
            cases.append(Turn(str(i), live, first, max(first, second)))
        runs.append((mode, cases, controls))
    return runs, checks, targets


def signed(spec):
    label, trial, trace, a, b = spec
    speech_rows = load(LOCAL+'continuous-'+trial+'.jsonl', a)
    timings = load(LOCAL+'overlap-'+trace+'.jsonl', b)
    samples, paired = {}, []
    for row, log in zip(speech_rows, timings, strict=True):
        key = log['key']
        paired.append(log['digest'])
        require(row['case']['key'] == key and row['times'] == log['times']
                and row['pcm_sha256'] == log['digest'] and row['speech_end'] == log['speech_end'])
        speech(row)
        events = sorted(log['events'], key=lambda e: e[0])
        seal = max(t for t, k, v in row['events'] if k == 'speech' and v[1])
        attempt, op = next(((e[0], e[2]) for e in events if e[1] == 'attempting'), (inf, ''))
        require(attempt > row['speech_end'])
        calls = [e for e in events if seal <= e[0] < attempt and e[1] == 'ask']
        if op != 'tab' or [e[2] for e in calls] != ['PRIME', 'ATTRIBUTION', 'WITHDRAWAL']:
            continue
        p, speaker, veto = calls
        require(all(e[4] for e in calls) and p[0] <= p[5][0] <= p[3] <= speaker[3] <= veto[0] <= veto[3] < attempt)
        # Caller spans can overlap the plan tail. Measure their union on the original clock.
        samples[key] = (p[5][0]-p[0], p[3]-p[0], veto[3]-veto[0], veto[3]-p[0],
                        attempt-veto[3], attempt-p[0])
    require(set(samples) == {'c01', 'c02', 'c04', 'c09'} and len(paired) == 10)
    return label, tuple(median(col) for col in zip(*samples.values())), paired, min(s[3] for s in samples.values())


def service(live, cost, debt):
    """Offer every publication, no annotations, target, second onset or future text.

    debt=None gives a fresh idle worker per revision. A deadline triggers
    cancellation even when the previous cancellation is still draining.
    """
    free = 0.
    times = []
    for s in live:
        start = s.start if debt is None else max(free, s.start)
        if len(s.words) < 5 or start >= s.due:
            times.append(inf)
            continue
        ready = start + cost
        if debt is not None:
            free = ready if ready < s.due else s.due + debt
        times.append(ready if ready < s.due else inf)
    return times


def pairs(live):
    for j, b in enumerate(live):
        for i in range(j-1, max(-1, j-8), -1):
            a = live[i]
            if not live[i+1].words.startswith(a.words):
                break
            tail = b.words[len(a.words):].lstrip('.,!?…:;')
            if len(a.words) >= 5 and tail[:1].isspace() and any(c.isalnum() for c in tail):
                yield i, j


def scored(c, exact=False):
    for i, j in pairs(c.live):
        a, b = c.live[i], c.live[j]
        if a.start < c.first or b.start < c.second:
            continue
        if exact and any(tuple(norm(v.words)[:len(c.exact)]) != c.exact for v in (a, b)):
            continue
        yield i, j


def room(c, ui):
    return max(((min(a.due-a.start, b.due-b.start-ui), i, j)
                for i, j in scored(c) for a, b in [(c.live[i], c.live[j])]), default=None)


def fits(c, cost, ui, debt=None, exact=False):
    times = service(c.live, cost, debt)
    return any(times[i] < c.live[i].due and times[j]+ui < c.live[j].due for i, j in scored(c, exact))


def table(headers, rows):
    print('| '+' | '.join(headers)+' |')
    print('|'+'---|'*len(headers))
    for row in rows:
        require(len(row) == len(headers))
        print('| '+' | '.join(str(v) for v in row)+' |')
    print()


def verify():
    live = timeline([(1, 'alpha', False), (10, 'alpha', False), (21, 'alpha beta', False),
                     (60, 'alpha betaz', False), (74, 'alpha betaz next', True)], 90)
    require(len(live) == 3 and live[-1].due == 74)
    c = Turn('test', live, 1, 21)
    require(fits(c, 19, 19) and not fits(c, 20, 19) and not fits(c, 19, 20))
    require(not fits(Turn('test', live, 1, 60), 19, 0))
    require(service(live, 21, 20) == [inf, inf, inf])
    reset = timeline([(1, 'alpha', False), (20, 'delta', False), (40, 'alpha beta', False)], 100)
    require(not list(pairs(reset)))
    require(not list(pairs(timeline([(1, 'alpha', False), (20, 'alpha.', False)], 30))))
    # Expiry at 11 plus 12 ms of retirement skips the next update altogether.
    missed = timeline([(1, 'alpha', False), (11, 'alpha b', False), (21, 'alpha b c', False)], 50)
    require(service(missed, 13, 12) == [inf, inf, 36])


def vote(x, op):
    if not x or x.get('op') != op or 'checked' not in x:
        return inf
    if op == 'down' and x.get('here') != 'HERE':
        return inf
    if x.get('joint_label') == 'A':
        return max(x['joint_ready'], x['checked'])
    return x.get('after_veto', inf) if x.get('attribution') == 'A' else inf


def abi():
    log = load(BATCH+'coissue-full.jsonl', '338b2fa7724fcf94425de048b74a82eb601634cd7335ce0206402bbb9d1284ec')
    source = {}
    for trial, pin in (
        ('transfer_holdout/evidence/trial-1798438851416284900.jsonl',
         '31b5697be8da39a6a1f2cab192d17cb9d5cf35efee524396cb61c4dcd01a5ad9'),
        ('native_holdout/evidence/trial-1798442736925000000.jsonl',
         '784107ff1e8168f62074e7fb2779c834ca0c7957400e0f3f7a13ee6eea434082')):
        source.update((r['case']['key'], r) for r in load('bench/'+trial, pin))
    tab_costs, exits, rows = [], [], []
    for key, op, anchor in [('b74', 'tab', 10), ('b77', 'tab', 0), ('b97', 'down', 2)]:
        live = tuple(s for s in speech(source[key]) if len(s.words) >= 5)
        def events(group):
            row, = [r for r in log if (r['group'], r.get('mode'), r.get('case')) == (group, 'coissue', key)]
            return row['events']
        timed = {e['index']: e for e in events('episode') if not e['sealed']}
        controls = events('uninterrupted')[:-1]
        require(len(live) == len(controls))
        # No anchor on b77. Even a partial name before the correction can be dangerous.
        case = Turn(key, live, live[anchor].start, live[anchor].start)
        actual, ideal, delayed = [], [], []
        for i, (s, u) in enumerate(zip(live, controls)):
            require(u['index'] == i and u['coissued'] and u['onset'] == 0)
            r = timed.get(i)
            if r:
                require(s.start == r['onset'] <= r['started'] < r['deadline'] == s.due)
                if 'canceled' in r:
                    exits.append(r['canceled']-r['deadline'])
            cost = vote(u, op)-u['started']
            if cost < inf and op == 'tab':
                tab_costs.append(cost)
            actual.append(vote(r, op))
            ideal.append(s.start + cost)
            delayed.append(r['started'] + cost if r else inf)
        for label, ready in [('Observed', actual), ('Idle', ideal), ('Recorded starts', delayed)]:
            feasible = [(live[j].due-ready[j], i, j) for i, j in scored(case)
                        if ready[i] < live[i].due and ready[j] < live[j].due]
            rows.append((key, label, max(feasible, default=None)))
    require(min(exits) >= 0 and len(tab_costs) > 0)
    return rows, tab_costs, sorted(exits)


def number(n):
    return str(Decimal(str(round(n, 6))).quantize(Decimal('.01'), rounding=ROUND_HALF_UP))


def report():
    verify()
    cir, external = cirrus()
    runs, checks, targets = dry()
    shipped, dev = map(signed, SIGNED)
    require(shipped[2] == dev[2])
    historical, tabs, exits = abi()
    typical, p95 = median(exits), exits[ceil(.95*len(exits))-1]
    direct = median(tabs)
    veto = shipped[1][2]
    print('# Admission on archived speech clocks\n')
    print('All times in ms. See [method and interpretation](README.md). '
          'The table uses the earliest interrupting deadline. All comparisons use unrounded times.\n')
    print('## Signed worker cost samples\n')
    table(['Origin', 'First token', 'Plan', 'Withdrawal', 'Plan through vetoes', 'Vetoes to attempt', 'Plan to attempt'],
          [[name, *map(number, metrics)] for name, metrics, *_ in (shipped, dev)])
    print(f'Four matched post-seal episodes per row. Separate dry UI calibrations had median '
          f'{number(median(checks.values()))} over {len(checks)} strips. '
          f'C ABI tab plus speaker samples without deadlines had median {number(direct)} over {len(tabs)} '
          f'unsealed inputs. Timed C ABI cancellations returned a median {number(typical)} and '
          f'nearest-rank p95 {number(p95)} after deadline over {len(exits)} cancellations.\n')
    longest = max(c.live[j].due-c.live[j].start for c in cir for _, j in scored(c))
    print(f'On Cirrus even a free first vote leaves a longest second interval of {number(longest)}. '
          f'The fastest signed plan through both vetoes in these samples took '
          f'{number(shipped[3])} installed and {number(dev[3])} in development, before UI work.\n')
    print('## Timing opportunities by episode\n')
    def column(cases, cost, ui, debt, exact=False):
        count = sum(fits(c, cost, ui, debt, exact) for c in cases)
        return f'{count}/{len(cases)}'
    rows = []
    for label, cost, ui, debt in [
        ('Zero work', 0, 0, None), ('UI alone', 0, UI, None),
        ('Design budget', 250, UI, None),
        ('Signed installed', shipped[1][3], UI, None),
        ('Signed development', dev[1][3], UI, None),
        ('Signed minus 205 ms', shipped[1][3]-205, UI, None),
        ('C ABI two lanes', direct, UI, None),
        ('C ABI + median exit', direct, UI, typical),
        ('C ABI + p95 exit', direct, UI, p95),
        ('C ABI + separate veto', direct+veto, UI, None),
        ('100 ms sensitivity', 100, UI, None)]:
        def count(cases, exact=False):
            return column(cases, cost, ui, debt, exact)
        rows.append([label, number(cost), number(ui), count(cir), count(cir, True), count(external),
                     *[count(group) for _, a, b in runs for group in (a, b)]])
    table(['Cost basis', 'Per vote', 'UI', 'Cirrus', 'Exact', 'Other browser',
           'One', 'Other', 'Seven', 'Other'], rows)
    print(f'Across both dry schedules there were {targets} logged CPU target observations. '
          'Other columns count timing exposure on every non-target turn, including controls. '
          'No column measures successful authorization.\n')
    print('## Per-turn best pair with 150 ms reserved for preflight\n')
    detail = []
    for name, group in [('Cirrus', cir), *((m, g) for m, g, _ in runs)]:
        for c in group:
            choice = room(c, UI)
            if choice is None:
                detail.append([name, c.key]+['–']*6)
                continue
            budget, i, j = choice
            a, b = c.live[i], c.live[j]
            detail.append([name, c.key, *map(number, (a.start, a.due-a.start, b.start, b.due-b.start,
                                                       budget, budget-direct))])
    table(['Clock', 'Key', 'First', 'Width', 'Second', 'Width', 'Vote budget', 'Less C ABI'], detail)
    print('## Same-revision C ABI comparison\n')
    result = []
    for key, mode, choice in historical:
        if not choice:
            result.append([key, mode, '–', '–', '–', '–'])
        else:
            margin, i, j = choice
            result.append([key, mode, f'{i} to {j}', *map(number, (margin, margin-UI, margin-UI-veto))])
    table(['Key', 'Schedule', 'Best pair', 'Spare', 'Less UI', 'Less UI and final withdrawal'], result)
    print('b77 is a retraction of the initial target. A pair there is adverse exposure. '
          'b97 includes its source check. A dash means no pair qualified even before the UI charge.')


if __name__ == '__main__':
    report()
