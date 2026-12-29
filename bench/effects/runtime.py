"""One local, signed E4B owner. Only imported for explicit live runs."""
from contextlib import contextmanager
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Event, Lock, Thread
from time import perf_counter as clock
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# Same signed b13219 executable and Q4_0 shards as bench/engine/memory.py.
WORKER = '4ba77989e44a6d80b0730e4b2a9289013f5a3d34959afb3f3cddc2e2a8624d7f'
SHARDS = (
    'd4e10ee0a4373451e4f25ec0e52a7e58e9450fc062cabf320bc4f11e4f79ca5d',
    'cda9fbd36b950cc4bdbd10f0d99828da217125b0a5ea5800d0eb833f786eb7ea',
    'ccfc7483eadb57d698b2a7f0dbb3f0e07fc3cb49638a8c50af2bb0b5d37f2043',
    '778e8da0b8827092c2cf8b401a4891e7bd1995a3cafd386046d320214655b24d')


def require(flag):
    if not flag:
        raise RuntimeError('Worker guard')


def digest(path):
    require(path.is_file() and path.resolve(strict=True) == path)
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def launch(args, kw, exe, model):
    require(args[:2] == [str(exe), 'serve'] and kw['cwd'] == exe.parent)
    for flag in ('--offline', '--log-disable', '--no-webui', '--no-agent', '--no-mmproj',
                 '--no-cache-idle-slots', '--no-context-shift', '--kv-unified', '--swa-full'):
        require(args.count(flag) == 1)
    for flag, value in {'--host': '127.0.0.1', '--model': str(model), '--cache-ram': '0',
                        '--device': 'Vulkan0', '--gpu-layers': 'all', '--threads': '4',
                        '--threads-batch': '4', '--ctx-size': '14336', '--ubatch-size': '128',
                        '--kv-unified-per-slot': '4096', '--fit': 'off'}.items():
        require(args.count(flag) == 1 and args[args.index(flag)+1] == value)
    require(kw['creationflags'] == subprocess.CREATE_NO_WINDOW and kw['env']['LLAMA_API_KEY']
            and kw['env']['HF_HUB_OFFLINE'] == '1' and kw['env']['HF_HUB_DISABLE_TELEMETRY'] == '1'
            and all(kw[k] == subprocess.DEVNULL for k in ('stdin', 'stdout', 'stderr')))


class Budget:
    def __init__(self, checks):
        self.checks = checks
        self.abort, self.stop = Event(), Event()
        self.child = None
        self.start = clock()
        self.lock = Lock()
        self.minimum = {}
        self.phase, self.failure = 'preflight', None
        self.cap = self.consoles = self.peak_commit = 0
        self.samples, self.peak = 0, 0

    def fail(self, cause, error=None):
        if self.failure is None:
            self.failure = dict(phase=self.phase, cause=cause,
                                error=type(error).__name__ if error else None,
                                winerror=getattr(error, 'winerror', None))
        self.abort.set()
        raise RuntimeError('Worker guard') from None

    def margins(self, launch=False):
        values = self.checks.memory()
        for key in ('available', 'headroom'):
            self.minimum[key] = min(self.minimum.get(key, values[key]), values[key])
        if values['available'] < (9500 if launch else 3072):
            self.fail('ram_reserve')
        if values['headroom'] < (8500 if launch else 2048):
            self.fail('commit_reserve')
        if launch:
            self.cap = min(7808, values['available']-3072, values['headroom']-2048)
            if self.cap < 6912:
                self.fail('job_capacity')
        return values

    def current(self):
        if clock()-self.start > 1800:
            self.fail('deadline')
        if self.abort.is_set():
            raise InterruptedError('Run guard')
        return True

    def bind(self, job, api):
        # Apply the residency study's hard limits to this private job alone.
        key = api.JobObjectExtendedLimitInformation
        info = api.QueryInformationJobObject(job, key)
        flags = (api.JOB_OBJECT_LIMIT_JOB_MEMORY | api.JOB_OBJECT_LIMIT_ACTIVE_PROCESS |
                 api.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE)
        limits = info['BasicLimitInformation']
        limits['ActiveProcessLimit'] = 1
        limits['LimitFlags'] |= flags
        info['JobMemoryLimit'] = self.cap << 20
        api.SetInformationJobObject(job, key, info)
        read = api.QueryInformationJobObject(job, key)
        verified = read['BasicLimitInformation']
        if (read.get('JobMemoryLimit') != self.cap << 20 or verified.get('ActiveProcessLimit') != 1
                or verified.get('LimitFlags', 0) & flags != flags):
            self.fail('job_readback')

    def sample(self):
        with self.lock:
            self.current()
            check = 'system_memory'
            try:
                if not self.cap:
                    self.margins(launch=True)
                self.margins()
                if self.child is None:
                    return
                check = 'child_memory'
                info = self.child.memory_info()
                self.peak = max(self.peak, info.private >> 20)
                self.peak_commit = max(self.peak_commit, getattr(info, 'peak_pagefile', 0) >> 20)
                if self.peak > self.cap:
                    self.fail('private_cap')
                check = 'child_tree'
                children = self.child.children()
                for child in children:
                    console = Path(os.environ['SystemRoot'])/'System32/conhost.exe'
                    if len(children) != 1 or Path(child.exe()) != console or child.children():
                        self.fail('unexpected_child')
                    self.consoles += 1
                check = 'child_endpoints'
                for conn in self.child.net_connections('inet'):
                    if any(a and a.ip not in ('127.0.0.1', '::1') for a in (conn.laddr, conn.raddr)):
                        self.fail('external_endpoint')
                self.samples += 1
            except Exception as error:
                self.fail(check, error)

    def monitor(self):
        try:
            while not self.stop.wait(.12):
                self.sample()
        except Exception as error:
            if not self.abort.is_set():
                self.failure = dict(phase=self.phase, cause='monitor', error=type(error).__name__)
                self.abort.set()


