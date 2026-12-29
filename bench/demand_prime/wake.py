"""First reading after a real resident wake. No UI, gesture, audio or actuator."""
import argparse
import ast
from collections import namedtuple
from functools import cache
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter as clock, perf_counter_ns as tick
from types import SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'engine'),str(HERE.parent/'revision')]
from study import PINS, ROOT, pin, digest, signed
from measure import profile, ms
from wake_guard import BLOCKED, initial, offline, standby

REVISION = '8cd1a297cf2d47a2c77e05db04704bf486847b13'
BASELINE = ROOT/'.local/engine-lab/demand-prime-o40qfyl7'
SUMMARY = 'f0553f943606c21cabc25c59af6711672bcddc4709ca046bd1bdfac9e0b50319'
TRACE = 'bfb35f398098ac4f4a3cab131f5b42f7f52af791f0127759f64e437ee8cde7b9'
SLOTS = [0,8,10,13,14,6,9,1]
Order = namedtuple('Order','op arg',defaults=[''])


def sources():
    result = {}
    for name in ('desk_engine','desk_resident','desk_intent','next_child','next_relevance','next_giga'):
        source = 'src/'+name+'.py'
        path = ROOT/source
        assert path.resolve(strict=True)==path
        frozen = subprocess.run(['git','--no-replace-objects','cat-file','blob',REVISION+':'+source],
            cwd=ROOT,check=True,stdout=subprocess.PIPE,stdin=subprocess.DEVNULL,timeout=10,
            env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_ALLOW_PROTOCOL='',GIT_TERMINAL_PROMPT='0'))
        data = path.read_bytes().replace(b'\r\n',b'\n')
        assert frozen.stdout.replace(b'\r\n',b'\n')==data, source
        result[name] = sha256(data).hexdigest()
    for k in PINS:
        if k.startswith('bench/engine/') or k in ('src/desk_intent.py','src/next_child.py'):
            pin(k)
    trace = ROOT/'bench/revision/startup_trace.py'
    assert sha256(trace.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==TRACE
    return result


def assets(t,live):
    p = ROOT/'packaging/weights.json'
    assert t.digest(p)=='b14aa2981e6c7b830f47564e6b1baae34f06a9071c267adb1054528470a4e52f'
    weights = {ROOT/'.local'/k:v for k,v in json.loads(p.read_bytes()).items()}
    assert len(weights)==9
    weights[t.APP] = t.EXPECTED
    for i,sha in enumerate(t.WEIGHTS,1):
        weights[t.MODEL/f'gemma-4-E4B_q4_0-it-{i:05d}-of-00004.gguf'] = sha
    if live:
        for path,sha in weights.items():
            assert t.digest(path)==sha,path.name
    return {p.relative_to(ROOT).as_posix():s for p,s in weights.items()}


def reference(t):
    path = BASELINE/'summary.json'
    assert t.digest(path)==SUMMARY
    summary = json.loads(path.read_bytes())
    assert summary['parity'] and summary['legacy_match']
    path = BASELINE/'0-A/profile.json'
    assert t.digest(path)==summary['profiles']['0-A']
    control = json.loads(path.read_bytes())
    rows = [r for r in control['rows'] if r['kind']=='stream' and r['group']=='1-read']
    assert [r['slot'] for r in rows]==SLOTS
    assert [(r['legacy_request'],r['legacy_answer']) for r in rows]==signed(t)[1]
    return rows, {int(k):v for k,v in control['static'].items()}


@cache
def question():
    data = ast.literal_eval(ast.parse(pin('bench/engine/reading_cases.py')).body[0].value)
    tag,words,title,line,_ = data[0]
    assert tag=='direct' and words.endswith('?') and not set(words).intersection('"«»„“”')
    return words,title,line


def reading(e,api,current):
    """Same first reading as slot_pool.trial, now with actual policy return values."""
    words,title,line = question()
    e.group = '1-read'
    e.phase = 'plan'
    plan = api.plan(e,words,current=current,context=api.BROWSER,location='none')
    decisions = []
    for phase,fn,more in [('passive',api.passive_request,()),('evidence',api.requests_evidence,()),
                          ('research',api.research_scope,()),('byline',api.source_permits,(title,)),
                          ('line',api.line_permits,(title,line)),('inquiry',api.inquiry_conflict,())]:
        e.phase = phase
        decisions.append(fn(e,words,*more,current))
    assert current()
    return digest(([o.op for o in plan],decisions))


def mismatches(sent,control):
    keys = ('phase','input','logical','target','body','slot','terminal','raw','answer')
    assert len(sent)==len(control)==8
    changed = []
    for i,(r,c) in enumerate(zip(sent,control,strict=True)):
        assert r['terminal']==r['slot']
        assert sum(r['reserve'].values())<=6144
        bad = [k for k in keys if r[k]!=c[k]]
        if {int(k):v for k,v in r['reserve'].items()}!={int(k):v for k,v in c['reserve'].items()}:
            bad.append('reserve')
        if bad:
            changed.append(dict(i=i,fields=bad))
    return changed


def observed(t,api,record):
    # Keep the actual Engine initializer, incoming Resident flags, retry
    # policy, real prime and real _restore. Profile only observes the HTTP path.
    class Observed(profile(t,api,t.engine.Engine._restore)):
        def __init__(self,*args,**kw):
            self.record,self.phase,self.group,self.gate = record,'launch',None,None
            start = tick()
            t.engine.Engine.__init__(self,*args,**kw)
            record['launch'] = ms(start)

        def prime(self,prefix,**kw):
            initial = self._baseline is None
            self.phase = 'prime' if initial else 'reset'
            start = tick()
            super().prime(prefix,**kw)
            record[self.phase] = ms(start)
            if initial:
                record['waking'] = kw.get('waking',False)
            else:
                assert not kw.get('waking',False)
    return Observed


def healthy(pool,worker,retrieval):
    assert worker is pool.worker and retrieval is pool.retrieval
    assert worker.desktop and not worker.stopping and worker.proc.poll() is None
    assert worker._monitor.is_alive() and worker.owner is None and worker._deadline is None
    assert pool.clean.is_set() and not pool.pending_erase and pool.thread.is_alive()


def off(guard):
    pool = guard.pool
    pool.request(False)
    guard.wait(pool.ready,90)
    assert pool.status.get_nowait()==('off','') and pool.status.empty()
    assert pool.engine is None and not pool.available()


def one(guard,runtime,t,api,record,worker,retrieval,control,reserve):
    pool = guard.pool
    arm = record['arm']
    rows = record['rows']
    guard.deadline = clock()+120
    healthy(pool,worker,retrieval)
    assert pool.engine is None and pool.status.empty()
    guard.trace.log('request',arm=arm)
    with patch.object(runtime,'Engine',observed(t,api,record)):
        start = tick()
        if arm=='B':
            pool.request(True,waking=True)
        else:
            pool.request(True)
        guard.wait(pool.ready,90)
        e,screens = pool.need(guard.failed.is_set)
        ready = tick()
        assert screens is retrieval and e is pool.engine and e.backend=='vulkan'
        assert pool.status.get_nowait()==('ready','VULKAN') and pool.status.empty()
        assert e.proc is guard.trace.children[-1][1] and record['waking']==(arm=='B')
        healthy(pool,worker,retrieval)
        assert any(r.get('path')=='/v1/models' for r in rows)
        assert e._static==reserve==e._reserved
        writes = [r for r in rows if r.get('path')=='/completion']
        assert [r['slot'] for r in writes]==([0,*range(2,15)] if arm=='A' else [0,2,5])
        assert all(r['ok'] for r in writes)
        guard.trace.log('ready',arm=arm)
        with t.watch(e,record['watch']):
            before = tick()
            record['checks'] = reading(e,api,lambda: not guard.failed.is_set() and not pool.quit.is_set())
            complete = tick()
            guard.trace.log('checks',arm=arm)
            sent = [r for r in rows if r['kind']=='stream']
            assert all(r['ns']['verified']<=r['ns']['send'] for r in sent)
            e.phase = 'reset'
            erase_start = tick()
            pool.erase()
            guard.wait(pool.clean,40)
            clean = tick()
            assert pool.engine is e and pool.available() and pool.status.empty()
            assert not e._uncertain and not (e._changed or e._used or e._screen or e._demand)
            assert e._baseline is e.proc and e._reserved==reserve
            assert e._socket is None and not e._reader.is_alive()
            resets = [r for r in rows if r['phase']=='reset' and r.get('path')=='/completion']
            touched = {r['slot'] for r in sent}
            assert [r['slot'] for r in resets]==[k for k in (1,0,*range(2,15)) if k in touched]
            assert all(r['ok'] for r in resets)
            assert all(x['ns']['drained']<=y['ns']['reader'] for x,y in zip(sent,sent[1:]))
            assert max(r['ns']['drained'] for r in sent)<=resets[0]['ns']['start']
            assert [r['n_ctx'] for r in e._post('GET','/slots')]==[4096]*15
            assert e._post('GET','/health')['status']=='ok'
        assert record['watch']['samples'] and not record['watch']['unexpected']
        assert any(record['watch']['engines'].values())
        stop = tick()
        off(guard)
        closed = tick()
        assert e.proc.poll() is not None and e._closed.is_set() and e._job is None
        healthy(pool,worker,retrieval)
        guard.trace.log('off',arm=arm)
    record.update(ready=ms(start,ready),setup=ms(ready,before),
                  first=ms(start,sent[0]['ns']['got_first']),active=ms(before,complete),
                  checked=ms(start,complete),erase=ms(erase_start,clean),through_erase=ms(start,clean),
                  off=ms(stop,closed),code=e.proc.returncode,restores=[r['body'] for r in resets],
                  fresh=sum(r['usage']['prompt_n'] for r in sent),
                  cache=sum(r['usage']['cache_n'] for r in sent),changed=mismatches(sent,control))
    print(arm,{k:record[k] for k in ('ready','active','checked','erase','off','changed')},flush=True)


def summary(records):
    assert ''.join(r['arm'] for r in records)=='ABBA'
    metrics = ('launch','prime','ready','setup','first','active','checked','erase','through_erase','off',
               'fresh','cache')
    parity = all(not r['changed'] and r['checks']==records[0]['checks'] and
                 r['restores']==records[0]['restores'] for r in records)
    differences = [{k:round(records[b][k]-records[a][k],3) for k in metrics}
                   for a,b in ((0,1),(3,2))]
    return dict(parity=parity,B_minus_A=differences)


def write(path,data):
    with path.open('x',encoding='utf8',newline='\n') as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write('\n')


def live(obs,t,api,metadata,control,reserve):
    import desk_resident as runtime
    import onnxruntime
    onnxruntime.disable_telemetry_events()
    assert runtime.Engine is t.engine.Engine
    assert all(Path(sys.modules[n].__file__).resolve()==ROOT/'src'/(n+'.py') for n in metadata['sources'])
    home = Path(tempfile.mkdtemp(dir=t.LAB,prefix='wake-read-'))
    assert home.resolve(strict=True)==home
    print(home,flush=True)
    records = []
    try:
        with standby(obs,t,runtime,home) as guard:
            pool = guard.pool
            pool.request(False)
            guard.wait(pool.ready,90)
            assert pool.status.get_nowait()==('asr','') and pool.status.get_nowait()==('off','')
            assert not pool.available() and pool.engine is None and pool.status.empty()
            worker,retrieval = pool.worker,pool.retrieval
            assert worker.proc is guard.trace.children[0][1] and retrieval is not None
            for arm in 'ABBA':
                record = dict(arm=arm,rows=[],watch={})
                records.append(record)
                one(guard,runtime,t,api,record,worker,retrieval,control,reserve)
        assert worker.proc.poll() is not None and not worker._monitor.is_alive() and worker.job is None
    finally:
        write(home/'profiles.json',dict(metadata=metadata,records=records))
    timeline = list(map(json.loads,(home/'resources.jsonl').read_bytes().splitlines()))
    assert timeline[-1]['event']=='closed'
    assert min(min(r['available'],r['headroom']) for r in timeline)>480
    assert sources()==metadata['sources']
    result = summary(records)
    result.update(resources=timeline[-1],profiles=t.digest(home/'profiles.json'),
                  trace=t.digest(home/'resources.jsonl'),revision=REVISION,
                  peak_private_mib=max(sum(p['private'] for p in r['usage'].values())
                                       for r in timeline if r['event']=='memory'))
    write(home/'summary.json',result)
    print(result,'summary',t.digest(home/'summary.json'),flush=True)
    if not result['parity']:
        raise SystemExit(2)


def dry(t,api,control,reserve):
    from inert import simulated
    from wake_guard import Watch
    from threading import Event, Lock
    # No Windows APIs or processes. Make sure a low reserve interrupts
    # the owner and only the still-active helper is asked to stop.
    calls = []
    alive = SimpleNamespace(poll=lambda:None,terminate=lambda:calls.append('active'))
    gone = SimpleNamespace(poll=lambda:1,terminate=lambda:calls.append('exited'))
    memory = SimpleNamespace(memory=lambda:dict(available=9500,headroom=480))
    trace = SimpleNamespace(lock=Lock(),stop=Event(),children=[('old',gone),('test',alive)])
    guard = Watch(memory,trace)
    guard.pool = SimpleNamespace(interrupt=lambda:calls.append('quit'))
    guard.supervise()
    assert guard.failed.is_set() and guard.failure=='MemoryError' and calls==['quit','active']
    for k in ('available','headroom'):
        sizes = dict(available=9201,headroom=8501)
        fake = SimpleNamespace(memory=lambda:sizes)
        initial(fake)
        sizes[k]-=1
        try:
            initial(fake)
            raise AssertionError('Starting margin ignored')
        except RuntimeError:
            pass
    class Fixture(simulated(t,api,t.engine.Engine._restore)):
        def ask(self,*args,**kwargs):
            result = super().ask(*args,**kwargs)
            return '["Wait"]' if self.phase=='plan' else result
    with patch.object(t.engine,'SimpleQueue',t.Mailbox):
        for wake in (False,True):
            rec = dict(rows=[])
            with Fixture(rec) as e:
                e._static = reserve.copy()
                e.prime(api.PRIME,waking=wake)
                assert [r['slot'] for r in rec['rows'] if 'slot' in r]==([0,2,5] if wake else [0,*range(2,15)])
                reading(e,api,lambda: True)
                e.forget()
                rows = [r for r in rec['rows'] if r['kind']=='stream']
                assert [r['slot'] for r in rows]==SLOTS
                bad = mismatches(rows,control)
                assert bad and all(set(x['fields'])<={'answer','raw'} for x in bad)
                assert not e._reader.is_alive() and not e._changed and not e._used
    print('Inert wake paths reproduced all eight archived request bodies and reservations. Guards passed.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--live',action='store_true')
    args = p.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
            and Path(sys.executable).resolve()==ROOT/'.local/py/python.exe'
            and all(Path(s).resolve().is_relative_to(ROOT) for s in sys.path)):
        raise SystemExit('Use the private development interpreter with -I -B -X utf8')
    source = sources()
    sys.addaudithook(offline)
    assert not BLOCKED.intersection(sys.modules)
    with patch.dict(sys.modules,{'desk_actions':SimpleNamespace(Order=Order)}):
        import desk_intent as api
        import transport as t
        assert t.APP==t.engine.SERVER and t.LAB==ROOT/'.local/engine-lab'
        assert Path(t.__file__).resolve()==ROOT/'bench/engine/transport.py'
        t.lightweight()
        control,reserve = reference(t)
        question()
        if args.check:
            assets(t,False)
            dry(t,api,control,reserve)
            t.lightweight()
            return
        import startup_trace as obs
        assert obs.APP==obs.ROOT==ROOT
        with obs.exclusive():
            initial(obs)
            meta = dict(revision=REVISION,sources=source,assets=assets(t,True),baseline=SUMMARY,
                        scripts={p.name:t.digest(p) for p in [*HERE.glob('*.py'), HERE/'wake.md']})
            live(obs,t,api,meta,control,reserve)


if __name__=='__main__':
    main()
