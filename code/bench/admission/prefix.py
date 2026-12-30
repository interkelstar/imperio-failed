"""Count current INT8 pairs after preparing a fixed first movement on archived PCM.

No model calls or runtime imports. All metadata beyond live publications is
used for validation, retrospective timing limits and scoring only.
"""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
PIN = '37d57d4ca92193b868322704c18b8496852dacef901156ef47ca4853d20a8f88'
DECK = '1e4e2a1e63c890398ca3a1a3cb29c1f4a59933911e01a3060fbc1ab125d288e7'
GRAPH = 'frames-1798513502501590900/int8/20d44fc87b1eda9eb801e34e814fe0be3397c670b3411a45440c5e6305cd8aa3'
LIMIT = 0.9928109049797058
OPS = ('left', 'right', 'first', 'last', 'up', 'down', 'top', 'bottom')
COSTS = (0, 400, 1054)
UI = 150


def require(ok):
    if not ok:
        raise ValueError('Course trace or clock mismatch')


def words(text):
    return tuple(''.join(c if c.isalnum() else ' ' for c in text.casefold()).split())


def read(path, digest):
    blob = (ROOT/path).read_bytes()
    require(sha256(blob).hexdigest() == digest)
    return [json.loads(v) for v in blob.splitlines()]


def inputs():
    rows = read('.local/course-1798513841862193800.jsonl', PIN)
    refs = read('bench/course/held.jsonl', DECK)
    gold = {r['key']: r for r in refs}
    require(len(gold) == len(refs) == 48 and len(rows) == 80)
    require({(r['mode'], r['key']) for r in rows} ==
            {('whole', i) for i in gold} | {('split', i) for i, v in gold.items() if '|' in v['words']})
    require(sum(r['frames'] for r in rows) == 10920 and sum(len(r['proposals']) for r in rows) == 1717)
    for r in rows:
        require(r['identity'] == GRAPH and r['pin'] == DECK and r['limit'] == LIMIT and r['peak'] < 850)
        require(gold[r['key']]['kind'] == r['kind'] and (r['edge'] is None) == (r['mode'] == 'whole'))
        pubs = r['updates']
        require([u[1] for u in pubs] == list(range(1, len(pubs)+1)))
        require(all(a[0] <= b[0] for a, b in zip(pubs, pubs[1:])))
        previous = 0
        for v in r['proposals']:
            _, i, raw, sealed = pubs[v['id']-1]
            require(previous < i and not sealed and v['start'] <= v['end']
                    and words(raw) == tuple(v['words'].split()))
            if v['answer']:
                op, segment, score = v['answer']
                require(v['clean'] and op in OPS and segment and 0 <= score <= 1)
                require(segment == v['words'].split()[:len(segment)])
            if v['mature'] is not None:
                require(v['answer'] and not v['late'] and v['mature'] >= v['end']+UI)
            previous = i
    return rows, gold


@dataclass(frozen=True)
class Pair:
    trigger: float
    earlier: float
    latest: float
    mature: float
    deadline: float
    op: str
    segment: tuple
    revision: int


def pairs(r, limit, *, keep_silent=False, once=False):
    """Prep starts on the first timely vote. Never bridge two votes across a miss."""
    anchor = prior = None
    triggered = False
    for v in r['proposals']:
        if v['end'] >= r['ms']:
            break
        if not v['clean'] or v['late']:
            anchor = prior = None
            continue
        proposal = v['answer']
        if anchor:
            epoch, op, segment, last, trigger = anchor
            if (v['epoch'] != epoch or v['id'] != last+1 or
                    v['words'].split()[:len(segment)] != segment or
                    (proposal and proposal[:2] != [op, segment])):
                anchor = prior = None
        if not proposal or proposal[2] <= limit:
            prior = None
            if keep_silent and anchor:
                anchor = epoch, op, segment, v['id'], trigger
            else:
                anchor = None
            continue
        op, segment, _ = proposal
        if once and triggered and not anchor:
            return
        triggered = True
        trigger = anchor[-1] if anchor else v['end']
        anchor = v['epoch'], op, segment, v['id'], trigger
        if prior and v['words'].startswith(prior['words']+' '):
            # The next publication is used only as a censoring time.
            due = r['ms']
            if v['id'] < len(r['updates']):
                due = min(due, r['updates'][v['id']][0])
            if v['mature'] is not None and v['mature'] < due:
                yield Pair(trigger, prior['end'], v['end'], v['mature'], due,
                           op, tuple(segment), v['id'])
        prior = v


