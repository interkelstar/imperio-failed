"""Synthetic CPU scheduling comparison, no session, UI or microphone.

Only the original production decoder, CPU planner and the disclosed waveforms.
Continuous planner calls across each arm impose competition throughout decode,
including pauses. Serve streams to saturation, preserving 40 ms packet size.
The duration in excess of a 160 ms chunk is NOT an observed ingress failure.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from threading import Event
from time import perf_counter as clock
from unittest.mock import patch

import next_giga as giga


ROOT = Path(__file__).resolve().parents[2]
assert sys.flags.isolated and sys.flags.dont_write_bytecode
assert Path(sys.executable).resolve()==ROOT/'.local/py/python.exe'
assert Path(giga.__file__).resolve()==ROOT/'src/next_giga.py'


def child(count):
    # Keep model conversion, warm-up, transport and reset unchanged.
    original = giga.load
    def load():
        model=original()
        import torch
        if count!=torch.get_num_threads():
            torch.set_num_threads(count)
        assert torch.get_num_threads()==count
        return model
    giga.load=load
    giga.serve(True)


@contextmanager
def worker(count):
    start=subprocess.Popen
    def launch(args,**kw):
        assert Path(args[0])==Path(sys.executable) and args[-1]=='--desktop'
        assert Path(args[-2]).samefile(giga.__file__)
        return start([args[0],'-I',*args[1:-2],str(Path(__file__).resolve()),'child',str(count)],**kw)
    with patch.object(subprocess,'Popen',launch):
        process=giga.Worker(desktop=True)
    try:
        yield process
    finally:
        process.close()
        assert process.proc.poll() is not None


def render():
    sys.path.insert(0,str(ROOT/'bench/estuary_holdout/acoustic'))
    import recover
    return {k:stim[0][0] for k,stim in recover.recover().items()}


def load_engine(engine,stop,started):
    import desk_intent as api
    # Fixed workload for all runs. Unlike the app no revision can cancel it.
    n=0
    try:
        while not stop.is_set():
            started.set()
            api.plan(engine,'Не подскажешь, сколько времени займёт дорога обратно?',
                     context=api.BROWSER,location='none',current=lambda:not stop.is_set())
            n+=1
    except InterruptedError:
        assert stop.is_set()
    return n


def measure(speech,key,pcm):
    timings=[]
    def report(event,r):
        assert event=='decoder'
        timings.append([round(r[k],4) for k in ('giga_ms','ipc_ms','lock_ms')])
    updates=[]
    assert len(pcm)%1280==0
    with speech.decoding(Event(),report) as open_stream:
        stream=open_stream()
        t=clock()
        for i in range(0,len(pcm),1280):
            text=stream.feed(pcm[i:i+1280])
            updates.append([text,stream.lexical_samples,stream.complete_chars])
        live=1000*(clock()-t)
        final=stream.finish_window()
        total=1000*(clock()-t)
    ticks=timings[1:1+len(updates)]
    assert len(ticks)==len(pcm)//1280
    return dict(key=key,duration=len(pcm)//32,live=round(live,2),release=round(total-live,2),
                frames=ticks,tail=timings[1+len(ticks):],reset=timings[0],
                words=sha256(json.dumps([updates,stream.padding_text,final,stream.refinement],
                                        ensure_ascii=False).encode()).hexdigest())


def describe(rows):
    calls=[r[0] for row in rows for r in row['frames'] if r[0]>5]
    durations=[row['live']/row['duration'] for row in rows]
    print('chunks ms',len(calls),*[round(v,1) for v in (
        median(calls),sorted(calls)[int(.95*len(calls))],max(calls))],
          'above 160',sum(v>160 for v in calls),
          'RTF',round(median(durations),3),round(max(durations),3),
          'release',round(median(r['release'] for r in rows),1),
          'diff',[r['key'] for r in rows if not r['match']],flush=True)


def run(selection,schedule):
    sys.path.insert(0,str(ROOT/'bench/engine'))
    from dispatch_batch import owner,api,LAB
    from desk_engine import Engine
    import psutil
    out=LAB/f'headroom-{int(1000*clock())}.jsonl'
    print(out,flush=True)
    reference={}
    with owner(),out.open('x') as file:
        corpus=render()
        if selection=='short':
            corpus={k:corpus[k] for k in ('b858','b863','b853','b844','b841','b861')}
        else:
            assert selection=='full' and len(corpus)==24
        with ExitStack() as stack:
            pool=stack.enter_context(ThreadPoolExecutor(1))
            engine=None
            for variant in schedule:
                count=int(variant[0])
                kind=variant[1:]
                assert kind in ('solo','cpu','low') and 1<=count<=4
                print('arm',variant,flush=True)
                with worker(count) as speech:
                    if kind!='solo' and engine is None:
                        engine=stack.enter_context(Engine(backend='cpu'))
                        engine.prime(api.PRIME)
                    stop,started=Event(),Event()
                    if kind!='solo':
                        helper=psutil.Process(engine.proc.pid)
                        assert helper.ppid()==psutil.Process().pid
                        priority=(psutil.BELOW_NORMAL_PRIORITY_CLASS if kind=='low'
                                  else psutil.NORMAL_PRIORITY_CLASS)
                        helper.nice(priority)
                        assert helper.nice()==priority
                        pending=pool.submit(load_engine,engine,stop,started)
                        assert started.wait(1)
                    rows=[]
                    proc=psutil.Process(speech.proc.pid)
                    t=clock()
                    cpu=proc.cpu_times()
                    try:
                        for k,pcm in corpus.items():
                            row=measure(speech,k,pcm)
                            row['match']=reference.setdefault(k,row['words'])==row['words']
                            rows.append(row)
                            print(json.dumps(dict(arm=variant,**row)),file=file,flush=True)
                    finally:
                        stop.set()
                    done=proc.cpu_times()
                    elapsed=round(clock()-t,2)
                    busy=round(done.user+done.system-cpu.user-cpu.system,2)
                    plans=pending.result(25) if kind!='solo' else 0
                    if kind!='solo':
                        assert plans and not helper.net_connections('udp')
                        assert all(not c.raddr or c.raddr.ip=='127.0.0.1' for c in helper.net_connections('tcp'))
                        engine.forget()
                    print(json.dumps(dict(arm=variant,elapsed=elapsed,busy=busy,plans=plans)),
                          file=file,flush=True)
                    print('wall',elapsed,'cpu',busy,'plans',plans,flush=True)
                    describe(rows)


if __name__=='__main__':
    mode,*args=sys.argv[1:]
    if mode=='child':
        child(int(args[0]))
    else:
        assert args
        run(mode,args)
