"""Read-only timing projection. No speech, model, UI, transport or OS integration."""
from dataclasses import dataclass
from hashlib import sha256
import json
from math import inf
from pathlib import Path
from statistics import median
import sys


ROOT = Path(__file__).resolve().parents[2]
FLOOR = ROOT/'bench/revision_floor'
PINS = {
    'audit.py':'bb51a826af39158813064568da075069b6f3067830850e2bbd354d61a5a3bf3f',
    'ledger.py':'813c9f3f914c55dc3bbb1106d6d6bf5ca3f49fbb7f21867ce803aeef3a540fa4',
    'probe.py':'3fd5a837fc46f4444dc027fcdb4bda7e593f0fc1dc50aeeee7888f52e21abb2b',
}
UI = 150.
SECOND = 17.
LEADS = (0., 80., 160., 205., inf)


@dataclass(frozen=True)
class Window:
    turn: str
    revision: str
    width: float
    gap: float
    prior_vote: float
    fresh: float
    expected: str | None
    observed: str | None
    early: bool = False

    def spare(self, cost, lead, fresh=SECOND, branch=0.):
        # A new current reading and a completed forecast are both necessary.
        # The real read cannot start before publication. A late prior vote
        # precludes starting the forecast, even on an exactly guessed input.
        hidden = min(max(0., self.gap-max(fresh, self.prior_vote, branch)), lead)
        return self.width - UI - max(fresh, self.fresh, cost-hidden)


def aligned(a, b):
    return (a['clean'] and b['clean'] and not a['late'] and not b['late']
            and a['job'] is not None and a['job'] == b['job']
            and a['epoch'] == b['epoch'] and a['seq']+1 == b['seq'] and a['id']+1 == b['id']
            and a['published'] <= a['start'] <= a['end'] < b['published'] <= b['start'] <= b['end']
            and a['answer'] and b['answer'] and a['answer'][2] > .5 and b['answer'][2] > .5
            and a['answer'][:2] == b['answer'][:2] and b['words'].startswith(a['words']+' '))


def compass(ledger):
    recorded, pairs = [], []
    for r in map(json.loads, ledger.pin(ledger.JOURNAL).splitlines()):
        key = f"{r['mode']}-{r['key']}"
        posts = r['updates']
        windows = {w['seq']:w for w in r['windows']}
        for a,b in zip(r['proposals'], r['proposals'][1:]):
            if not aligned(a,b):
                continue
            i = b['seq']
            start, number, epoch, words, sealed = posts[i-1]
            assert (start, number, epoch, sealed) == (b['published'], b['id'], b['epoch'], False)
            due = min(r['ms'], r['released'], posts[i][0] if i < len(posts) else inf)
            actual = windows.get(i)
            ready = b['end']
            if actual:
                assert actual['op'] == b['answer'][0] and actual['at'] >= ready
                due, ready = min(due, actual['until']), actual['at']
            # Use literal growth as an additional restriction on starting
            # before publication. An earlier normalization match is not enough.
            gap = start-a['published'] if words.startswith(posts[i-2][3]) else 0.
            w = Window(key, f'{key}-{i}', due-start, gap, a['end']-a['published'], ready-start,
                       ledger.TARGET.get(r['kind']), ledger.TARGET[b['answer'][0]],
                       r['edge'] is not None and ready < r['edge'])
            pairs.append(w)
            if actual:
                recorded.append(w)
    assert len(recorded) == 9
    return recorded, pairs


def cirrus():
    import report
    assert Path(report.__file__).resolve() == ROOT/'bench/admission/report.py'
    turns, _ = report.cirrus()
    result = []
    for t in turns:
        for j in sorted({j for _,j in report.scored(t)}):
            a, b = t.live[j-1:j+1]
            assert a.due == b.start
            gap = b.start-a.start if b.words.startswith(a.words) else 0.
            result.append(Window(t.key, f'{t.key}-{j}', b.due-b.start, gap, 0., 0., 'tab', None))
    assert len(result) == 89
    return result


def posts(group):
    return [w for w in group if not w.early and w.expected and w.observed == w.expected]


