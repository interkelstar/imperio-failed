"""Time the signed worker's real HTTP client. Synthetic text, no actuators."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from queue import SimpleQueue
import socket
import subprocess
import sys
import tempfile
from threading import Event, Thread, local
from time import perf_counter_ns as tick
from types import SimpleNamespace
from unittest.mock import patch

import desk_engine as engine
import psutil

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from memory import APP, EXPECTED, LAB, MODEL, ROOT, WEIGHTS, WINDOW, Observer, digest
from memory_edge import lightweight, owner, verify
from compare import watch
from transport_summary import summarize


CASES = (
    'Подними ещё немножко',
    'Покажи мне вкладку про трафареты и опустись в самый низ',
    'А какая здесь указана длина маршрута?',
    'Открой соседнюю справа ой лучше слева',
    'В самое начало хотя нет оставь как есть',
    'Мне говорили перейти к расписанию но это уже не нужно',
)
SOURCES = {
    'desk_engine.py': '133fb915d64a6d6fc5960c16911aa1506c1060089288c3befef23ca847d4d947',
    'desk_intent.py': '850d44f9429a2b921812fd68d6acb10059930509592fe42bbb9d72bf97b0b029',
}
LOCAL = local()
ROUTES = {'/health','/completion','/tokenize','/apply-template','/v1/models','/slots'}


class Witness(psutil.Process):
    """Keep the original listener lookup and witness the accepted socket in it."""
    def net_connections(self, kind):
        connections = super().net_connections(kind)
        if hasattr(LOCAL, 'opening'):
            LOCAL.witness = self.pid, connections
        return connections


def bound(pid, port, channel, snapshot):
    # Bind the actual connection to the pinned Popen child. The controller's
    # unrelated sockets and endpoints of other processes are never inspected.
    server, client = channel.getpeername(), channel.getsockname()
    if server != (engine.LOOPBACK, port) or client[0] != engine.LOOPBACK or snapshot[0] != pid:
        return False
    connections = snapshot[1]
    return (any(c.status == 'LISTEN' and tuple(c.laddr) == server for c in connections)
            and sum(c.status == 'ESTABLISHED' and c.type == socket.SOCK_STREAM
                    and tuple(c.laddr) == server and tuple(c.raddr) == client
                    for c in connections) == 1)


class Signal:
    """A competing owner can invalidate the revision or advance the engine epoch."""
    def __init__(self, mode, when):
        self.mode, self.when = mode, when
        self.reached = Event()
        self.stale = Event()
        self.times = {}

    def trigger(self, stage):
        if self.when == stage:
            self.reached.set()

    def current(self):
        return not self.stale.is_set()

    def revoke(self, subject):
        if not self.reached.wait(22) or self.stale.is_set():
            return
        self.times['start'] = tick()
        if self.mode == 'cancel':
            subject.cancel()
        else:
            self.stale.set()
        self.times['end'] = tick()


class Mailbox(SimpleQueue):
    def put(self, value):
        t = LOCAL.row['ns']
        if isinstance(value, dict):
            t['metrics'] = tick()
        elif value is None:
            t['error'] = tick()
        elif 'first' not in t:
            t['first'] = tick()
            if LOCAL.gate:
                LOCAL.gate.trigger('first')
        super().put(value)

    def get(self, *args, **kwargs):
        value = super().get(*args, **kwargs)
        t = LOCAL.caller['ns']
        if isinstance(value, dict):
            t['got_metrics'] = tick()
        elif isinstance(value, str) and 'got_first' not in t:
            t['got_first'] = tick()
        return value


class Profile(engine.Engine):
    def __init__(self, record):
        self.record = record
        self.phase = 'launch'
        self.group = self.gate = None
        super().__init__('vulkan')

    def row(self, kind):
        row = dict(group=self.group, phase=self.phase, kind=kind, ns={'start':tick()})
        self.record['rows'].append(row)
        return row

    def _listening(self):
        if not hasattr(LOCAL, 'opening'):
            return super()._listening()
        t = LOCAL.opening
        t['listen'] = tick()
        try:
            return super()._listening()
        finally:
            t['listened'] = tick()

    def _connect(self, timeout):
        row = getattr(LOCAL, 'row', None) or self.row('auth')
        gate = getattr(LOCAL, 'gate', None)
        t = row['ns']
        LOCAL.opening, LOCAL.witness = t, None
        conn = None
        try:
            t['connect'] = tick()
            conn = super()._connect(timeout)
            t['connected'] = tick()
            conn.auto_open = False  # Never let HTTP reconnect behind the ownership check.
            sock = conn.sock
            if not bound(self.proc.pid, self.port, sock, LOCAL.witness):
                row['resampled'] = True
                again = psutil.Process(self.proc.pid).net_connections('tcp')
                if not bound(self.proc.pid, self.port, sock, (self.proc.pid, again)):
                    raise RuntimeError('No matching accepted worker socket')
            t['verified'] = tick()
            request = conn.request

            def timed(method, path, body=None, headers=None):
                assert path in ROUTES and method in ('GET','POST')
                assert conn.sock is sock and self.proc.poll() is None
                if path == '/v1/models':
                    assert row['kind'] == 'auth' and headers is body is None and method == 'GET'
                else:
                    assert headers['Authorization'] == 'Bearer '+self._token
                    assert headers['Connection'] == 'close'
                row['path'] = path
                t['send'] = tick()
                request(method, path, body, headers or {})
                t['sent'] = tick()
                if gate:
                    gate.trigger('sent')

            return SimpleNamespace(sock=sock, request=timed, getresponse=conn.getresponse, close=conn.close)
        except BaseException:
            if conn is not None:
                conn.close()
            raise
        finally:
            del LOCAL.opening, LOCAL.witness

    def _request(self, conn, method, path, body):
        row = LOCAL.row
        if path == '/completion':
            row['slot'] = body['id_slot']
        t = row['ns']
        t['request'] = tick()
        response = super()._request(conn, method, path, body)
        t['headers'] = tick()
        if row['kind'] == 'stream':
            read = response.readline

            def timed(size):
                data = read(size)
                if 'data' not in t and data.startswith(b'data:'):
                    t['data'] = tick()
                return data

            @contextmanager
            def observed():
                with response:
                    yield SimpleNamespace(readline=timed)

            return observed()
        return response

    def _post(self, method, path, body=None, timeout=5):
        LOCAL.row = self.row('sync')
        try:
            result = super()._post(method, path, body, timeout)
            LOCAL.row['ok'] = True
            return result
        finally:
            LOCAL.row['ns']['end'] = tick()
            del LOCAL.row

    def _receive(self, body, epoch, replies, abandon):
        # One reader at a time under Engine._lease. A cancelled reader retains
        # its own record even if the next caller is already waiting to start.
        row = self.active
        LOCAL.row, LOCAL.gate = row, self.gate
        row['ns']['reader'] = tick()
        try:
            return super()._receive(body, epoch, replies, abandon)
        finally:
            row['ns']['drained'] = tick()
            del LOCAL.row, LOCAL.gate

    def ask(self, prompt, *args, **kwargs):
        row = self.active = LOCAL.caller = self.row('stream')
        row['input'] = sha256(prompt.encode()).hexdigest()
        row['previous_alive'] = bool(self._reader and self._reader.is_alive())
        try:
            output = super().ask(prompt, *args, **kwargs)
        except InterruptedError:
            row['ns']['end'] = tick()
            row['interrupted'] = True
            raise
        finally:
            del LOCAL.caller
        row['ns']['end'] = tick()
        row.update(usage=self.usage, ttft=self.ttft_ms, elapsed=self.ms,
                   answer=sha256(output.encode()).hexdigest())
        return output


def run_plan(e, api, index, mode):
    e.group = f'{index}-{mode}'
    g = dict(index=index, mode=mode, start=tick())
    e.record['pairs'].append(g)
    e.phase = 'plan'
    api.plan(e, CASES[index], current=lambda: True, context=api.BROWSER, location='none')
    g['answer'] = e.active['answer']
    if mode == 'checked':
        e.phase = 'attribution'
        api.attribution_conflict(e, CASES[index], lambda: True)
        e.phase = 'withdrawal'
        api.withdrawal_conflict(e, CASES[index], lambda: True)
    g['active_end'] = tick()
    e.phase = 'reset'
    e.forget()
    g['end'] = tick()
    assert not e._screen and not e._used and e._reserved == e._static
    e.group = None


def revoke(e, api, mode, when):
    e.group = f'{mode}-{when}'
    e.phase = 'interrupt'
    gate = e.gate = Signal(mode, when)
    watcher = Thread(target=gate.revoke, args=(e,), daemon=True)
    watcher.start()
    try:
        try:
            api.plan(e, CASES[1], current=gate.current, context=api.BROWSER, location='none')
            raise AssertionError('The invalidated proposal completed')
        except InterruptedError:
            cancelled = e.active
            cancelled['revoke'] = gate.times
        finally:
            e.gate = None
        # No explicit wait before the replacement. Engine enforces its own
        # reader drain and socket cleanup inside the lease.
        e.phase = 'replacement'
        api.plan(e, CASES[0], current=lambda: True, context=api.BROWSER, location='none')
        assert e.active['answer'] == e.record['pairs'][0]['answer']
        assert cancelled['ns']['drained'] <= e.active['ns']['reader']
        e.phase = 'reset'
        e.forget()
        assert not e._used and not e._screen and e._reserved == e._static
        assert not e._reader.is_alive() and e._socket is None
    finally:
        gate.stale.set()
        gate.reached.set()
        watcher.join(2)
        assert not watcher.is_alive()
    assert set(gate.times) == {'start','end'}
    e.group = None


@contextmanager
def worker(record, directory):
    popen, keep = subprocess.Popen, engine.keep_child_local
    monitor = Observer()

    def launch(args, **kw):
        assert not monitor.proc
        verify(args, kw)
        monitor.port = int(args[args.index('--port')+1])
        kw['env'].update({k:str(directory) for k in ('TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA')})
        return popen(args, **kw)

    try:
        with patch.object(engine, 'keep_child_local', lambda p: monitor.own(p, keep)), \
                patch.object(subprocess, 'Popen', launch), \
                patch.object(engine, 'SimpleQueue', Mailbox), \
                patch.object(engine, 'psutil', SimpleNamespace(Process=Witness, NoSuchProcess=psutil.NoSuchProcess)), \
                Profile(record) as e, watch(e, record['watch']):
            assert e.backend == 'vulkan' and e.proc is monitor.proc and e.port == monitor.port
            assert any(r.get('path') == '/v1/models' for r in record['rows'])
            monitor.phase = 'prime'
            yield e, monitor
            monitor.phase = 'close'
    finally:
        record['memory'] = monitor.finish()
    assert monitor.samples and not monitor.failed
    assert record['watch']['samples'] and not record['watch']['unexpected']
    assert any(record['watch']['engines'].values())
    assert e._closed.is_set() and e._job is e._socket is None and not e._reader.is_alive()


def exercise(api):
    assert digest(APP) == EXPECTED
    for i, expected in enumerate(WEIGHTS, start=1):
        assert digest(MODEL/f'gemma-4-E4B_q4_0-it-{i:05d}-of-00004.gguf') == expected
    directory = Path(tempfile.mkdtemp(dir=LAB, prefix='transport-'))
    print(directory, flush=True)
    record = dict(rows=[], pairs=[], app=EXPECTED, sources=SOURCES, watch={})
    try:
        with worker(record, directory) as (e, monitor):
            e.phase = 'prime'
            e.prime(api.PRIME)
            assert [r['n_ctx'] for r in e._post('GET','/slots')] == [WINDOW]*15
            assert not e._used and not e._screen and e._reserved == e._static
            lightweight()
            monitor.phase = 'pairs'
            for i in range(len(CASES)):
                for mode in (('checked','alone') if i % 2 else ('alone','checked')):
                    e.phase = 'control'
                    assert e._post('GET','/health')['status'] == 'ok'
                    run_plan(e, api, i, mode)
                print('pair', i, flush=True)
            monitor.phase = 'interrupt'
            for when in ('sent','first'):
                for mode in ('cancel','revision'):
                    revoke(e, api, mode, when)
                    print(mode, when, flush=True)
            lightweight()
        record['summary'] = summarize(record)
        print(json.dumps(record['summary'], indent=2), flush=True)
    finally:
        (directory/'result.json').write_text(json.dumps(record, indent=2), encoding='utf8')


def inert(api):
    server, client = (engine.LOOPBACK, 3333), (engine.LOOPBACK, 1111)
    channel = SimpleNamespace(getpeername=lambda:server, getsockname=lambda:client)
    listener = SimpleNamespace(status='LISTEN', laddr=server)
    active = SimpleNamespace(status='ESTABLISHED', laddr=server, raddr=client, type=socket.SOCK_STREAM)
    assert bound(42,3333,channel,(42,[listener, active]))
    for snapshot in ((41,[listener, active]), (42,[listener]), (42,[active]), (42,[listener, active, active])):
        assert not bound(42,3333,channel,snapshot)
    active.raddr = (engine.LOOPBACK, 2222)
    assert not bound(42,3333,channel,(42,[listener, active]))
    calls = []

    class Dry:
        _screen, _used, _reserved, _static = False, set(), {}, {}
        record = dict(pairs=[])

        def ask(self, prompt, *args, **kwargs):
            calls.append((self.phase, sha256(prompt.encode()).hexdigest()))
            self.active = dict(answer='fixture')
            return '["Wait"]' if self.phase == 'plan' else 'A'

        def forget(self):
            pass

    for i in range(len(CASES)):
        run_plan(Dry(), api, i, 'alone')
        run_plan(Dry(), api, i, 'checked')
        assert calls[-4] == calls[-3]
        assert [p for p,_ in calls[-2:]] == ['attribution','withdrawal']
    assert len(calls) == 4*len(CASES)
    lightweight()
    print('Inert ownership checks and', len(calls), 'synthetic request shapes verified')


if __name__ == '__main__':
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
            and sys.argv[1:] in (['--check'], ['--live'])):
        raise SystemExit('Use -I -B and --check or --live')
    assert Path(sys.executable).resolve() == ROOT/'.local/py/python.exe'
    assert Path(engine.__file__).resolve() == ROOT/'src/desk_engine.py'
    assert engine.SERVER == APP and engine.CONTEXT == WINDOW and engine.CHECK_BUDGET == 6144
    assert all(digest(ROOT/'src'/name) == pinned for name,pinned in SOURCES.items())
    assert 'desk_actions' not in sys.modules and 'desk_intent' not in sys.modules
    with patch.dict(sys.modules, {'desk_actions':SimpleNamespace(Order=str)}):
        import desk_intent
        inert(desk_intent)
        if sys.argv[1] == '--live':
            with owner():
                exercise(desk_intent)
