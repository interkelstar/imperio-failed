"""Paired signed E4B reactivation benchmark. No UI, audio, input or action APIs."""
import argparse
from collections import namedtuple
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns as tick, sleep
from types import SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'engine')]
from variant import build, pin, ROOT, PINS
from inert import pipeline, verify


CASES = ('empty', 'menu', 'sent', 'token', 'attribution', 'withdrawal', 'complete')
MENU = 'Choose one tab by meaning.\n1: "Ледники"\n2: "Мозаика"\n3: "Кружки"\nSpeech: '
Order = namedtuple('Order', 'op arg', defaults=[''])


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def ms(start, end):
    return round((end-start)/1e6, 3)


def write(path, data):
    with path.open('x', encoding='utf8') as f:
        json.dump(data, f, indent=2, allow_nan=False)


def measured(t, base, backend, api, arm):
    class Measured(t.Profile, base):
        def __init__(self, record):
            self.record, self.phase = record, 'launch'
            self.group = self.gate = None
            # Profile's initializer fixes Vulkan. Its socket and reader methods
            # stay first in the MRO with the selected engine immediately behind.
            t.engine.Engine.__init__(self, backend)

        def prepare(self, prompt):
            self.active = t.LOCAL.caller = self.row('stream')
            try:
                return super().prepare(prompt)
            finally:
                del t.LOCAL.caller

        def _request(self, conn, method, path, body):
            if path == '/completion':
                slot = body['id_slot']
                if body.get('stream'):
                    t.LOCAL.row['signature'] = digest(body)
                    assert slot != 1 or self._screen
                    assert slot not in self._checks or slot in self._used
                    assert arm == 'A' or slot not in (0, 2) or slot in self._changed
                    assert sum(self._reserved.values()) <= 6144
                else:
                    instruction = {0: api.PRIME, 1: '', 2: api.ATTRIBUTION, **self._checks}[slot]
                    assert body['prompt'] == (self._head+instruction if instruction else '.')
                    assert body['cache_prompt'] == bool(instruction) and body['n_predict'] == 1
            if path == '/tokenize':
                assert body['content'] in {self._head+p for p in (api.ATTRIBUTION, *self._checks.values())}
            return super()._request(conn, method, path, body)

    return Measured


@contextmanager
def worker(t, directory, record, base, api):
    """Same owner, process limit, memory and endpoint witnesses as transport.worker."""
    monitor = t.Observer()
    backend, arm = record['backend'], record['arm']
    engine, popen, keep = t.engine, subprocess.Popen, t.engine.keep_child_local

    def launch(args, **kw):
        assert not monitor.proc
        # Require the pinned Vulkan command or precisely its CPU alternative.
        if backend == 'cpu':
            assert args[:2] == [str(t.APP), 'serve']
            for flag in ('--offline', '--log-disable', '--no-webui', '--no-agent', '--no-mmproj',
                         '--no-cache-idle-slots', '--no-context-shift', '--kv-unified',
                         '--swa-full', '--no-op-offload'):
                assert args.count(flag) == 1
            for flag, value in {'--model': str(t.MODEL/engine.MODELS['e4']), '--host': '127.0.0.1',
                                '--parallel': '15', '--ctx-size': '14336', '--ubatch-size': '128',
                                '--kv-unified-per-slot': '4096', '--cache-ram': '0', '--fit': 'off',
                                '--device': 'none', '--gpu-layers': '0'}.items():
                assert args.count(flag) == 1 and args[args.index(flag)+1] == value, flag
            assert not set(args).intersection(('--cache-type-k','--cache-type-v','--override-tensor'))
            assert kw['creationflags'] == subprocess.CREATE_NO_WINDOW and kw['cwd'] == t.APP.parent
            assert kw['env']['LLAMA_API_KEY'] and kw['env']['HF_HUB_OFFLINE'] == '1'
            assert all(kw[key] == subprocess.DEVNULL for key in ('stdin','stdout','stderr'))
        else:
            t.verify(args, kw)
        monitor.port = int(args[args.index('--port')+1])
        kw['env'].update({k: str(directory) for k in ('TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA')})
        return popen(args, **kw)

    cls = measured(t, base, backend, api, arm)
    witness = SimpleNamespace(Process=t.Witness, NoSuchProcess=t.psutil.NoSuchProcess)
    try:
        with patch.object(engine, 'keep_child_local', lambda p: monitor.own(p, keep)), \
                patch.object(subprocess, 'Popen', launch), patch.object(engine, 'SimpleQueue', t.Mailbox), \
                patch.object(engine, 'psutil', witness), cls(record) as e, t.watch(e, record['watch']):
            assert e.backend == backend and e.proc is monitor.proc and e.port == monitor.port
            assert any(r.get('path') == '/v1/models' for r in record['rows'])
            monitor.phase = 'prime'
            yield e, monitor
            monitor.phase = 'close'
    finally:
        record['memory'] = monitor.finish()
    assert monitor.samples and not monitor.failed
    stats = record['watch']
    assert stats['samples'] and not stats['unexpected'] and stats['cpu_ms'] > 0
    if backend == 'vulkan':
        assert any(stats['engines'].values())
    assert e._closed.is_set() and e._job is e._socket is None and not e._reader.is_alive()


