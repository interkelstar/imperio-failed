"""Cold process timing for overlapping independent workers. No input or GUI."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from time import perf_counter as clock
from threading import Event, Thread

import psutil
from desk_resident import Engine, PRIME, Worker, screen_models


def run(parallel):
    done = Event()
    def monitor():
        nonlocal peak, free
        base = psutil.Process()
        while not done.wait(.16):
            try:
                peak = max(peak, sum(p.memory_info().rss for p in (base, *base.children(recursive=True))))
                free = min(free, psutil.virtual_memory().available)
            except psutil.NoSuchProcess:
                pass

    peak, free = 0, psutil.virtual_memory().available
    usage = Thread(target=monitor)
    usage.start()
    start = clock()
    def speech():
        worker = Worker(desktop=True, cancelled=done.is_set)
        return worker, round(clock()-start, 3)

    try:
        with ExitStack() as stack, ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(speech) if parallel else None
            try:
                retrieval = screen_models()
                encoded = round(clock()-start, 3)
                if not parallel:
                    worker, voice = speech()
                    stack.callback(worker.close)
                engine = stack.enter_context(Engine(cancelled=done.is_set))
                engine.prime(PRIME)
                language = round(clock()-start, 3)
            finally:
                if parallel:
                    worker, voice = future.result()
                    stack.callback(worker.close)
            ready = round(clock()-start, 3)
            assert worker.proc.poll() is None and engine.proc.poll() is None and retrieval
            processes = [engine.proc, worker.proc]
        assert all(p.poll() is not None for p in processes)
    finally:
        done.set()
        usage.join()
    print('overlap', parallel, 'encoders', encoded, 'voice', voice, 'language', language,
          'ready', ready, 'including shutdown', round(clock()-start,3), 'peak MiB', peak//1048576,
          'min available MiB', free//1048576, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['serial','parallel'], nargs='+', default=['serial','parallel'])
    args = parser.parse_args()
    for mode in args.mode:
        run(mode == 'parallel')
