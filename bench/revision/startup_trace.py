"""Cold model owners only. No desktop session, devices, dynamic prompts or input."""
import argparse
from contextlib import contextmanager, ExitStack
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Event, Lock, Thread
from time import perf_counter as clock, sleep, time_ns
from unittest.mock import patch

import psutil
import pywin32_bootstrap
import win32api
import win32event


HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
APP = Path(sys.executable).resolve().parents[2]
INSTALLED = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'


class Performance(c.Structure):
    _fields_ = ([('cb', w.DWORD)] + [(n, c.c_size_t) for n in (
        'commit', 'limit', 'peak', 'total', 'available', 'cache',
        'kernel', 'paged', 'nonpaged', 'page')] +
        [(n, w.DWORD) for n in ('handles', 'processes', 'threads')])


performance = c.WinDLL('psapi', use_last_error=True).GetPerformanceInfo
performance.argtypes = [c.POINTER(Performance), w.DWORD]
performance.restype = w.BOOL


def memory():
    info = Performance()
    if not performance(c.byref(info), c.sizeof(info)):
        raise c.WinError(c.get_last_error())
    return dict(available=info.available*info.page >> 20, limit=info.limit*info.page >> 20,
                headroom=(info.limit-info.commit)*info.page >> 20)


def check_idle():
    if any((p.info['name'] or '').lower() in ('imperio.exe', 'llama-server.exe', 'llama-app.exe', 'flm.exe')
           for p in psutil.process_iter(['name'])):
        raise RuntimeError('Competing application or inference server')


@contextmanager
def exclusive():
    handle = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        if win32api.GetLastError() == 183:
            raise RuntimeError('Existing input owner')
        check_idle()
        yield
    finally:
        handle.Close()


def status(child):
    code = child.poll()
    return None if code is None else f'{code & 0xffffffff:08X}'


def descendants_clear():
    host = psutil.Process()
    console = Path(os.environ['SystemRoot'])/'System32/conhost.exe'
    deadline = clock()+4
    while children := host.children(recursive=True):
        for child in children:
            try:
                if Path(child.exe()) != console:
                    return False
            except psutil.NoSuchProcess:
                pass
        left = deadline-clock()
        if left <= 0:
            return False
        sleep(min(.05, left))
    return True


class Trace:
    def __init__(self, journal):
        self.start = clock()
        self.journal = journal
        self.lock = Lock()
        self.children = []
        self.stop = Event()
        self.samples = self.external = 0
        self.error = None

    def log(self, event, **data):
        with self.lock:
            row = dict(ms=round(1000*(clock()-self.start), 2), event=event, **memory(), **data)
            print(json.dumps(row), file=self.journal, flush=True)

    @contextmanager
    def stage(self, name, **data):
        self.log(name, **data)
        t = clock()
        try:
            yield
        except BaseException as exc:
            data.update(error=type(exc).__name__, winerror=getattr(exc, 'winerror', None))
            raise
        finally:
            self.log(name+'_end', elapsed=round(1000*(clock()-t), 2), **data)

    def sample(self, once=False):
        host = psutil.Process()
        try:
            while not self.stop.is_set():
                with self.lock:
                    owned = list(self.children)
                usage = {}
                for name, child in [('host', None), *owned]:
                    if child and child.poll() is not None:
                        continue
                    try:
                        proc = psutil.Process(child.pid) if child else host
                        m = proc.memory_info()
                        usage[name] = dict(rss=m.rss >> 20, private=m.private >> 20,
                                           peak_rss=m.peak_wset >> 20)
                        for item in proc.net_connections('inet'):
                            if any(a and a.ip not in ('127.0.0.1', '::1')
                                   for a in (item.laddr, item.raddr)):
                                self.external += 1
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        if not child or child.poll() is None:
                            raise
                self.samples += 1
                self.log('memory', usage=usage)
                if once:
                    return
                self.stop.wait(.12)
        except Exception as exc:
            self.error = type(exc).__name__

    def install(self, stack, runtime):
        import desk_engine
        import next_child
        keep = next_child.keep_child_local
        engine = runtime.Engine
        launch, post, reap = engine._launch, engine._post, engine._reap
        models = runtime.screen_models

        def watch(role):
            def register(child):
                job = keep(child)
                with self.lock:
                    name = f'{role}{len(self.children)}'
                    self.children.append((name, child))
                self.log('spawn', name=name)
                return job
            return register

        def begin(e, *args):
            with self.stage('launch', backend=e.backend):
                return launch(e, *args)

        def request(e, method, path, body=None, timeout=5):
            label = {'/health': 'health', '/apply-template': 'template', '/completion': 'prime',
                     '/tokenize': 'measure_public'}[path]
            slot = body['id_slot'] if label == 'prime' else None
            with self.stage(label, backend=e.backend, slot=slot):
                return post(e, method, path, body, timeout)

        def finish(e):
            if e.proc is None:
                return reap(e)
            self.log('reap', backend=e.backend, before=status(e.proc))
            reap(e)
            self.log('reaped', backend=e.backend, after=status(e.proc))

        def encoders():
            with self.stage('encoders'):
                return models()

        for owner, name, replacement in (
                (desk_engine, 'keep_child_local', watch('language')),
                (next_child, 'keep_child_local', watch('speech')),
                (runtime, 'screen_models', encoders), (engine, '_launch', begin),
                (engine, '_post', request), (engine, '_reap', finish)):
            stack.enter_context(patch.object(owner, name, replacement))

    def run(self, runtime, route):
        t = Thread(target=self.sample)
        t.start()
        try:
            with ExitStack() as stack:
                self.install(stack, runtime)
                with self.stage(route):
                    if route == 'resident':
                        session = runtime.Resident()
                        stack.callback(session.close)
                        session.request(True)
                        if not session.ready.wait(150) or not session.available():
                            raise RuntimeError('Resident not ready')
                        engine, speech = session.engine, session.worker
                    else:
                        # Same order and lifetimes as acceptance.controller.Direct.
                        with self.stage('decoder'):
                            speech = runtime.Worker(desktop=True)
                            stack.callback(speech.close)
                        engine = runtime.Engine()
                        stack.callback(engine.close)
                        retrieval = runtime.screen_models()
                        engine.prime(runtime.PRIME)
                    if status(engine.proc) or status(speech.proc):
                        raise RuntimeError('Child lost before readiness')
                    self.log('ready', backend=engine.backend)
                    print(route, engine.backend, round(clock()-self.start, 2), flush=True)
        finally:
            self.stop.set()
            t.join()
            codes = {name: status(p) for name, p in self.children}
            clear = descendants_clear()
            self.log('closed', codes=codes, samples=self.samples, external=self.external,
                     sample_error=self.error, descendants_clear=clear)
            if (self.error or not self.samples or self.external or None in codes.values()
                    or not clear):
                raise RuntimeError('Incomplete cleanup or endpoint audit')
            check_idle()