def opportunity(pair, cost, clock):
    ready = pair.trigger+cost
    if clock == 'Both' and ready > pair.earlier:
        return None
    if clock == 'Latest' and ready > pair.latest:
        return None
    # In the loose ceiling only, allow the plan to finish during the last
    # revision, then charge a full 150 ms without crossing its deadline.
    at = max(pair.mature, ready+UI)
    return at if at < pair.deadline else None


def score(rows, gold, mode, cost, clock, limit=.5, keep_silent=False, once=False):
    counts, leads, examples = Counter(), [], []
    for r in sorted(rows, key=lambda x: x['key']):
        if r['mode'] != mode:
            continue
        key, kind = r['key'], r['kind']
        ref = tuple(words(gold[key]['words'].split('|')[0]))
        flags = set()
        for pair in pairs(r, limit, keep_silent=keep_silent, once=once):
            at = opportunity(pair, cost, clock)
            if at is None:
                continue
            if kind in OPS:
                if pair.op == kind:
                    if 'hit' not in flags:
                        leads.append(r['ms']-at)
                    flags.add('hit')
                    flags.add('exact' if pair.segment == ref else 'different')
                else:
                    flags.add('wrong')
            else:
                # Any pair in a repair is conservatively flagged.
                flags.add(kind)
            if r['edge'] is not None and pair.latest < r['edge']:
                flags.add('early')
            examples.append((key, pair, at, pair.segment == ref, pair.op == kind))
        counts.update(flags)
    return counts, leads, examples


def first_vote(rows, gold, mode, limit):
    counts = Counter()
    for r in rows:
        if r['mode'] != mode:
            continue
        v = next((p for p in r['proposals'] if p['clean'] and not p['late'] and p['end'] < r['ms']
                  and p['answer'] and p['answer'][2] > limit), None)
        if v is None:
            continue
        kind = r['kind']
        op, segment, _ = v['answer']
        if kind in OPS:
            counts['hit' if op == kind else 'wrong'] += 1
            ref = words(gold[r['key']]['words'].split('|')[0])
            counts['exact'] += int(op == kind and tuple(segment) == ref)
        else:
            counts[kind] += 1
        if r['edge'] is not None and v['end'] < r['edge']:
            counts['early'] += 1
    return counts


def check():
    def case(index, end, text, *, epoch=1, clean=True, late=False, op='right', n=1):
        return dict(id=index, epoch=epoch, words=text, clean=clean, late=late, end=end,
                    answer=[op, text.split()[:n], .9] if clean and op else None,
                    mature=end+150 if clean and not late and op else None)
    a = case(1, 100, 'one')
    b = case(2, 300, 'one two')
    c = case(3, 500, 'one two three')
    d = case(4, 700, 'one two three four')
    def simulate(*votes, keep=False, once=False):
        updates = [[100+200*i] for i in range(4)]
        return list(pairs(dict(ms=900, proposals=votes, updates=updates), .5,
                          keep_silent=keep, once=once))
    x, y, z = simulate(a, b, c, d)
    require(opportunity(z, 400, 'Both') == 850 and opportunity(y, 400, 'Both') is None)
    require(opportunity(y, 400, 'Latest') == 650 and opportunity(x, 400, 'Latest') is None)
    require(opportunity(y, 450, 'Overlap') is None and opportunity(y, 449, 'Overlap') == 699)
    for change in (dict(epoch=2), dict(clean=False), dict(op='left'), dict(n=2), dict(late=True)):
        other = case(2, 300, 'one two', **change)
        p, = simulate(a, other, c, d, keep=True)
        require(p.trigger == c['end'])
        require(not simulate(a, other, c, d, keep=True, once=True))
    require(simulate(a, c, d)[0].trigger == c['end'])
    gap = case(2, 300, 'one two', op=None)
    require(simulate(a, gap, c, d)[0].trigger == c['end'])
    require(simulate(a, gap, c, d, keep=True)[0].trigger == a['end'])
    require(not simulate(a, case(2, 300, 'different two')))


