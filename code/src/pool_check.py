"""Deterministic cancellation and model ownership tests. No real model or UI."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch
from agent import first_step
from residency import Pool

class Server:
    def __init__(self):
        self.started=Event()
        self.finish=Event()
        self.calls=[]
        self.closed=False
        self.proc=SimpleNamespace(poll=lambda:0 if self.closed else None)
    def ask(self,prompt,**kwargs):
        self.calls.append(prompt)
        self.started.set()
        assert self.finish.wait(3)
        return 'stale'
    def close(self):
        self.closed=True

def session():
    return SimpleNamespace(cancel=Event(),engine=None)

def interrupted(task):
    try:
        task.result(timeout=3)
    except InterruptedError:
        return
    raise AssertionError('Cancelled result escaped')

pool=Pool()
pool.ranker=False
server=pool.engine=Server()
a,b=session(),session()
try:
    with ThreadPoolExecutor(2) as workers, pool.planner(a) as old:
        pending=workers.submit(old.ask,'first')
        assert server.started.wait(2)
        a.cancel.set()
        with pool.planner(b) as new:
            row=dict(role='Button',name='Dashboard',ops=['Invoke'],enabled=True,id=1,parent=0)
            assert first_step(new,'Show dashboard',[row]) is row
            queued=workers.submit(new.ask,'queued')
            b.cancel.set()
            server.finish.set()
            interrupted(pending)
            interrupted(queued)
            assert server.calls==['first'] and not server.closed
    pool.release()
    assert server.closed and pool.engine is None and pool.ranker is None
    c=session()
    def startup(on_start):
        engine=Server()
        on_start(engine)
        c.cancel.set()
        return engine
    with patch('local_ai.Engine',startup):
        try:
            with pool.lease(c):
                raise AssertionError('Lease survived cancellation during startup')
        except InterruptedError:
            pass
    assert pool.engine.calls==[]
    print('PASS active and queued cancellation, parallel lookup, unload and startup cancellation')
finally:
    server.finish.set()
    pool.release()
