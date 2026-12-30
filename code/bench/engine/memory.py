"""Memory experiments for the signed worker. No microphone, UI or actions."""
import argparse
from contextlib import contextmanager
import ctypes
from hashlib import file_digest
import json
from pathlib import Path
import socket
from statistics import median
import subprocess
import sys
import tempfile
from threading import Event, Thread
from time import perf_counter as clock
from types import SimpleNamespace
from unittest.mock import patch

import desk_engine as engine
import psutil
import win32job


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'.local/engine-lab'
MODEL = ROOT/'.local/desk-engine/models'
APP = MODEL.parent/'signed/llama-app.exe'
CONTROL = LAB/'pool-799523885.jsonl'
KNOWN = LAB/'signed-804824359.jsonl'
MIB = 1024**2
WINDOW = 4096
EXPECTED = '4ba77989e44a6d80b0730e4b2a9289013f5a3d34959afb3f3cddc2e2a8624d7f'
WEIGHTS = (
    'd4e10ee0a4373451e4f25ec0e52a7e58e9450fc062cabf320bc4f11e4f79ca5d',
    'cda9fbd36b950cc4bdbd10f0d99828da217125b0a5ea5800d0eb833f786eb7ea',
    'ccfc7483eadb57d698b2a7f0dbb3f0e07fc3cb49638a8c50af2bb0b5d37f2043',
    '778e8da0b8827092c2cf8b401a4891e7bd1995a3cafd386046d320214655b24d')
# (shared capacity, microbatch ceiling, optional quantization)
ARMS = {
    'control': (20480, None, False),
    'table': (20480, None, False),
    'u128': (20480, 128, False),
    'u64': (20480, 64, False),
    'bytes': (17408, 128, False),
    'compact': (14336, 128, False),
    'small': (12288, 128, False),
    'q8': (20480, 128, True),
    'compact-q8': (14336, 128, True),
}


def digest(path):
    assert path.resolve() == path
    with path.open('rb') as file:
        return file_digest(file, 'sha256').hexdigest()


def inputs(live):
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    assert Path(engine.__file__).resolve() == ROOT/'src/desk_engine.py'
    assert engine.SERVER == APP and engine.CONTEXT == WINDOW and engine.CHECK_BUDGET == 3*WINDOW
    assert digest(CONTROL) == 'bb8c6434e99d3426c0043a408e07a8f5731d245c01e8cbdfd97d67ea95373d14'
    assert digest(KNOWN) == '04dc2237da1cc6a1dfb707f4a92e0d455737edf760acd0f89dfcbaf13d7b6112'
    ref = {r['i']: r for r in map(json.loads, CONTROL.read_bytes().splitlines())
           if r['index'] == 0 and 'i' in r}
    signed = [json.loads(line) for line in KNOWN.read_bytes().splitlines()]
    assert signed[0]['sha256'] == EXPECTED and signed[0]['slots'] == [WINDOW]*15
    assert len(signed) == 9 and set(ref) == set(range(8))
    for r in signed[1:]:
        r0 = ref[r['i']]
        assert not r['changed'] and r['kind'] == r0['kind']
        for a,b in zip(r0['calls'], r['calls'], strict=True):
            assert (a['digest'], a['answer']) == (b['digest'], b['answer'])
    assert sum(len(r['calls']) for r in ref.values()) == 50
    if live:
        assert digest(APP) == EXPECTED
        for i, expected in enumerate(WEIGHTS, start=1):
            path = MODEL/f'gemma-4-E4B_q4_0-it-{i:05d}-of-00004.gguf'
            assert digest(path) == expected
    return ref


def static_reservation(head, checks, fetch):
    from desk_intent import ATTRIBUTION
    reserved = {}
    for slot, instruction in [(2, ATTRIBUTION), *checks.items()]:
        prompt = head+instruction
        n = fetch(prompt)
        assert type(n) is int and 0 < n <= len(prompt.encode())
        reserved[slot] = n+32
    return reserved


