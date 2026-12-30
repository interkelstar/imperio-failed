"""Interrupt only a private synthetic speech child. No capture, observation or input."""
from contextlib import ExitStack
from pathlib import Path
import sys
import tempfile
from threading import Thread
from time import perf_counter as clock
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'demand_prime'),str(HERE.parent/'hypotheses')]
import startup_trace as obs
from wake_guard import initial, reject, Watch
from replay import offline


def one(runtime,out):
    with (out/'trace.jsonl').open('x',encoding='utf8') as journal:
        trace = obs.Trace(journal)
        guard = Watch(obs,trace)
        events = []
        record = trace.log

        def log(event,**data):
            if event=='prime':
                events.append(data['slot'])
            record(event,**data)
        trace.log = log

        def request(load,expect,*,waking=False):
            guard.deadline = clock()+80
            events.clear()
            begin = clock()
            pool.request(load,waking=waking)
            guard.wait(pool.ready,70)
            assert pool.worker is not None and pool.worker.proc.poll() is None
            assert load==pool.available()
            if load:
                assert pool.engine.backend=='vulkan'
            assert events==expect, events
            print(load,'requests',events,'ms',round(1000*(clock()-begin),2),flush=True)

        monitor = Thread(target=guard.supervise)
        sample = Thread(target=trace.sample)
        monitor.start()
        sample.start()
        try:
            with ExitStack() as stack:
                trace.install(stack,runtime)
                stack.enter_context(patch.object(runtime.Worker,'exchange',reject))
                guard.pool = pool = runtime.Resident()
                stack.callback(pool.close)
                request(False,[])
                first = pool.worker
                request(True,[0,2,5],waking=True)
                assert first is pool.worker
                language = pool.engine.proc
                events.clear()
                pool.erase()
                guard.wait(pool.clean,15)
                assert events==[0,2]
                request(False,[])
                assert language.poll() is not None
                assert len(trace.children)==2 and trace.children[0][1] is first.proc
                record('speech_fault')
                first.interrupt()
                assert first.proc.poll() is not None
                request(True,[0,2,*range(3,15)],waking=True)
                assert pool.worker is not first
                assert [n for n,_ in trace.children]==['speech0','language1','speech2','language3']
                assert trace.children[2][1] is pool.worker.proc
                assert trace.children[3][1] is pool.engine.proc
                events.clear()
                pool.erase()
                guard.wait(pool.clean,15)
                assert events==[0,2] and pool.available()
                request(False,[])
        finally:
            trace.stop.set()
            monitor.join()
            sample.join()
            codes = [obs.status(p) for name,p in trace.children]
            closed = obs.descendants_clear()
            record('closed',codes=codes,clear=closed,minimum=guard.bounds,
                   samples=trace.samples,external=trace.external,error=trace.error,guard=guard.failure)
            print('remaining',not closed,'codes',codes,'minimum',guard.bounds,'samples',trace.samples,
                  'external',trace.external,'error',trace.error,'guard',guard.failure)
            guard.check()
            assert closed and None not in codes and trace.samples


def main(args):
    assert args in (['--check'],['--live'])
    assert obs.APP in (obs.INSTALLED,obs.ROOT)
    sys.addaudithook(offline)
    import desk_resident as runtime
    for module in ('desk_resident','desk_engine','desk_intent','next_giga'):
        assert Path(sys.modules[module].__file__).resolve()==obs.APP/'src'/(module+'.py')
    print(obs.APP,flush=True)
    if args==['--check']:
        return
    with obs.exclusive():
        initial(obs)
        assert obs.descendants_clear()
        out = Path(tempfile.mkdtemp(prefix='wake-recovery-',dir=obs.ROOT/'.local'))
        print(out,flush=True)
        one(runtime,out)
        obs.check_idle()


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode and __debug__
    main(sys.argv[1:])