def table(headers, data):
    print('| '+' | '.join(headers)+' |')
    print('|'+'---|'*len(headers))
    for row in data:
        require(len(row) == len(headers))
        print('| '+' | '.join(map(str, row))+' |')
    print()


def main():
    check()
    rows, gold = inputs()
    print('# Fresh direction pairs after prefix preparation\n')
    print('See the [clock definitions](prefix.md). All times are in milliseconds. '
          'The calibrated threshold produced zero qualifying pairs at every cost in both renditions.\n')
    summary, details, singles = [], {}, []
    for mode in ('whole', 'split'):
        require(not any(list(pairs(r, LIMIT)) for r in rows if r['mode'] == mode))
        def control(counts, name):
            return '–' if mode == 'split' and name != 'repair' else counts[name]
        for limit in (.5, LIMIT):
            first = first_vote(rows, gold, mode, limit)
            singles.append([mode, '0.5' if limit == .5 else 'Calibrated', first['hit'], first['exact'],
                            first['wrong'], control(first, 'other'), control(first, 'deny'), first['repair'],
                            first['early'] if mode == 'split' else '–'])
        for cost in COSTS:
            for label, clock in [('Both', 'Both'), ('Once', 'Both'), ('Latest', 'Latest'),
                                 ('Overlap', 'Overlap'), ('Loose', 'Overlap')]:
                counts, leads, examples = score(rows, gold, mode, cost, clock,
                                                keep_silent=label == 'Loose', once=label == 'Once')
                if cost == 0 and label != 'Once':
                    require((counts['hit'], counts['exact'], counts['other']) ==
                            ((12, 10, 1) if mode == 'whole' else (5, 4, 0)))
                summary.append([mode, cost, label, counts['hit'], counts['exact'], counts['different'],
                                counts['wrong'], control(counts, 'other'), control(counts, 'deny'), counts['repair'],
                                counts['early'] if mode == 'split' else '–',
                                round(median(leads)) if leads else '–'])
                if cost == 1054:
                    for key, p, at, exact, correct in examples:
                        item = (mode, key, p.op, f'{p.revision-1} to {p.revision}',
                                *[round(t, 1) for t in (p.trigger, p.trigger+cost, p.earlier, p.latest,
                                                         at, p.deadline, p.deadline-at)],
                                'yes' if correct else 'no', 'yes' if exact else 'no')
                        details.setdefault(item, []).append(label)
    print('## First fresh vote per recording before any corroboration\n')
    table(['Mode', 'Threshold', 'Correct /24', 'Exact /24', 'Wrong op', 'Other /8',
           'Deny /8', 'Repair /8', 'Early'], singles)
    print('## Diagnostic threshold above 0.5\n')
    table(['Mode', 'Cost', 'Rule', 'Correct /24', 'Exact /24', 'Different span', 'Wrong op',
           'Other /8', 'Deny /8', 'Repair /8', 'Early', 'Median lead'], summary)
    print('## Pairs at 1054 ms\n')
    table(['Mode', 'Key', 'Op', 'Revisions', 'Trigger', 'Ready', 'Older', 'Latest',
           'After UI', 'Expires', 'Spare', 'Correct', 'Exact', 'Rules'],
          [[*item, ', '.join(labels)] for item, labels in sorted(details.items())])


if __name__ == '__main__':
    main()
