"""Synthetic speech on Resident wake. No UI, provider, microphone or actuator."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread
from time import perf_counter, perf_counter_ns
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
BENCH, ROOT = HERE.parent, HERE.parents[1]
BASE = '401367e83cc86b1a3aa1eb685da1718d1b7e8b26'
KEYS = ('b2101','b2112')
sys.path[:0] = [str(BENCH/'hypotheses'),str(BENCH/'revision'),str(HERE)]
import pair31
import startup_trace as obs
from wake_guard import initial, Watch


def stamp(base):
    assert Path(sys.executable).resolve()==obs.APP/'.local/py/python.exe'
    paths = ['src/'+n+'.py' for n in ('next_giga','next_audio','next_child','next_relevance',
        'desk_resident','desk_encoder','desk_engine','desk_intent','desk_session','desk_access',
        'desk_actions','desk_ground')]
    paths += ['bench/hypotheses/pair31.py','bench/demand_prime/wake_guard.py']
    pins = {}
    for key in paths:
        path = (obs.APP if key.startswith('src/') else ROOT)/key
        assert path.resolve(strict=True)==path
        now = path.read_bytes().replace(b'\r\n',b'\n')
        original = subprocess.check_output(['git','--no-lazy-fetch','cat-file','blob',base+':'+key],cwd=ROOT)
        assert now == original.replace(b'\r\n',b'\n'), key
        pins[key] = sha256(now).hexdigest()
    return pins


def off(pool,watch):
    pool.request(False)
    watch.wait(pool.ready,90)
    assert pool.engine is None and not pool.available() and pool.worker.proc.poll() is None
    assert pool.clean.is_set() and pool.retrieval is not None
    while not pool.status.empty():
        assert pool.status.get_nowait()[0] in ('asr','off','ready')


def exercise(h,api,access,pool,watch,clip,wave,key,arm):
    log = h.Journal()
    window = access.Window(0,0,'chrome.exe','Chrome_WidgetWin_1')
    s = h.measured(api.Session,log)(window,pool.worker,lambda:pool.need(s.done.is_set),report=log.report)
    s.scene = access.Scene(window,'',(),api.clock())
    s.flushed = h.Flush()
    frames = len(wave)//h.FRAME
    with patch.object(pool.worker,'exchange',log.observe(pool.worker.exchange,frames)):
        log.start = perf_counter_ns()
        pool.request(True,waking=arm=='B')
        try:
            for fn in (s._listen,s._infer):
                t = Thread(target=s._safe,args=(fn,),name=fn.__name__)
                t.start()
                s.threads.append(t)
            release,timeout = h.deliver(s,wave,log)
            end = log.ms()
        finally:
            s.cancel()
            s.join()
    watch.check()
    assert not timeout and not log.faults and s.flushed.is_set()
    assert not s.sent and not s.count and s.jobs.empty()
    assert log.decoded.hexdigest()==clip['sha256']
    assert len(log.audio)==frames and s.captured_samples==s._decoded_samples==len(wave)//2
    assert len(log.lag)==frames and min(log.lag)>=0
    peak = max(a['age_ms'] for a in log.audio)
    assert peak<=850
    speech,proposals = log.publications()
    value = s.speech
    assert value.sealed and value.epoch==s.epoch and not value.lost_guard
    assert s.draft and s.draft.complete and s.draft.source.same_input(value)
    ops = [o.op for o in s.draft.orders]
    active = any(op not in ('wait','stop') for r in proposals for op in r['ops'])
    wire = [{k:v for k,v in x.items() if k not in ('start','ms')} for x in log.wire]
    digest = lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
    row = dict(key=key,arm=arm,frames=frames,pcm=clip['sha256'],age=peak,release=release,
               end=end,lag=max(log.lag),wire=digest(wire),speech=digest([r['value'] for r in speech]),
               proposals=len(proposals),active=active,ops=ops,after_speech=end-clip['duration_ms'])
    s.discard()
    assert pool.available() and pool.engine.backend=='vulkan'
    from desk_engine import SERVER
    assert pool.engine._files[0]==SERVER
    pool.erase()
    watch.wait(pool.clean,15)
    assert pool.available() and not pool.engine._changed and not pool.engine._used
    row['through_erase'] = log.ms()
    return row


def serve(h,waves,info,home):
    import desk_resident as runtime
    import onnxruntime
    onnxruntime.disable_telemetry_events()
    import desk_session as api
    import desk_access as access
    import desk_engine
    import desk_keys
    import next_audio
    from next_child import keep_child_local

    assert not h.BLOCK.intersection(sys.modules)
    assert next_audio.FRAME_SAMPLES==640 and next_audio.MAX_AGE==.85
    assert all(Path(m.__file__).resolve()==obs.APP/'src'/(n+'.py') for n,m in list(sys.modules.items())
               if n.startswith(('desk_', 'next_')) and getattr(m,'__file__',None))
    assert desk_engine.keep_child_local is keep_child_local
    server = desk_engine.SERVER
    assert server.resolve(strict=True)==obs.APP/'.local/desk-engine/signed/llama-app.exe'
    assert h.digest(server)=='4ba77989e44a6d80b0730e4b2a9289013f5a3d34959afb3f3cddc2e2a8624d7f'
    initial(obs)
    obs.check_idle()
    assert obs.descendants_clear()
    rows = []
    with (home/'trace.jsonl').open('x',encoding='utf8') as journal:
        trace = obs.Trace(journal)
        watch = Watch(obs,trace)
        sample = Thread(target=trace.sample)
        monitor = Thread(target=watch.supervise)
        sample.start()
        monitor.start()
        try:
            with ExitStack() as stack:
                for name in ('begin','_observe','_decide','_watch','_prepare','_rank','_dispatch','_apply'):
                    stack.enter_context(patch.object(api.Session,name,h.reject))
                for name in ('execute','Access','ground'):
                    stack.enter_context(patch.object(api,name,h.reject))
                stack.enter_context(patch.object(desk_keys,'Input',h.reject))
                stack.enter_context(patch.object(access.Window,'valid',h.reject))
                trace.install(stack,runtime)
                pool = watch.pool = runtime.Resident()
                stack.callback(pool.close)
                off(pool,watch)
                worker, retrieval = pool.worker,pool.retrieval
                for key in KEYS:
                    for arm in 'ABBA':
                        watch.deadline = perf_counter()+75
                        trace.log('clip',key=key,arm=arm)
                        row = exercise(h,api,access,pool,watch,info[key],waves[key],key,arm)
                        assert Path(obs.psutil.Process(pool.engine.proc.pid).exe()).resolve()==server
                        proc = pool.engine.proc
                        rows.append(row)
                        off(pool,watch)
                        assert pool.worker is worker and pool.retrieval is retrieval
                        assert proc.poll() is not None and len(trace.children)==1+len(rows)
                        h.write(home/f'{len(rows)}.json',row)
                        print(key,arm,row['ops'],round(row['end'],1),round(row['age'],2),flush=True)
        finally:
            trace.stop.set()
            monitor.join()
            sample.join()
            clear = obs.descendants_clear()
            codes = [obs.status(p) for name,p in trace.children]
            trace.log('closed',codes=codes,clear=clear,minimum=watch.bounds,
                      samples=trace.samples,external=trace.external,error=trace.error,guard=watch.failure)
            assert clear and None not in codes and trace.samples
            watch.check()
    assert len(rows)==8 and not h.BLOCK.intersection(sys.modules)
    obs.check_idle()
    return rows


def main(args):
    base = BASE
    installed = obs.APP==obs.INSTALLED
    if installed:
        assert len(args)==5 and args[1]=='--installed'
        inventory,pin,base = args[2:]
        inventory = Path(inventory).resolve(strict=True)
        assert inventory.name=='installed.json' and inventory.parent.parent==ROOT/'.local/delivery'
        assert inventory.parent.name.startswith('release-')
        assert len(pin)==64 and len(base)==40 and all(c in '0123456789abcdef' for c in pin+base)
        args = args[:1]
    else:
        assert obs.APP==ROOT
    assert args in (['--check'],['--live'])
    pins = stamp(base)
    _,h,_ = pair31.harness()
    sys.addaudithook(h.offline)
    c,suite,info = h.ref.archive()
    assert [h.ref.reference(k,suite) for k in KEYS]==[('independent',['next']),('negative',[])]
    if installed:
        assert obs.APP==c.APP and h.digest(inventory)==pin
        identity = c.inventory(inventory,pin,True)
        assert identity['version']=='0.2.32'
        pins['installed'] = pin
    print(base,h.digest(Path(__file__)),[info[k]['duration_ms'] for k in KEYS],flush=True)
    if args==['--check']:
        return
    with obs.exclusive():
        initial(obs)
        home = Path(tempfile.mkdtemp(prefix='wake-pcm-',dir=ROOT/'.local'))
        print(home,flush=True)
        waves = h.ref.render(c,suite,info)
        rows = serve(h,waves,info,home)
        deltas = [rows[j]['end']-rows[i]['end'] for i,j in ((0,1),(3,2),(4,5),(7,6))]
        same = all(len({r[k] for r in block})==1 for block in (rows[:4],rows[4:])
                   for k in ('wire','speech','pcm'))
        correct = all(r['ops']==['next'] for r in rows[:4]) and not any(r['active'] for r in rows[4:])
        if installed:
            assert c.inventory(inventory,pin,False)['version']==identity['version']
        result = dict(base=base,pins=pins,deltas=deltas,same=same,correct=correct,rows=rows,
                      trace=h.digest(home/'trace.jsonl'),script=h.digest(Path(__file__)))
        h.write(home/'summary.json',result)
        print(deltas,same,correct,h.digest(home/'summary.json'))
        if not (same and correct and max(deltas[:2])<0):
            raise SystemExit(2)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode and __debug__
    main(sys.argv[1:])
