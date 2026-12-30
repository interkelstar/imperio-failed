"""Completed-plan and transcript timing on five published synthetic acceptance journals."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median

BENCH = Path(__file__).resolve().parents[1]
RUNS = (
    ('native',   '1798442736925000000', '784107ff1e8168f62074e7fb2779c834ca0c7957400e0f3f7a13ee6eea434082'),
    ('terminal', '1798444716210181700', '7f8d5a01a0496ed223ca2377f5b7f6e7fd4198fbf363601b33ee9103c9eb5821'),
    ('session',  '1798446304712389600', '34d36e6b28f7701e7697a801d7ec8bbda4573aba8c7bc5f3e1eba920931f2b2c'),
    ('link',     '1798447900681267100', '8063df082c09b2ee4870357ec70cba6907dd84065106d014478e3f09ab70e8c7'),
    ('orbit',    '1798450297911468300', '875569686fa29505095971ef62c585b36fa043ef0bf0794295b1ba6b70479435'),
)
BUDGETS = (100, 300, 500)
CLASSES = dict.fromkeys(('tab', 'next', 'previous', 'first', 'last', 'back'), 'tab')
CLASSES.update(read='fact', find='fact')
CLOCKS = ('headroom', 'current', 'paired', 'gap', 'extension', 'two_slots', 'settled', 'whole')


def read(group, stamp, digest):
    path = BENCH / (group+'_holdout') / 'evidence' / ('trial-'+stamp+'.jsonl')
    raw = path.read_bytes()
    manifest = json.loads(path.with_suffix('.manifest.json').read_bytes())
    rows = [json.loads(line) for line in raw.splitlines()]
    if not (sha256(raw).hexdigest() == digest == manifest['sha256'] and
            manifest['complete'] and manifest['packaged'] and manifest['native'] and
            manifest['cases'] == [r['case']['key'] for r in rows] and
            manifest['passed'] == all(r['ok'] for r in rows)):
        raise ValueError(f'Unexpected trial {group}')
    return rows


def expected(row):
    """External first transition only. Never inspect a topic, phrase, observed plan or outcome."""
    route = row['case']['transitions']
    if not route:
        return None
    target = route[0]
    state = row['before']
    if 'order' in state:
        if target in state['order']:
            return 'tab'
        return {'fact': 'fact', 'end': 'bottom', 'down': 'down'}[target]
    if 'checked' in state and 'route' in state:
        return {'+': 'check', '-': 'uncheck'}.get(target[-1], 'select')
    raise ValueError('Unknown independent observation')


def words(text):
    return tuple(re.findall(r'[^\W_]+', text.casefold().replace('ё', 'е')))


def extends(old, new):
    more = new[len(old):]
    return new.startswith(old) and any(c.isspace() for c in more) and any(c.isalnum() for c in more)


def profile(row):
    goal = expected(row)
    events, end = row['events'], row['speech_end']
    speech = [(t, v[0], v[1]) for t,k,v in events if k == 'speech']
    if (not row['full_audio'] or any(a[0] > b[0] for a,b in zip(events, events[1:]))
            or not speech[-1][2] or speech[-1][0] < end or any(s[2] for s in speech[:-1])):
        raise ValueError('Incomplete or ambiguous timing')
    # A reply is not tagged with a source revision. Only associate it with the
    # last *published* text for measuring the next externally observable change.
    texts, plans = [], []
    for t, kind, value in events:
        if t >= end:
            break
        if kind == 'speech' and (not texts or texts[-1][1] != value[0]):
            texts.append((t, value[0]))
        if kind == 'plan':
            op = value[0] if value and value[0] not in ('wait','stop') else ''
            plans.append((t, op, len(texts)-1))
    clocks = dict.fromkeys(CLOCKS, 0)
    until = [t for t,_ in texts[1:]] + [end]
    spans = [deadline-t for (t,_),deadline in zip(texts, until)]
    final = words(speech[-1][1])
    remaining_texts = [words(v) for _,v,_ in speech]
    for i, (start, text) in enumerate(texts):
        if len(text) < 5:
            continue
        span = spans[i]
        clocks['gap'] = max(clocks['gap'], span)
        tokens = words(text)
        if tokens and tokens == final:
            clocks['whole'] = max(clocks['whole'], span)
        earlier = [j for j in range(i) if len(texts[j][1]) >= 5 and extends(texts[j][1], text)]
        if not earlier:
            continue
        clocks['extension'] = max(clocks['extension'], span)
        clocks['two_slots'] = max(clocks['two_slots'], min(span, max(spans[j] for j in earlier)))
        if tokens and all(future[:len(tokens)] == tokens
                          for (t,_,_),future in zip(speech, remaining_texts) if t >= start):
            clocks['settled'] = max(clocks['settled'], span)

    matches = pairs = extension_pairs = 0
    for n, (t, op, index) in enumerate(plans):
        # On controls measure exposure to any nonempty action, never correctness.
        if not op or (goal and CLASSES.get(op, op) != goal):
            continue
        matches += 1
        clocks['headroom'] = max(clocks['headroom'], end-t)
        if index < 0:
            continue
        change = min((at for at,other,_ in plans[n+1:] if other != op), default=end)
        left = min(until[index], change)-t
        clocks['current'] = max(clocks['current'], left)
        if n and plans[n-1][1] == op and 0 <= plans[n-1][2] < index:
            pairs += 1
            clocks['paired'] = max(clocks['paired'], left)
            extension_pairs += int(extends(texts[plans[n-1][2]][1], texts[index][1]))

    early = bool(row['times'] and row['times'][0] < end)
    if row['early'] != early:
        raise ValueError('Timing and external early verdict disagree')
    hits = [t-end for t,k,v in events if k == 'plan' and goal and v and CLASSES.get(v[0],v[0]) == goal]
    return dict(case=row['case']['key'], goal=goal, passed=row['ok'], early=early,
                plans=len(plans), matches=matches, pairs=pairs, ext_pairs=extension_pairs,
                first_hit=bool(goal and row['case']['transitions'][:1] == row['route'][:1]),
                movement=bool(row['times']),
                pre_send=any(t < end and kind == 'sent' for t,kind,_ in events),
                pre_observed=any(t < end and kind == 'observed' for t,kind,_ in events),
                later=any(t >= 0 for t in hits), first_match=min(hits, default=None),
                usable=[span for span,(_,v) in zip(spans,texts) if len(v) >= 5], **clocks)


def summarize(rows):
    totals = {key: sum(bool(r[key]) for r in rows) for key in
              ('passed','early','first_hit','movement','pre_send','pre_observed','plans',
               'matches','pairs','ext_pairs','later','whole')}
    totals['two_pairs'] = sum(r['pairs'] >= 2 for r in rows)
    totals['four_or_more'] = sum(r['matches'] >= 4 for r in rows)
    return dict(n=len(rows), **totals)


def main():
    positive, control = [], []
    for run in RUNS:
        rows = read(*run)
        live = []
        for r in rows:
            if 'events' not in r:
                if r.get('kind') != 'dependency' or r['ok']:
                    raise ValueError('Missing journal')
                print('Not replayed', r['case']['key'])
                continue
            live.append(profile(r))
        positive += [r for r in live if r['goal']]
        control += [r for r in live if not r['goal']]
        print(run[0], summarize([r for r in live if r['goal']]))
    browser = [r for r in positive if r['goal'] in ('tab','down','bottom')]
    print('Positive classes', Counter(r['goal'] for r in positive))
    for label, rows in (('all',positive), ('tab or scroll',browser), ('negative controls',control)):
        print(label, summarize(rows))
        observed = [r['first_match'] for r in rows if r['first_match'] is not None]
        if observed:
            print('Ever match, median first from speech end', len(observed), round(median(observed),2))
        print({k: [sum(r[k] > d for r in rows) for d in BUDGETS] for k in CLOCKS})
        print('Match, pairs, headroom/current/paired ms',
              [(r['case'], r['matches'], r['pairs'], *(round(r[k],2) for k in CLOCKS[:3]))
               for r in rows if r['matches']])
        intervals = [v for r in rows for v in r['usable']]
        print('Live windows, median, surviving', len(intervals), round(median(intervals),2),
              [sum(t > b for t in intervals) for b in BUDGETS])


if __name__ == '__main__':
    main()
