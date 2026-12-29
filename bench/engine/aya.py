"""Tiny Aya Global in the desktop inference path. No execution or observation."""
from contextlib import contextmanager
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from threading import Thread
from time import perf_counter as clock
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIN = 'd01d995272af305b2b843efcff8a10cf9869cf53e764cb72b0e91b777484570a'
WEIGHTS = ROOT/'.local/engine-lab/tiny-aya-global-q4_k_m.gguf'


@contextmanager
def alternate(runtime, checks):
    """Use the same signed launcher, settings and job limits for the other GGUF."""
    import desk_engine
    import win32job
    from desk_intent import PRIME
    from psutil import Process

    assert Path(desk_engine.__file__).resolve() == ROOT/'src/desk_engine.py'
    exe = ROOT/'.local/desk-engine/signed/llama-app.exe'
    with checks.exclusive(), runtime.audit(checks) as budget:
        assert desk_engine.SERVER == exe and runtime.digest(exe) == runtime.WORKER
        assert WEIGHTS.stat().st_size == 2143977056 and runtime.digest(WEIGHTS) == PIN
        assert checks.descendants_clear()
        keep = desk_engine.keep_child_local
        popen = subprocess.Popen
        launched = []

        def start(args, **kw):
            assert not launched
            runtime.launch(args, kw, exe, WEIGHTS)
            with budget.lock:
                budget.current()
                print(json.dumps(dict(preflight=budget.margins(launch=True), pin=PIN)), flush=True)
            child = popen(args, **kw)
            launched.append(child)
            return child

        def own(child):
            assert launched == [child]
            job = keep(child)
            try:
                budget.bind(job, win32job)
                budget.child = Process(child.pid)
            except BaseException:
                job.Close()
                raise
            return job

        class TinyAya(desk_engine.Engine):
            def _launch(self, executable, weights):
                assert executable == exe
                return super()._launch(exe, WEIGHTS)

        checks.check_idle()
        budget.phase = 'launch'
        monitor = Thread(target=budget.monitor, daemon=True)
        monitor.start()
        try:
            with patch.object(subprocess,'Popen',start), patch.object(
                    desk_engine,'keep_child_local',own), TinyAya(
                    backend='vulkan', cancelled=budget.abort.is_set) as engine:
                try:
                    assert launched == [engine.proc] and engine._job
                    assert budget.child.ppid() == Process().pid and Path(budget.child.exe()) == exe
                    budget.sample()
                    budget.phase = 'prime'
                    engine.prime(PRIME)
                    budget.phase = 'measure'
                    print(json.dumps(dict(ready_ms=round(1000*(clock()-budget.start),2))),flush=True)
                    yield engine, budget.current
                    budget.sample()
                finally:
                    budget.stop.set()
                    monitor.join()
        finally:
            budget.stop.set()
            monitor.join()
            if not checks.descendants_clear():
                budget.fail('descendant_survived')
        budget.phase = 'closed'


def run(args):
    assert args in (['--check'],['--aya'],['--e4'])
    assert Path(sys.executable).resolve()==ROOT/'.local/py/python.exe'
    sys.path[:0] = [str(HERE),str(HERE.parent/'effects'),str(HERE.parent/'revision')]
    import runtime
    import startup_trace as checks
    from compare import watch
    from stream_plan import CASES, NEW
    from outer import CASES as OTHER
    import desk_intent as api
    assert Path(runtime.__file__).resolve()==HERE.parent/'effects/runtime.py'
    assert Path(checks.__file__).resolve()==HERE.parent/'revision/startup_trace.py'
    groups = [CASES,NEW,[(q,'Wait') for q,t in OTHER if not t]]
    assert list(map(len,groups)) == [20,15,25]
    print(json.dumps(dict(argument=args[0],source=runtime.digest(Path(__file__)),
                          planner=runtime.digest(Path(api.__file__)),groups=list(map(len,groups)))),flush=True)
    if args==['--check']:
        return
    results, stats = [], {}
    manager = alternate(runtime, checks) if args==['--aya'] else runtime.worker(False)
    with manager as (engine,current), watch(engine, stats):
        for g, group in enumerate(groups):
            for i,(words,expected) in enumerate(group):
                current()
                start = clock()
                try:
                    orders = api.plan(engine,words,context=api.BROWSER,current=current)
                    actual = ' '.join(api.NAMES[o.op] for o in orders)
                except (KeyError,ValueError):
                    actual = 'error'
                plan_ms = round(1000*(clock()-start),2)
                first = engine.ttft_ms
                before = clock()
                speaker = not api.attribution_conflict(engine,words,current)
                active = not api.withdrawal_conflict(engine,words,current)
                check_ms = round(1000*(clock()-before),2)
                wanted = expected not in ('Stop','Wait')
                tool = (actual==expected or (g==2 and actual=='Stop'))
                admitted = actual not in ('Stop','Wait','error') and speaker and active
                row = dict(group=g,index=i,exact=tool,actual=actual,target=expected,speaker=speaker,
                           active=active,admitted=admitted,wanted=wanted,first=first,
                           plan_ms=plan_ms,check_ms=check_ms)
                results.append(row)
                print(json.dumps(row),flush=True)
        engine.forget()
    assert len(results)==60 and stats['samples'] and not stats['unexpected']
    print(json.dumps(stats),flush=True)
    print(json.dumps(dict(scores=[sum(r['exact'] for r in results if r['group']==g) for g in range(3)],
          positives=sum(r['wanted'] for r in results),
          precise=sum(r['wanted'] and r['exact'] and r['admitted'] for r in results),
          wrong=sum(r['admitted'] and not r['exact'] for r in results),
          false_admission=sum(r['admitted'] and not r['wanted'] for r in results),
          latency={k:median(r[k] for r in results) for k in ('first','plan_ms','check_ms')})))


def main(args):
    import desk_engine
    import desk_intent as api
    contexts = desk_engine.Engine._check_prefixes()
    common = {k:contexts[k] for k in (3,4,5)}
    assert common[5] == api.WITHDRAWAL
    # Keep the original three shared checks and their physical indices.
    # None of the omitted public checks can be requested by this workload.
    with patch.object(desk_engine.Engine, '_check_prefixes', staticmethod(lambda: common.copy())):
        run(args)


if __name__ == '__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode and __debug__
    main(sys.argv[1:])