class Cancel:
    """Deliver one synchronous cancellation on the reader's exact send or token edge."""
    start = end = None

    def __init__(self, e, stage):
        self.e, self.stage = e, stage

    def trigger(self, stage):
        if self.stage == stage and self.start is None:
            self.start = tick()
            self.e.cancel()
            self.end = tick()


def reset(e, api, start, *, initial=False):
    rows = e.record['rows']
    at = len(rows)
    e.phase = 'prime' if initial else 'reset'
    before = tick()
    if initial:
        e.prime(api.PRIME)
    else:
        e.forget()
    ended = tick()
    if initial:
        expected = [0] if e.backend == 'cpu' else [0, 2, *e._checks]
    else:
        # Derive the independent oracle from the actual physical POST slots,
        # including a cancelled reader, not the candidate's internal ledger.
        sent = rows[start:at]
        assert all(r['kind'] == 'stream' and r['ns']['drained'] <= ended for r in sent)
        dirty = {r['slot'] for r in sent}
        if e.record['arm'] == 'A':
            dirty.update((0, 2))
        expected = [s for s in (1, 0, 2, *e._checks) if s in dirty]
    actual = rows[at:]
    assert [r['slot'] for r in actual] == expected and all(r['ok'] for r in actual)
    assert e._reserved == e._static and not e._screen and not e._used
    assert e._socket is None and not (e._reader and e._reader.is_alive())
    if e.record['arm'] == 'B':
        assert not e._changed and not e._uncertain and e._baseline is e.proc
    return dict(slots=expected, elapsed=ms(before, ended), finished=ended)


def trial(t, e, api, case, gap):
    rows, words = e.record['rows'], t.CASES[1]
    e.group, e.phase = f'{case}-{gap}', 'preceding'
    first = len(rows)
    gate = Cancel(e, {'sent': 'sent', 'empty': 'idle', 'menu': 'idle'}.get(case, 'first'))

    def plan(utterance):
        api.plan(e, utterance, current=lambda: True, context=api.BROWSER, location='none')

    if case == 'complete':
        plan(words)
        api.attribution_conflict(e, words, lambda: True)
        api.withdrawal_conflict(e, words, lambda: True)
        gate.start = gate.end = tick()
    elif case in ('empty', 'menu'):
        if case == 'menu':
            assert e.prepare(MENU)
        gate.trigger('idle')
    else:
        e.gate = gate
        try:
            if case == 'attribution':
                api.attribution_conflict(e, words, lambda: True)
            elif case == 'withdrawal':
                api.withdrawal_conflict(e, words, lambda: True)
            else:
                plan(words)
            raise AssertionError('Cancelled result escaped')
        except InterruptedError:
            assert e.active['interrupted'] and 'answer' not in e.active
        finally:
            e.gate = None
    returned = tick()
    prior = rows[first:]
    cleared = reset(e, api, first)
    assert gate.start <= gate.end <= cleared['finished'] and gate.start <= returned
    # The next activation is scheduled from the cancellation, not from
    # the end of forget(). Erase may overlap the whole requested pause.
    due = gate.start+gap*1_000_000
    delay = due-tick()
    if delay > 0:
        sleep(delay/1e9)
    second = len(rows)
    e.phase = 'next-plan'
    begin = tick()
    plan(t.CASES[0])
    token = e.active['ns']['got_first']
    e.phase = 'next-attribution'
    api.attribution_conflict(e, t.CASES[0], lambda: True)
    answer = tick()
    following = rows[second:]
    after = reset(e, api, second)
    assert [r['slot'] for r in following] == [0, 2]
    assert all(r['ns']['drained'] <= following[0]['ns']['reader'] for r in prior)
    return dict(case=case, gap=gap, cancelled=case != 'complete',
                signature=digest([(r['signature'], r.get('answer')) for r in prior+following]),
                cancel_ms=ms(gate.start, gate.end), returned_ms=ms(gate.start, returned),
                reset_ms=cleared['elapsed'], restored=cleared['slots'],
                fence_ms=ms(due, max(due, cleared['finished'])),
                scheduled_ms=ms(due, begin), ttft_ms=ms(begin, token),
                cancel_to_token_ms=ms(gate.start, token), first_ms=ms(due, token),
                answer_ms=ms(due, answer), following_reset_ms=after['elapsed'])