def main():
    if (not sys.flags.isolated or not sys.dont_write_bytecode or APP not in (ROOT, INSTALLED)
            or any(not Path(p).resolve().is_relative_to(APP) for p in sys.path)):
        raise RuntimeError('Use the private interpreter with -I -B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['check', 'direct', 'resident', 'both'])
    parser.add_argument('attempts', nargs='?', default=1, type=int)
    args = parser.parse_args()
    if args.attempts < 1:
        parser.error('Positive attempt count required')
    if args.mode == 'check':
        from io import StringIO
        import desk_resident
        assert Path(desk_resident.__file__).resolve().parent == APP/'src'
        probe = Trace(StringIO())
        with ExitStack() as stack:
            probe.install(stack, desk_resident)
            probe.sample(once=True)
        if probe.error or probe.samples != 1 or probe.external:
            raise RuntimeError('Sampling unavailable')
        print('installed' if APP == INSTALLED else 'development', memory())
        return
    if args.mode == 'both' or args.attempts > 1:
        modes = ['direct', 'resident'] if args.mode == 'both' else [args.mode]
        for i in range(args.attempts):
            for mode in (reversed(modes) if i % 2 else modes):
                # Share the supervisor's console. CREATE_NO_WINDOW gives the
                # probe its own conhost which cannot leave before the probe.
                subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', HERE, mode],
                               check=True, timeout=240, stdin=subprocess.DEVNULL,
                               stdout=sys.stdout, stderr=sys.stderr)
        return
    with exclusive():
        import desk_resident as runtime
        modules = ['desk_resident', 'desk_engine', 'desk_intent', 'next_relevance', 'next_giga']
        files = {m: Path(sys.modules[m].__file__).resolve() for m in modules}
        if any(f.parent != APP/'src' for f in files.values()):
            raise RuntimeError('Unexpected code origin')
        path = ROOT/'.local'/f'startup-trace-{time_ns()}.jsonl'
        print(path.name, flush=True)
        with path.open('x', encoding='utf8') as journal:
            trace = Trace(journal)
            trace.log('owner', installed=APP == INSTALLED, route=args.mode,
                      source={k: sha256(f.read_bytes()).hexdigest() for k, f in files.items()})
            trace.run(runtime, args.mode)


if __name__ == '__main__':
    main()