def check_policy():
    # Import the literal public instructions without loading any action module.
    with patch.dict(sys.modules, {'desk_actions': SimpleNamespace(Order=object)}):
        test = object.__new__(engine.Engine)
        test._head, test._checks = '<|turn>user\n', engine.Engine._check_prefixes()
        test._reserve_public()
        public = test._reserved.copy()
        assert sum(public.values()) == 8301 and set(public) == set(range(2, 15))
        assert static_reservation(test._head, test._checks, lambda p: len(p.encode())) == public
        for name, (pool, _, _) in ARMS.items():
            budget = pool-2*WINDOW
            assert pool % 256 == 0 and 0 < budget <= engine.CHECK_BUDGET
            # A deliberately synthetic token count tests the ledger only.
            # Live reservations require authenticated per-prefix counts.
            reserve = (public if budget >= sum(public.values()) else
                       static_reservation(test._head, test._checks, lambda p: 110))
            assert sum(reserve.values()) <= budget
            with patch.object(engine, 'CHECK_BUDGET', budget):
                test._reserved = reserve.copy()
                assert test._route(0, 'a'*4096, 1) == 0
                assert test._route(1, 'a'*4096, 1) == 1
                assert test._reserved == reserve
                for slot in reserve:
                    test._reserved = reserve.copy()
                    other = sum(reserve.values())-reserve[slot]
                    fit = min(WINDOW, budget-other)
                    assert test._route(slot, 'x'*(fit-33), 1) == slot
                    assert test._reserved[slot] == fit
                    # Completion, cancellation or a smaller follow-up cannot
                    # reclaim a high-water mark without a successful reset.
                    assert test._route(slot, 'x', 1) == slot
                    assert test._reserved[slot] == fit
                    if fit < WINDOW:
                        assert test._route(slot, 'x'*(fit-32), 1) == 1
                        assert test._reserved[slot] == fit
                test._reserved = reserve.copy()
                for slot in reserve:
                    before = sum(test._reserved.values())
                    dest = test._route(slot, 'я'*2048, 512)
                    total = sum(test._reserved.values())
                    assert before <= total <= budget
                    assert (dest == slot and test._reserved[slot] == WINDOW) or (
                        dest == 1 and total == before)
            print(name, 'shared', pool, 'dynamic check budget', budget)