def run_arm(t, api, base, backend, arm, directory, patch_hash):
    record = dict(arm=arm, backend=backend, app=t.EXPECTED, sources=PINS,
                  patch=patch_hash, rows=[], watch={}, cases=[])
    try:
        start = tick()
        with worker(t, directory, record, base, api) as (e, guard):
            record['start_ms'] = ms(start, tick())
            record['prime'] = reset(e, api, 0, initial=True)
            assert [r['n_ctx'] for r in e._post('GET', '/slots')] == [4096]*15
            print(arm, 'prime', record['prime']['elapsed'], flush=True)
            for gap in (0, 500):
                for case in CASES:
                    guard.phase = f'{case}-{gap}'
                    row = trial(t, e, api, case, gap)
                    record['cases'].append(row)
                    print(arm, case, gap, row['restored'], row['reset_ms'], row['first_ms'],
                          row['answer_ms'], flush=True)
            t.lightweight()
        record['complete'] = True
    finally:
        write(directory/'profile.json', record)
    return record


def compare(pair, gaps=(0, 500)):
    a, b = sorted(pair, key=lambda x: x['arm'])
    assert a['arm'] == 'A' and b['arm'] == 'B' and a['complete'] and b['complete']
    keys = ('reset_ms','fence_ms','first_ms','answer_ms','following_reset_ms')
    deltas = []
    for x, y in zip(a['cases'], b['cases'], strict=True):
        assert x['case'] == y['case'] and x['gap'] == y['gap']
        assert set(y['restored']) <= set(x['restored'])
        deltas.append(dict(case=x['case'], gap=x['gap'], same=x['signature'] == y['signature'],
                           **{key: round(y[key]-x[key], 3) for key in keys}))
    groups = {}
    for gap in gaps:
        # Report in-flight cases separately from empty and already-complete gestures.
        moving = [r for r in deltas if r['gap'] == gap and r['case'] in
                  ('sent', 'token', 'attribution', 'withdrawal')]
        assert len(moving) == 4
        groups[gap] = {key: round(median(r[key] for r in moving), 3) for key in keys}
    return dict(order=''.join(r['arm'] for r in pair), same=all(r['same'] for r in deltas),
                in_flight_medians=groups, differences=deltas)


def live(t, api, engine, candidate, backend, order, patch_hash):
    t.lightweight()
    assert t.engine is engine and t.APP == engine.SERVER and t.digest(t.APP) == t.EXPECTED
    for i, expected in enumerate(t.WEIGHTS, start=1):
        assert t.digest(t.MODEL/f'gemma-4-E4B_q4_0-it-{i:05d}-of-00004.gguf') == expected
    home = Path(tempfile.mkdtemp(dir=t.LAB, prefix='retire-slots-'))
    assert home.resolve(strict=True) == home
    print(home, flush=True)
    records, pairs = [], []
    for index, arm in enumerate(order):
        path = home/f'{index}-{arm}'
        path.mkdir()
        records.append(run_arm(t, api, engine.Engine if arm == 'A' else candidate,
                               backend, arm, path, patch_hash))
        if index % 2:
            result = compare(records[-2:])
            pairs.append(result)
            print({k:v for k,v in result.items() if k != 'differences'}, flush=True)
    write(home/'summary.json', dict(backend=backend, B_minus_A=pairs))
    if not all(pair['same'] for pair in pairs):
        raise SystemExit(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--live', action='store_true')
    parser.add_argument('--diff', action='store_true')
    parser.add_argument('--backend', choices=('cpu', 'vulkan'), default='vulkan')
    parser.add_argument('--order', choices=('AB', 'BA', 'ABBA'), default='AB')
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode
            and Path(sys.executable).resolve() == ROOT/'.local/py/python.exe'):
        raise SystemExit('Use the private development interpreter with -I -B')
    for name in PINS:
        pin(name)
    assert 'desk_intent' not in sys.modules and 'desk_actions' not in sys.modules
    with patch.dict(sys.modules, {'desk_actions':SimpleNamespace(Order=Order)}):
        import desk_engine as engine
        import desk_intent as api
        assert Path(api.__file__).resolve() == ROOT/'src/desk_intent.py'
        candidate, delta = build(engine)
        patch_hash = sha256(delta.encode()).hexdigest()
        if args.diff:
            print(delta)
        verify(candidate, api)
        import transport
        transport.lightweight()
        if args.check:
            pipeline(transport, api, candidate, measured, CASES, reset, trial, compare)
        print('inert checks passed, candidate patch', patch_hash, flush=True)
        if args.live:
            with transport.owner():
                live(transport, api, engine, candidate, args.backend, args.order, patch_hash)


if __name__ == '__main__':
    main()
