"""Published Compass clocks only. No inference, application, or UI dependencies."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import importlib.util
import json
from math import inf
from pathlib import Path
import sys
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[2]
CLOCK = '.local/parallel-1798517685299075200.jsonl'
DATA = 'bench/compass/held.jsonl'
OLD = 'bench/interleave/ceiling.py'
PINS = {
    CLOCK: '077bf6565c71cfcf4a21b9a23f4f8adce02fea0036f81437ec66d8979f450a6d',
    DATA: '7cb732587f0290a670a28978eb722fa95b98e2a324d2a4a96f4b7046c04e67fc',
    OLD: 'ddd5b85e8e6a7f0cf4271a1743783fe8aa08295e91029b883fa9815f1157d57a',
}
TAB = dict(left='previous', right='next', first='first', last='last')
OPS = dict(**TAB, up='up', down='down', top='top', bottom='bottom')
UI = 150.


def pin(name):
    p = ROOT/name
    assert p.resolve(strict=True) == p
    raw = p.read_bytes()
    if name == OLD:
        raw = raw.replace(b'\r\n', b'\n')
    assert sha256(raw).hexdigest() == PINS[name]
    return raw.decode('utf8')


def tokens(words):
    return tuple(''.join(c if c.isalnum() else ' ' for c in words.casefold()).split())


def inputs():
    rows = list(map(json.loads, pin(CLOCK).splitlines()))
    gold = {s['key']:s for s in map(json.loads, pin(DATA).splitlines())}
    assert len(rows) == 80 and set(gold) == set(range(1,49))
    assert {(r['mode'], r['key']) for r in rows} == (
        {('whole', k) for k in gold} | {('split', k) for k,v in gold.items() if '|' in v['words']})
    assert sum(r['frames'] for r in rows) == 7237
    counts = Counter()
    for r in rows:
        assert r['pin'] == PINS[DATA] and gold[r['key']]['kind'] == r['kind']
        assert r['complete'] and r['peak'] < 850 and not r['faults'] and not r['audio_fault']
        assert (r['edge'] is None) == (r['mode'] == 'whole')
        posts = r['updates']
        assert all(a[0] < b[0] for a,b in zip(posts, posts[1:]))
        vs = {v['seq']:v for v in r['proposals']}
        assert len(vs) == len(r['proposals']) and list(vs) == sorted(vs)
        for i,(at, rev, epoch, words, sealed) in enumerate(posts, 1):
            counts['posts'] += 1
            if sealed or at >= min(r['ms'], r['released']):
                assert i not in vs
                continue
            counts['live'] += 1
            if i not in vs:
                # The four unobserved publications lack lexical evidence in their epoch.
                assert epoch == -1
                continue
            v = vs[i]
            assert epoch > 0 and (at, rev, epoch) == (v['published'], v['id'], v['epoch'])
            assert at <= v['start'] <= v['end'] and tokens(words) == tuple(v['words'].split())
            counts['observed'] += 1
            if v['clean'] and not v['late']:
                assert not (v['quoted'] or v['revised'] or v['lost_guard'])
                assert v['end'] < min(posts[i][0], r['ms'], r['released'])
                counts['clean'] += 1
    assert counts == dict(posts=1196, live=1081, observed=1077, clean=836)
    return rows, gold


@dataclass(frozen=True)
class Pair:
    mode: str
    key: int
    kind: str
    i: int
    j: int
    first: float
    latest: float
    endpoint: bool
    anchor: bool
    strict: bool

    def room(self, both):
        return min(self.first, self.latest-UI) if both else self.latest-UI


def pairs(r, reference):
    """Find all clean earlier witnesses, allowing only continuous literal growth."""
    posts = r['updates']
    end = min(r['ms'], r['released'])
    vs = {v['seq']:v for v in r['proposals'] if v['clean'] and not v['late']}
    edge = r['edge'] or 0.
    initial = tokens(reference['words'].partition('|')[0])

    def anchored(i):
        return (posts[i-1][0] >= edge and '|' in reference['words']
                and tokens(posts[i-1][3])[:len(initial)] == initial)

    def width(i):
        due = min(end, posts[i][0])
        job = vs[i]['job']
        if job is not None:
            # A recorded invalidation can precede the publication of a new epoch.
            due = min(due, r['trace'][job]['until'])
        return due-posts[i-1][0]

    for j,b in vs.items():
        if b['published'] < edge:
            continue
        words = posts[j-1][3]
        for i in range(j-1, 0, -1):
            a = vs.get(i)
            if (not a or a['epoch'] != b['epoch'] or a['id']+1 != vs[i+1]['id']
                    or not posts[i][3].startswith(posts[i-1][3])):
                break
            old = posts[i-1][3]
            if len(old) < 5 or not any(c.isspace() for c in words[len(old):]):
                continue
            yield Pair(r['mode'], r['key'], r['kind'], i, j, width(i), width(j),
                       anchored(j), anchored(i) and anchored(j),
                       j == i+1 and b['words'].startswith(a['words']+' '))


def prior():
    """Reapply the exact historical vote gate and its 17 ms minimum work charge."""
    pin(OLD)
    spec = importlib.util.spec_from_file_location('earlier', ROOT/OLD)
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    recorded, votes = old.compass(SimpleNamespace(pin=pin, JOURNAL=CLOCK, TARGET=OPS))
    assert len(recorded) == 9
    for mode in ('whole', 'split'):
        selected = [w for w in votes if w.turn.startswith(mode+'-')]
        ok = old.posts(selected)
        risk = [w for w in selected if w not in ok]
        def count(fee, floor):
            return tuple(old.count(g, lambda w:fee, 0., fresh=floor) for g in (ok, risk))
        assert count(0., 17.) == ((6,3) if mode=='whole' else (5,0))
        assert count(340.074, 17.) == ((0,0) if mode=='whole' else (1,0))
        print('prior', mode, 'correct/risk', 'recorded CPU only', count(0.,0.),
              '17 ms floor', count(0.,17.), '340 ms', count(340.,17.))


def unique(group, fee, both=False):
    return {p.key for p in group if p.room(both) > fee}


def summary(rows, gold):
    data = [p for r in rows for p in pairs(r, gold[r['key']])]
    for mode in ('whole', 'split'):
        all_pairs = [p for p in data if p.mode == mode]
        groups = dict(any=all_pairs, second=[p for p in all_pairs if p.endpoint],
                      both=[p for p in all_pairs if p.anchor],
                      adjacent=[p for p in all_pairs if p.strict],
                      exact_adjacent=[p for p in all_pairs if p.anchor and p.strict])
        for name, group in groups.items():
            good = [p for p in group if p.kind in OPS]
            tabs = [p for p in good if p.kind in TAB]
            controls = [p for p in group if p.kind not in OPS]
            print(mode, name, 'positive revisions', len({(p.key,p.j) for p in good}),
                  'all/tabs/controls')
            for fee in (0., 17., 100., 150., 200., 340.):
                counts = [tuple(len(unique(g,fee,both)) for g in (good,tabs,controls))
                          for both in (False, True)]
                print(' ', fee, 'last', counts[0], 'twice', counts[1])
            if name in ('both', 'exact_adjacent'):
                for label,g in (('all',good), ('tabs',tabs)):
                    for both in (False, True):
                        best = {}
                        for p in sorted(g,key=lambda p:p.room(both)):
                            best[p.key] = p
                        top = sorted(best.values(), key=lambda p:-p.room(both))
                        print(' ', label, 'twice' if both else 'last',
                              'best headroom before checks (key:first-second, ms)',
                              [(f'{p.key}:{p.i}-{p.j}', round(p.room(both),3)) for p in top[:5]])
    return data


def main():
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and len(sys.argv) == 1):
        raise SystemExit('Use -I -B -S and no arguments')
    test = Pair('whole', 1, 'right', 2, 3, 100., 490., True, True, True)
    assert not unique([test],340.) and unique([test],339.) == {1}
    assert not unique([test],100.,True) and unique([test],99.,True) == {1}
    rows,gold = inputs()
    prior()
    summary(rows,gold)
    assert not {'desk_engine','desk_session','torch','numpy','transport'}.intersection(sys.modules)


if __name__ == '__main__':
    main()