def count(group, cost, lead, **kwargs):
    return len({w.turn for w in group if w.spare(cost(w), lead, **kwargs)>0})


def tally(group, cost):
    return ([count(group, cost, lead) for lead in LEADS],
            [count(group, cost, inf, fresh=0.)]+
            [count(group, cost, inf, branch=fee) for fee in (40.55,88.44)])


def measurements(group, values, audit):
    # Never use output or cost from a neighboring ASR text.
    get = lambda w: values[w.revision]
    matches = [w for w in group if not w.early and w.expected and w.observed in (None, w.expected)
               and audit.passed(get(w)) and get(w)['orders'][0] == w.expected]
    vetoes = [w for w in group if not w.early and w.expected and w.observed in (None, w.expected)
              and not get(w)['speaker'] and not get(w)['withdrawal']]
    full = lambda w: get(w)['elapsed']
    guards = lambda w: full(w)-get(w)['plan']
    for name, items, cost in (
            ('serial', matches, full),
            ('no-tail', matches, lambda w: guards(w)+get(w)['first']),
            ('guards-same', matches, guards),
            ('guards-oracle', vetoes, guards)):
        print(name, len({w.turn for w in items}), tally(items, cost))
        if name.startswith('guards'):
            by_key = {}
            for w in items:
                if w.spare(cost(w), inf) > 0:
                    required = cost(w)+UI-w.width
                    if w.turn not in by_key or required < by_key[w.turn][0]:
                        by_key[w.turn] = (required, w)
            for required,w in by_key.values():
                print('  ', w.revision, 'lead above', round(required,2),
                      'max', round(w.gap-max(SECOND,w.prior_vote),2),
                      'branch margin', round(w.spare(cost(w),inf,branch=40.55),2),
                      'veto ms', round(cost(w),2), 'ordinary', get(w)['orders'])


def main():
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and len(sys.argv) == 1):
        raise SystemExit('Use -I -B -S and no arguments')
    test = Window('clip','clip-2',250.,120.,20.,10.,'next','next')
    assert test.spare(200.,inf) == test.spare(200.,100.) == 0.
    assert test.spare(199.,inf) > 0 and test.spare(199.,inf,branch=21.) == 0.
    assert test.spare(190.,80.) < 0 and test.spare(120.,inf) == 80.
    for name, pin in PINS.items():
        path = FLOOR/name
        assert path.resolve(strict=True) == path
        assert sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest() == pin
    sys.path.insert(0,str(FLOOR))
    import audit
    folder = ROOT/'.local/engine-lab'/audit.TRIAL
    p = audit.load(folder, 'profile.json')
    clocks = audit.validate(p, audit.load(folder, 'summary.json'))
    assert len(clocks) == 91 and p['backend'] == 'vulkan'
    ledger = audit.probe.ledger
    values = {r['key']:r['ordinary'] for r in p['cases']}
    cost = median(v['elapsed']-v['plan'] for v in values.values())
    print('Leads', LEADS, 'UI', UI, 'second', SECOND, 'ordinary guard median', round(cost,3))
    print('Sensitivity at unlimited lead: free new checks, 40.55 branch, 88.44 branch')
    recorded, pairs = compass(ledger)
    for label, rows in (('Cirrus',cirrus()), ('Compass',recorded)):
        print(label)
        assert {w.revision for w in rows} == {
            win['name'] for c in clocks if (label=='Cirrus') == (c['group']=='Cirrus')
            for win in c['windows']}
        measurements(rows, values, audit)
    for label in ('whole','split'):
        selected = [w for w in pairs if w.turn.startswith(label+'-')]
        ok = posts(selected)
        adverse = [w for w in selected if w not in ok]
        for kind, group in (('correct',ok),('risk',adverse)):
            print('Adjacent votes',label,kind,'windows',len(group),'turns',len({w.turn for w in group}))
            for fee in (0.,cost):
                print('  fee',round(fee,3),tally(group,lambda w:fee))
    assert not {'desk_engine','desk_session','torch','numpy','transport'}.intersection(sys.modules)


if __name__ == '__main__':
    main()
