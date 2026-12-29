"""Replay quit at a language handoff with real local child processes and no gesture."""
import contextlib
import json
from pathlib import Path
import sys
import threading
from time import perf_counter as clock, time_ns
from unittest.mock import patch

initial = tuple(sys.path)
sys.path.insert(0,str(Path(__file__).resolve().parent))
import startup_trace as harness


def run(runtime,trace):
    ready,release = threading.Event(),threading.Event()
    language = runtime.Resident._language

    def handoff(pool,backend,cancelled):
        engine = language(pool,backend,cancelled)
        ready.set()
        if not release.wait(50):
            engine.close()
            raise TimeoutError
        return engine

    watcher = threading.Thread(target=trace.sample)
    watcher.start()
    try:
        with contextlib.ExitStack() as stack:
            trace.install(stack,runtime)
            stack.enter_context(patch.object(runtime.Resident,'_language',handoff))
            session = runtime.Resident()
            stack.callback(session.close)
            stack.callback(release.set)
            session.request(True)
            if session.status.get(timeout=70)!=('asr','') or not ready.wait(75):
                raise RuntimeError('No published worker or pending language child')
            speech = session.worker
            if speech.proc.poll() is not None:
                raise RuntimeError('Early speech loss')
            trace.log('published')
            start = clock()
            speech.interrupt()
            session.interrupt()
            release.set()
            session.close()
            elapsed = round(1000*(clock()-start),2)
            events = []
            while not session.status.empty():
                events.append(session.status.get_nowait()[0])
            trace.log('joined',elapsed=elapsed,notifications=events)
    finally:
        trace.stop.set()
        watcher.join()
        codes = {role:harness.status(p) for role,p in trace.children}
        clear = harness.descendants_clear()
        summary = dict(remaining=not clear,children=codes,external=trace.external,
                       samples=trace.samples,error=trace.error)
        trace.log('closed',**summary)
        print(json.dumps(summary),flush=True)
        if trace.error or not trace.samples or trace.external or None in codes.values() or not clear:
            raise RuntimeError('Incomplete cleanup or endpoint audit')
        harness.check_idle()
    count = sum(role.startswith('speech') for role in codes)
    print('speech spawns',count,'quit_ms',elapsed,'events',events,flush=True)
    if count!=1 or events:
        raise RuntimeError('Speech started or republished during shutdown')


if __name__ == '__main__':
    app = harness.APP
    if (not sys.flags.isolated or not sys.dont_write_bytecode or app not in (harness.ROOT,harness.INSTALLED)
            or any(not Path(p).resolve().is_relative_to(app) for p in initial)):
        raise RuntimeError('Use the private interpreter with -I -B')
    with harness.exclusive():
        import desk_resident
        if not Path(desk_resident.__file__).resolve().is_relative_to(app):
            raise RuntimeError('Wrong interpreter')
        m = harness.memory()
        if m['available']<9500 or m['headroom']<8500:
            raise MemoryError(m)
        path = harness.ROOT/'.local'/f'shutdown-{time_ns()}.jsonl'
        print(path.name,app,flush=True)
        with path.open('x',encoding='utf8') as journal:
            run(desk_resident,harness.Trace(journal))