@contextmanager
def audit(checks):
    budget = Budget(checks)
    clean = False
    try:
        budget.margins(launch=True)
        yield budget
        budget.current()
        require(budget.samples > 0)
        clean = True
    except BaseException as error:
        if budget.failure is None:
            budget.failure = dict(phase=budget.phase, cause='worker', error=type(error).__name__,
                                  winerror=getattr(error, 'winerror', None))
        raise
    finally:
        print(json.dumps(dict(worker_ms=round(1000*(clock()-budget.start), 2),
                              samples=budget.samples, peak_private_mib=budget.peak,
                              peak_child_commit_mib=budget.peak_commit, cap_mib=budget.cap,
                              console_samples=budget.consoles, minimum=budget.minimum,
                              failure=budget.failure, clean=clean)), flush=True)


@contextmanager
def worker(installed):
    root = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio' if installed else ROOT
    require(root.resolve(strict=True) == root and sys.flags.isolated and sys.flags.dont_write_bytecode
            and sys.flags.utf8_mode and __debug__ and sys.path
            and Path(sys.executable).resolve(strict=True) == root/'.local/py/python.exe'
            and all(p and Path(p).resolve().is_relative_to(root) for p in sys.path))
    if installed:
        require((root/'bin/Imperio.exe').is_file())
    sys.path.insert(0, str(HERE.parent/'revision'))
    try:
        import startup_trace as checks
    finally:
        sys.path.pop(0)
    require(Path(checks.__file__).resolve() == HERE.parent/'revision/startup_trace.py')
    with checks.exclusive(), audit(checks) as budget:
        require(checks.descendants_clear())
        modules = {}
        for name in ('desk_engine', 'desk_intent', 'desk_ground', 'desk_access', 'desk_actions', 'next_child'):
            path = root/'src'/(name+'.py')
            require(Path(importlib.import_module(name).__file__).resolve() == path)
            modules[name] = digest(path)
        import desk_engine
        import win32job
        from desk_intent import PRIME
        base = root/'.local/desk-engine'
        exe = base/'signed/llama-app.exe'
        model = base/'models/gemma-4-E4B_q4_0-it-00001-of-00004.gguf'
        require(desk_engine.SERVER == exe and digest(exe) == WORKER)
        for i, pin in enumerate(SHARDS, 1):
            require(digest(base/'models'/f'gemma-4-E4B_q4_0-it-{i:05d}-of-00004.gguf') == pin)
            budget.sample()
        checks.check_idle()
        original = subprocess.Popen
        keep = desk_engine.keep_child_local
        launched = []

        def guarded(args, **kw):
            require(not launched)
            launch(args, kw, exe, model)
            with budget.lock:
                budget.current()
                initial = budget.margins(launch=True)
            print(json.dumps(dict(installed=installed, modules=modules, engine=WORKER, shards=SHARDS,
                                  runtime=digest(Path(__file__)), initial=initial,
                                  cap_mib=budget.cap)), flush=True)
            process = original(args, **kw)
            launched.append(process)
            return process

        def own(process):
            require(launched == [process])
            job = keep(process)
            try:
                budget.bind(job, win32job)
                budget.child = checks.psutil.Process(process.pid)
            except BaseException as error:
                job.Close()
                budget.fail('job_setup', error)
            return job

        budget.phase = 'launch'
        monitor = Thread(target=budget.monitor, daemon=True)
        monitor.start()
        try:
            with patch.object(subprocess, 'Popen', guarded), patch.object(
                    desk_engine, 'keep_child_local', own), desk_engine.Engine(
                    backend='vulkan', model='e4', cancelled=budget.abort.is_set) as engine:
                try:
                    require(launched == [engine.proc] and engine._job and engine.backend == 'vulkan')
                    child = budget.child
                    require(child.ppid() == os.getpid() and Path(child.exe()) == exe)
                    budget.sample()
                    budget.phase = 'prime'
                    engine.prime(PRIME)
                    print(json.dumps(dict(ready_ms=round(1000*(clock()-budget.start), 2))), flush=True)
                    budget.phase = 'measure'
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
