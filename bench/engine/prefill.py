"""Time a disposable UI catalog cache and interruptions by speech."""
from pathlib import Path
import sys
from threading import Event, Thread
from time import perf_counter as clock, sleep

sys.path.insert(0, str(Path(__file__).parent))
from interleave import HEADER, CHOICE, PROMPTS
from ordered import HEADER as SPEECH, GRAMMAR
from desk_engine import Engine


def verify():
    with Engine() as engine:
        engine.prime(SPEECH)
        print('ready', engine.backend, 'catalog characters', len(HEADER), flush=True)

        def speech():
            return engine.ask(SPEECH+'"открой новую вкладку"', limit=12,
                              prefix='["', grammar=GRAMMAR)

        def menu():
            question, expected = PROMPTS[0]
            started = clock()
            answer = engine.ask(HEADER+question, limit=4, grammar=CHOICE, slot=1)
            print('menu', answer, 'expected', expected, 'ms', round(1000*(clock()-started)),
                  'ttft', engine.ttft_ms, 'metrics', engine.usage, flush=True)
            assert answer == expected

        print(speech(), engine.usage, flush=True)
        keep = engine.usage['cache_n']
        menu()
        engine.forget()
        started = clock()
        ok = engine.prepare(HEADER)
        print('prepare', ok, round(1000*(clock()-started)), flush=True)
        assert ok
        menu()
        assert engine.usage['cache_n'] > 100
        print(speech(), engine.usage, flush=True)
        assert engine.usage['cache_n'] >= keep
        assert not engine.prepare(HEADER, current=lambda: False)
        assert not engine.prepare(HEADER, slot=0)

        for delay in (.05, .25, .45):
            engine.forget()
            completed = []
            started = Event()

            def prepare():
                started.set()
                completed.append((engine.prepare(HEADER), clock()))

            thread = Thread(target=prepare)
            thread.start()
            assert started.wait(1)
            sleep(delay)
            assert not engine.prepare(HEADER)
            t = clock()
            result = speech()
            elapsed = round(1000*(clock()-t))
            thread.join(2)
            assert not thread.is_alive() and completed and not completed[0][0]
            print('delay', delay, 'stop ms', round(1000*(completed[0][1]-t)), 'speech',
                  result, 'wall ms', elapsed, 'ttft', engine.ttft_ms, 'metrics', engine.usage,
                  flush=True)
            assert engine.usage['cache_n'] >= keep
            menu()
        engine.forget()


if __name__ == '__main__':
    verify()
