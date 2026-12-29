"""Optional sequential speech checks on every usable Compass publication."""
from hashlib import sha256
import json
from math import ceil
import os
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns as clock


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    import ceiling as c
finally:
    sys.path.pop(0)

SUPPORT = {
    'bench/effects/runtime.py':'8867918f6a55e4decfafb2361990f78a34c73ffd5e13d44c8fb82cc35cf16ad2',
    'bench/revision/startup_trace.py':'bfb35f398098ac4f4a3cab131f5b42f7f52af791f0127759f64e437ee8cde7b9',
}
INSTALLED = {
    'desk_engine':'0855df85f1e9ec0f8428681a1ce8e33618c30ecdebdddd80775a9bffb30900d1',
    'desk_intent':'fb056e8d9176bbc67037e1d90a043f36f767a20c3b5b8d24a551f7da2c9af3d0',
    'desk_ground':'ea7efa5d96f468265ef2f32060680c2d62636a69701c085f3488ae3335e2b8dd',
    'desk_access':'8e90a1b6478b942ddac343b558c9aff19a93a19176f2ffd12bed320d9acaf3dd',
    'desk_actions':'716f4c47231e2d225d9415f9750743002c848606395f789227b3f2267db9f9d3',
    'next_child':'0a7f620155d2aadd402e432d0249a3eb22e346bdd22c3363b8bc257e9b3b61f6',
}


def pin(path):
    assert path.resolve(strict=True) == path
    return sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()


def cases(rows):
    for r in rows:
        group = [(v['seq'],r['updates'][v['seq']-1][3]) for v in r['proposals']
                 if v['clean'] and not v['late']]
        yield r['mode'], r['key'], group


def emit(**data):
    print(json.dumps(data, allow_nan=False), flush=True)


def project(pairs, records):
    """Each service starts at its own publication. No queue, actor or binding."""
    for mode in ('whole','split'):
        selected = [p for p in pairs if p.mode == mode]
        for label, group in [('all',selected), ('exact',[p for p in selected if p.anchor]),
                             ('adjacent_exact',[p for p in selected if p.anchor and p.strict])]:
            for both in (False,True):
                counts = {}
                for passed in (False,True):
                    available = []
                    for p in group:
                        a,b = (records[mode,p.key,n] for n in (p.i,p.j))
                        if b['ns']/1e6 >= p.latest-c.UI or both and a['ns']/1e6 >= p.first:
                            continue
                        if passed and (b['speaker'] or b['withdrawal'] or
                                       both and (a['speaker'] or a['withdrawal'])):
                            continue
                        available.append(p)
                    counts['post_veto' if passed else 'timed'] = dict(
                        positive=sorted({p.key for p in available if p.kind in c.OPS}),
                        tabs=sorted({p.key for p in available if p.kind in c.TAB}),
                        controls=sorted({p.key for p in available if p.kind not in c.OPS}))
                yield dict(mode=mode, comparison=label, charge_both=both, **counts)


def dry(rows, pairs):
    jobs = list(cases(rows))
    assert len(jobs) == 80 and sum(len(g) for _,_,g in jobs) == 836
    for ms in (0,340):
        records = {(m,k,i):dict(ns=ms*1_000_000, speaker=False, withdrawal=False)
                   for m,k,g in jobs for i,_ in g}
        for row in project(pairs,records):
            assert row['timed'] == row['post_veto']
            if row['comparison'] == 'exact':
                group = [p for p in pairs if p.mode == row['mode'] and p.anchor and p.kind in c.OPS]
                assert set(row['timed']['positive']) == c.unique(group,ms,row['charge_both'])
        for value in records.values():
            value['withdrawal'] = True
        assert all(not any(r['post_veto'].values()) for r in project(pairs, records))
    assert not {'desk_engine','desk_session','torch','numpy','transport'}.intersection(sys.modules)
    emit(inputs=c.PINS, helper=pin(HERE/'ceiling.py'), script=pin(Path(__file__).resolve()),
         episodes=len(jobs), readings=836, workload=sha256(json.dumps(jobs).encode()).hexdigest())


class Terminal:
    """Keep the original prompt, grammar, bias and public API for each call."""
    def __init__(self, engine):
        self.engine = engine

    def ask(self, prompt, limit, **kw):
        answer = self.engine.ask(prompt, limit, **kw)
        assert answer in ('A','B') and limit == 1 and kw['grammar'] == 'root ::= "A" | "B"'
        return answer


def service(engine, checks, current, words):
    proxy = Terminal(engine)
    start = clock()
    speaker = checks.attribution_conflict(proxy, words, current)
    middle = clock()
    first = engine.usage
    # Measure withdrawal even when attribution already vetoed.
    withdrawal = checks.withdrawal_conflict(proxy, words, current)
    end = clock()
    assert type(speaker) is type(withdrawal) is bool
    assert engine._changed == {2} and engine._used == {5} and not engine._screen
    assert not engine._uncertain and engine.proc is engine._baseline
    counts = [[u[k] for k in ('prompt_n','cache_n','predicted_n')] for u in (first,engine.usage)]
    assert all(type(v) is int and v >= 0 for t in counts for v in t)
    assert all(t[-1] == 1 for t in counts)
    return dict(ns=end-start, speaker_ns=middle-start, speaker=speaker,
                withdrawal=withdrawal, usage=counts)


def live(rows, pairs, smoke):
    root = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
    assert Path(sys.executable).resolve(strict=True) == root/'.local/py/python.exe'
    for name,expected in INSTALLED.items():
        assert pin(root/'src'/(name+'.py')) == expected, name
    sys.path.insert(0, str(c.ROOT/'bench/effects'))
    try:
        import runtime
    finally:
        sys.path.pop(0)
    assert Path(runtime.__file__).resolve() == c.ROOT/'bench/effects/runtime.py'
    records = {}
    with runtime.worker(installed=True) as (engine, current):
        import desk_intent as api
        assert Path(api.__file__).resolve() == root/'src/desk_intent.py'
        for mode,key,group in cases(rows[:2] if smoke else rows):
            results = {}
            for i,words in group:
                current()
                results[i] = records[mode,key,i] = service(engine,api,current,words)
            before = clock()
            engine.forget()
            after = clock()
            assert not (engine._used or engine._changed or engine._screen or engine._uncertain)
            assert engine._reserved == engine._static and engine._socket is None
            assert not engine._reader or not engine._reader.is_alive()
            current()
            emit(mode=mode, key=key, readings=results, reset_ns=after-before)
    if not smoke:
        assert len(records) == 836
        for row in project(pairs, records):
            emit(**row)
    times = sorted(v['ns']/1e6 for v in records.values())
    emit(complete=True, smoke=smoke, readings=len(times), minimum_ms=min(times),
         median_ms=median(times), p95_ms=times[ceil(.95*len(times))-1])


if __name__ == '__main__':
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
            and sys.argv[1:] in (['--check'], ['--live'], ['--live','--smoke'])):
        raise SystemExit('Use -I -B -X utf8 with --check or --live [--smoke]')
    for name,pin_value in SUPPORT.items():
        assert pin(c.ROOT/name) == pin_value
    rows,gold = c.inputs()
    pairs = [p for r in rows for p in c.pairs(r,gold[r['key']])]
    dry(rows,pairs)
    if '--live' in sys.argv:
        live(rows,pairs,'--smoke' in sys.argv)
