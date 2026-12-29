"""Cold E4B policy cache ABBA. No audio, observation or action imports."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
from time import perf_counter_ns as tick
from types import SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'engine'),str(HERE.parent/'residency')]
from study import BASE, PINS, ROOT, SCHEDULE, SIGNED, candidate, digest, pin, recipes, signed
from measure import episode, ms, profile, reset


def write(path, obj):
    with path.open('x',encoding='utf8',newline='\n') as f:
        json.dump(obj,f,allow_nan=False,indent=2)
        f.write('\n')


def exercise(e, monitor, api, tasks, refs, start, verbose):
    rec = e.record
    rec.update(load=ms(start),static=e._static.copy())
    assert len(e._checks)==12 and e._checks[5]==api.WITHDRAWAL
    rec['prime'] = reset(e,api,0,initial=True)
    rec['ready'] = ms(start)
    assert [s['n_ctx'] for s in e._post('GET','/slots')]==[4096]*15
    assert e._post('GET','/health')['status']=='ok'
    if verbose:
        print(rec['arm'],'load',rec['load'],'prime',rec['prime']['ms'],'ready',rec['ready'],flush=True)
    for i,task in enumerate(tasks):
        monitor.phase = task['key']
        row = episode(e,api,task,refs[i] if i<len(refs) else None)
        rec['cases'].append(row)
        if verbose:
            print(rec['arm'],row['key'],'active',row['active'],'reset',row['reset'],
                  'slots',row['slots'],'legacy changed',row['legacy_drift'],flush=True)
    assert {s for row in rec['cases'] for s in row['slots']}==set(range(15))
    assert sum(len(row['signatures']) for row in rec['cases'])==69
    assert [row['cancel'] for row in rec['cases'] if 'cancel' in row]==['sent','first']
    # Even an empty retirement must probe the normal public health pair.
    rec['idle'] = reset(e,api,len(rec['rows']))
    assert e._post('GET','/health')['status']=='ok'
    streams = [r for r in rec['rows'] if r['kind']=='stream']
    assert all(a['ns']['drained']<=b['ns']['reader'] for a,b in zip(streams,streams[1:]))
    assert len([r for r in streams if 'answer' in r])==66
    assert len([r for r in streams if r.get('interrupted')])==2


def compare(a,b):
    """All control runs must also agree with each other."""
    assert a['complete'] and b['complete'] and a['static']==b['static']
    differences = []
    for x,y in zip(a['cases'],b['cases'],strict=True):
        assert x['key']==y['key']
        changes = [i for i,(l,r) in enumerate(zip(x['signatures'],y['signatures'],strict=True)) if l!=r]
        same_reset = x['reset_hash']==y['reset_hash'] and x['reset_slots']==y['reset_slots']
        numbers = ('active','reset','cycle','before_reset','prompted','cached')
        numbers += ('return_ms','drain_ms','cancel_ms') if 'cancel' in x else ('first',)
        differences.append(dict(key=x['key'],changed=changes,reset_same=same_reset,
                                **{k:round(y[k]-x[k],3) for k in numbers}))
    old, new = totals(a),totals(b)
    same = all(not d['changed'] and d['reset_same'] for d in differences)
    return dict(same=same,delta={k:round(new[k]-old[k],3) for k in old},cases=differences)


def totals(record):
    first, second = record['cases'][:2]
    ready = record['ready']
    cycles = sum(r['cycle'] for r in record['cases'])
    # These sums deliberately exclude the diagnostic health and capacity probes.
    return dict(load=record['load'],prime=record['prime']['ms'],ready=ready,
                first_token=ready+first['first'],first_checked=ready+first['before_reset'],
                through_read=ready+first['cycle']+second['before_reset'],
                cycles=cycles,cycles_plus_prime=cycles+record['prime']['ms'],
                overall=ready+cycles,idle=record['idle']['ms'])


def report(records):
    assert ''.join(r['arm'] for r in records)=='ABBA'
    pairs = [compare(records[i],records[j]) for i,j in ((0,1),(3,2))]
    repeats = [compare(records[i],records[j]) for i,j in ((0,3),(1,2))]
    arms = []
    for record in records:
        samples = record['memory']['timeline']
        arms.append(dict(arm=record['arm'],totals=totals(record),
                         legacy_drift={r['key']:r['legacy_drift'] for r in record['cases'] if r['legacy_drift']},
                         min_commit_mib=min(r['headroom'] for r in samples),
                         min_ram_mib=min(r['available'] for r in samples),
                         peak_private_mib=max(r['peak_commit'] for r in samples)))
    return dict(base=BASE,schedule=SCHEDULE,legacy=SIGNED,arms=arms,B_minus_A=pairs,repeats=repeats,
                parity=all(p['same'] for p in pairs+repeats),
                legacy_match=all(not r['legacy_drift'] for r in arms))


def live(t,api,tasks,refs,change,delta):
    assert t.digest(t.APP)==t.EXPECTED
    for i,sha in enumerate(t.WEIGHTS,1):
        assert t.digest(t.MODEL/f'gemma-4-E4B_q4_0-it-{i:05d}-of-00004.gguf')==sha
    assert t.LAB==ROOT/'.local/engine-lab' and t.LAB.resolve(strict=True)==t.LAB
    home = Path(tempfile.mkdtemp(dir=t.LAB,prefix='demand-prime-'))
    assert home.resolve(strict=True)==home
    print(home,flush=True)
    records, hashes = [], {}
    scripts = {p.name:t.digest(p) for p in [*HERE.glob('*.py'), HERE/'protocol.md']}
    for i,arm in enumerate('ABBA'):
        directory = home/f'{i}-{arm}'
        directory.mkdir()
        restore = change if arm=='B' else t.engine.Engine._restore
        rec = dict(arm=arm,base=BASE,sources=PINS,scripts=scripts,schedule=SCHEDULE,
                   patch=sha256(delta.encode()).hexdigest(),app=t.EXPECTED,weights=t.WEIGHTS,
                   rows=[],watch={},cases=[],complete=False)
        path = directory/'profile.json'
        try:
            with patch.object(t,'Profile',profile(t,api,restore)):
                start = tick()
                with t.worker(rec,directory) as (e,monitor):
                    exercise(e,monitor,api,tasks,refs,start,True)
                    t.lightweight()
            assert rec['memory']['exit'] is not None and not rec['memory']['error']
            assert rec['watch']['cpu_ms']>0
            rec['complete'] = True
        finally:
            write(path,rec)
        hashes[directory.name] = t.digest(path)
        records.append(rec)
    for name in PINS:
        pin(name)
    assert all(t.digest(HERE/k)==v for k,v in scripts.items())
    result = report(records)
    result['profiles'] = hashes
    write(home/'summary.json',result)
    print('summary',t.digest(home/'summary.json'),'parity',result['parity'],
          'legacy',result['legacy_match'],flush=True)
    for section in result['B_minus_A']:
        print('B-A',section['delta'],flush=True)
    if not result['parity'] or not result['legacy_match']:
        raise SystemExit(2)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--live',action='store_true')
    p.add_argument('--diff',action='store_true')
    args = p.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
            and Path(sys.executable).resolve()==ROOT/'.local/py/python.exe'):
        raise SystemExit('Use the private development interpreter with -I -B -X utf8')
    for name in PINS:
        pin(name)
    import workload as w
    assert Path(w.__file__).resolve()==ROOT/'bench/residency/workload.py'
    assert not {'desk_actions','desk_intent','desk_session'} & sys.modules.keys()
    with patch.dict(sys.modules,{'desk_actions':SimpleNamespace(Order=w.Order)}):
        import desk_intent as api
        import transport as t
        assert Path(api.__file__).resolve()==ROOT/'src/desk_intent.py'
        assert Path(t.__file__).resolve()==ROOT/'bench/engine/transport.py'
        assert t.APP==t.engine.SERVER and t.engine.CONTEXT==4096 and t.engine.CHECK_BUDGET==6144
        t.lightweight()
        change,delta = candidate(t.engine)
        assert sha256(delta.encode()).hexdigest()=='3099a4daf7c5daea57e4dc8780cb3acb345f592ecf8b6c0f0495edd52cb9e2da'
        if args.diff:
            print(delta)
        tasks,refs = recipes(t,api,w), signed(t)
        print('candidate',sha256(delta.encode()).hexdigest(),flush=True)
        if args.check:
            from inert import checks
            checks(t,api,tasks,refs,change,exercise,report)
            t.lightweight()
        else:
            with t.owner():
                live(t,api,tasks,refs,change,delta)


if __name__=='__main__':
    main()
