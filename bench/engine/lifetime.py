"""Verify cancellation, explicit context release and private child lifetime."""
import os
from pathlib import Path
import subprocess
import sys
from threading import Event, Thread
from time import perf_counter as clock, sleep

import psutil
from desk_engine import Engine


HEADER = 'Choose one option and output only its letter. A for fruit, B for transport.\nUser: '
RULE = 'root ::= "A" | "B"'


def verify(backend):
    with Engine(backend=backend) as engine:
        engine.prime(HEADER)
        proc = psutil.Process(engine.proc.pid)
        assert engine.ask(HEADER+'яблоко', limit=2, grammar=RULE) == 'A'
        public_tokens = engine.usage['cache_n']
        assert public_tokens > 5
        engine.forget()
        assert engine.ask(HEADER+'яблоко', limit=2, grammar=RULE) == 'A'
        assert engine.usage['cache_n'] == public_tokens
        for _ in range(2):
            assert engine.ask(HEADER+'автобус', slot=1, limit=2, grammar=RULE) == 'B'
            assert engine.usage['cache_n'] < public_tokens
            assert engine.ask(HEADER+'яблоко', limit=2, grammar=RULE) == 'A'
            assert engine.usage['cache_n'] >= public_tokens
            engine.forget()
        assert all(type(v) in (float, int) for v in engine.usage.values())
        print('Reused public tokens after erase', public_tokens, flush=True)

        def unexpected(*args):
            raise AssertionError('Cancelled request delivered output')

        for action in ('already stale', 'prefill', 'stream', 'external', 'close'):
            seen = []
            started = clock()
            revoked = Event()
            waiting = Event()
            errors = []
            cancelled = []
            long = action in ('prefill', 'external', 'close')
            message = 'List every number between one and a hundred. '+('Sample. '*160 if long else '')

            def token(chunk):
                if revoked.is_set() or long:
                    unexpected()
                seen.append(chunk)
                revoked.set()

            def current():
                waiting.set()
                if action == 'prefill' and clock()-started > .05:
                    revoked.set()
                return not revoked.is_set()

            def request():
                try:
                    engine.ask(message, limit=96, current=current, on_token=token)
                except InterruptedError:
                    cancelled.append(clock())
                except Exception as exc:
                    errors.append(type(exc).__name__)

            if action == 'already stale':
                revoked.set()
            thread = Thread(target=request)
            thread.start()
            assert waiting.wait(1)
            requested = clock()
            if action in ('external', 'close'):
                sleep(.04)
                requested = clock()
                if action == 'external':
                    engine.cancel()
                else:
                    engine.close()
            thread.join(4)
            assert cancelled and not errors and not thread.is_alive(), (action, errors)
            assert len(seen) == int(action == 'stream')
            print(action, 'cancelled after ms', round(1000*(cancelled[0]-requested)),
                  'chunks', len(seen), flush=True)
            if action != 'close':
                assert engine.ask(HEADER+'автобус', limit=2, grammar=RULE) == 'B'
                print('recovery ms', engine.ms, flush=True)
        assert engine.proc.poll() is not None
        assert not proc.is_running()
    print('Explicit shutdown verified', flush=True)


def abrupt():
    child = subprocess.Popen([sys.executable, '-X', 'utf8', str(Path(__file__).resolve()), '--die'],
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        pid = int(child.stdout.readline())
        proc = psutil.Process(pid)
        assert proc.ppid() == child.pid and proc.name().lower() == 'llama-server.exe'
        assert child.wait(10) == 23
        proc.wait(5)
        assert not proc.is_running()
        print('Private job closed on abrupt host exit', flush=True)
    finally:
        if child.poll() is None:
            child.terminate()
        child.wait(5)
        child.stdout.close()


if __name__ == '__main__':
    if sys.argv[1:] == ['--die']:
        worker = Engine(backend='cpu')
        print(worker.proc.pid, flush=True)
        sleep(.4)
        os._exit(23)
    verify(sys.argv[1] if len(sys.argv) > 1 else 'vulkan')
    abrupt()