class Performance(ctypes.Structure):
    _fields_ = [('size', ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in
        'commit limit peak total free cache kernel paged nonpaged page'.split()] + [
        (n, ctypes.c_ulong) for n in ('handles', 'processes', 'threads')]


def memory():
    p = Performance()
    p.size = ctypes.sizeof(p)
    if not ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(p), p.size):
        raise ctypes.WinError()
    return dict(available=p.free*p.page//MIB, limit=p.limit*p.page//MIB,
                headroom=(p.limit-p.commit)*p.page//MIB, commit=p.commit*p.page//MIB)


class Observer:
    def __init__(self):
        self.start = clock()
        self.phase = 'launch'
        self.rows = []
        self.failed = None
        self.samples = 0
        self.done = Event()
        self.job = self.proc = self.thread = None
        self.initial = memory()
        self.cap = min(7808, self.initial['headroom']-2048, self.initial['available']-3072)
        if self.cap < 6400:
            raise RuntimeError(f'Insufficient spare memory for a worker {self.initial}')

    def own(self, process, owner):
        self.proc = process
        self.pid = psutil.Process(process.pid)
        assert self.pid.ppid() == psutil.Process().pid and Path(self.pid.exe()) == APP
        self.job = owner(process)
        key = win32job.JobObjectExtendedLimitInformation
        limits = win32job.QueryInformationJobObject(self.job, key)
        flags = (win32job.JOB_OBJECT_LIMIT_JOB_MEMORY | win32job.JOB_OBJECT_LIMIT_ACTIVE_PROCESS |
                 win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE)
        limits['BasicLimitInformation'].update(ActiveProcessLimit=1, LimitFlags=flags)
        limits['JobMemoryLimit'] = self.cap*MIB
        win32job.SetInformationJobObject(self.job, key, limits)
        read = win32job.QueryInformationJobObject(self.job, key)
        assert read['JobMemoryLimit'] == self.cap*MIB
        assert read['BasicLimitInformation']['LimitFlags'] & flags == flags
        assert read['BasicLimitInformation']['ActiveProcessLimit'] == 1
        self.thread = Thread(target=self.monitor, daemon=True)
        self.thread.start()
        return self.job

    def monitor(self):
        check_network = 0
        try:
            while not self.done.is_set() and self.proc.poll() is None:
                status = memory()
                info = self.pid.memory_info()
                self.rows.append(dict(t=round((clock()-self.start)*1000), phase=self.phase,
                                      rss=info.rss//MIB, peak_rss=info.peak_wset//MIB,
                                      private=info.private//MIB, peak_commit=info.peak_pagefile//MIB,
                                      **status))
                if status['headroom'] < 2048 or status['available'] < 3072:
                    raise MemoryError('System memory reserve reached')
                if clock() >= check_network:
                    for endpoint in self.pid.net_connections('inet'):
                        assert endpoint.type == socket.SOCK_STREAM
                        assert tuple(endpoint.laddr) == ('127.0.0.1', self.port)
                        assert not endpoint.raddr or endpoint.raddr.ip == '127.0.0.1'
                    self.samples += 1
                    check_network = clock()+.12
                self.done.wait(.025)
        except psutil.NoSuchProcess:
            if self.proc.poll() is None:
                self.failed = 'Process disappeared'
        except Exception as error:
            self.failed = type(error).__name__
            if self.proc.poll() is None:
                self.proc.terminate()

    def finish(self):
        self.done.set()
        if self.thread:
            self.thread.join(3)
            assert not self.thread.is_alive()
        if self.proc:
            assert self.proc.poll() is not None
        return dict(initial=self.initial, cap=self.cap, samples=self.samples, error=self.failed,
                    exit=self.proc.returncode if self.proc else None, timeline=self.rows)


def profile_args(args, arm):
    args = list(args)
    pool, micro, q8 = ARMS[arm]
    assert args[:2] == [str(APP), 'serve']
    for required in ('--offline', '--log-disable', '--no-webui', '--no-agent', '--no-mmproj',
                     '--no-cache-idle-slots', '--no-context-shift', '--kv-unified', '--swa-full'):
        assert required in args
    for key, value in {'--model': str(MODEL/engine.MODELS['e4']), '--host': '127.0.0.1',
                       '--parallel': '15', '--ctx-size': '20480', '--kv-unified-per-slot': '4096',
                       '--cache-ram': '0', '--fit': 'off', '--device': 'Vulkan0',
                       '--gpu-layers': 'all'}.items():
        assert args[args.index(key)+1] == value
    assert not set(args).intersection(('--ubatch-size','--cache-type-k','--cache-type-v','--flash-attn'))
    args[args.index('--ctx-size')+1] = str(pool)
    if micro:
        args += ['--ubatch-size', str(micro)]
    if q8:
        args += ['--cache-type-k', 'q8_0', '--cache-type-v', 'q8_0', '--flash-attn', 'on']
    if arm == 'table':
        # Only Gemma's per-layer lookup table, the sole tensor in shard 2.
        args += ['--override-tensor', '^per_layer_token_embd[.]weight$=CPU']
    return args


@contextmanager
def worker(arm, path, monitor):
    from signed_worker import Subject
    popen = subprocess.Popen
    owner = engine.keep_child_local
    pool = ARMS[arm][0]
    budget = pool-2*WINDOW

    class Probe(Subject):
        def _reserve_public(self):
            if budget >= 8301:
                super()._reserve_public()
            else:
                if not hasattr(self, 'sizes'):
                    def count(text):
                        result = self._post('POST', '/tokenize', dict(
                            content=text, add_special=True, parse_special=True))
                        ids = result['tokens']
                        assert isinstance(ids, list) and all(type(t) is int for t in ids)
                        return len(ids)
                    self.sizes = static_reservation(self._head, self._checks, count)
                self._reserved = self.sizes.copy()
            assert max(self._reserved.values()) <= WINDOW and sum(self._reserved.values()) <= budget
            self.base = self._reserved.copy()

        def _route(self, *args):
            physical = super()._route(*args)
            assert sum(self._reserved.values()) <= budget
            return physical

        def _post(self, method, uri, body=None, timeout=5):
            result = super()._post(method, uri, body, timeout)
            if uri == '/completion' and body['id_slot'] >= 2:
                # Check the restored public prefix against actual server counts.
                t = result['timings']
                assert t['cache_n']+t['prompt_n']+1 <= self.base[body['id_slot']]
            return result

    def launch(args, **kw):
        assert not monitor.proc
        command = profile_args(args, arm)
        assert kw['creationflags'] == subprocess.CREATE_NO_WINDOW and kw['cwd'] == APP.parent
        assert kw['env']['LLAMA_API_KEY'] and kw['env']['HF_HUB_OFFLINE'] == '1'
        assert all(kw[s] == subprocess.DEVNULL for s in ('stdin','stdout','stderr'))
        kw['env'].update({k: str(path) for k in ('TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA')})
        monitor.port = int(command[command.index('--port')+1])
        return popen(command, **kw)

    def assign(proc):
        return monitor.own(proc, owner)

    with patch.object(engine, 'CHECK_BUDGET', budget), \
            patch.object(engine, 'keep_child_local', assign), \
            patch.object(subprocess, 'Popen', launch), Probe('runtime') as e:
        assert e.backend == 'vulkan' and e.proc is monitor.proc and e.port == monitor.port
        yield e


def edge(e):
    """Keep both dynamic windows populated alongside every public instruction."""
    sequences = [e._post('POST', '/tokenize', dict(content=value*5000, add_special=True))['tokens'][:WINDOW-2]
                 for value in (' 7',' 9')]
    assert sequences[0] != sequences[1]
    e._screen = True
    sizes = []
    for slot in (0, 1, 0, 1):
        ids = sequences[slot]
        assert len(ids) == WINDOW-2 and all(type(i) is int for i in ids)
        result = e._post('POST', '/completion', dict(
            id_slot=slot, prompt=ids, temperature=0, n_predict=1, cache_prompt=True), timeout=80)
        t = result['timings']
        assert result['stop'] and not result.get('truncated') and result['id_slot'] == slot
        assert t['prompt_n']+t['cache_n'] == len(ids)
        if len(sizes) >= 2:
            assert t['cache_n'] >= WINDOW-4
        sizes.append(dict(slot=slot, length=len(ids), cached=t['cache_n']))
    e.forget()
    assert not e._used and not e._screen and e._reserved == e.base
    return sizes


def exercise(arm, ref, boundary):
    from signed_worker import api, trial, tasks, watch, ms
    path = Path(tempfile.mkdtemp(dir=LAB, prefix=f'memory-{arm}-'))
    print(path, flush=True)
    out = dict(arm=arm, profile=ARMS[arm], app=EXPECTED,
               sources={f: digest(ROOT/'src'/f) for f in ('desk_engine.py','desk_intent.py')},
               trials=[], watch={})
    monitor = Observer()
    try:
        with worker(arm, path, monitor) as e, watch(e, out['watch']):
            out['load'] = ms(monitor.start)
            monitor.phase = 'prime'
            t = clock()
            e.prime(api.PRIME)
            out.update(prime=ms(t), reserved=e.base, slots=[r['n_ctx'] for r in e._post('GET','/slots')])
            assert out['slots'] == [WINDOW]*15 and not e._used and not e._screen
            monitor.phase = 'tasks'
            for i,(tag,data) in enumerate(tasks()):
                row = trial(e,tag,data)
                assert row['kind'] == ref[i]['kind']
                for a,b in zip(row['calls'],ref[i]['calls'],strict=True):
                    assert a['digest'] == b['digest']
                    a['same'] = a['answer'] == b['answer']
                assert not e._used and not e._screen and e._reserved == e.base
                out['trials'].append(row)
                print(arm, i, row['active'], row['reset'], sum(not c['same'] for c in row['calls']), flush=True)
            assert len(out['trials']) == len(ref)
            if boundary:
                monitor.phase = 'edge'
                out['edge'] = edge(e)
            monitor.phase = 'close'
    finally:
        out['memory'] = monitor.finish()
        (path/'report.json').write_text(json.dumps(out, indent=2), encoding='utf8')
    assert monitor.samples and not monitor.failed
    assert out['watch']['samples'] and not out['watch']['unexpected'] and any(out['watch']['engines'].values())
    return summary(out)


def summary(out):
    mem = out['memory']
    rows = [r for r in mem['timeline'] if r['phase'] in ('launch','prime','tasks')]
    calls = [c for t in out['trials'] for c in t['calls']]
    assert len(calls) == 50
    return dict(arm=out['arm'], same=sum(c['same'] for c in calls),
                rss=max(r['peak_rss'] for r in rows), peak=max(r['peak_commit'] for r in rows),
                private=max(r['private'] for r in rows), ram=min(r['available'] for r in rows),
                headroom=min(r['headroom'] for r in rows),
                cost=max(r['commit'] for r in rows)-mem['initial']['commit'],
                load=out['load'], prime=out['prime'], ready=round(out['load']+out['prime'], 1),
                ttft=median(c['ttft'] for c in calls),
                active=median(t['active'] for t in out['trials']),
                reset=median(t['reset'] for t in out['trials']),
                total=median(t['total'] for t in out['trials']),
                scratch=sum(c['slot']==1 for c in calls))


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true')
    group.add_argument('--live', choices=ARMS, nargs='+')
    parser.add_argument('--edge', action='store_true')
    args = parser.parse_args()
    ref = inputs(False)
    check_policy()
    if args.check:
        print('Validated reservations, high-water marks and 50 reference pairs')
        return
    sys.path.insert(0, str(HERE))
    from signed_worker import owner
    with owner():
        inputs(True)
        results = []
        for arm in args.live:
            result = exercise(arm,ref,args.edge)
            results.append(result)
            print(result, flush=True)
        if any(r['same'] != 50 for r in results):
            raise SystemExit(2)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
