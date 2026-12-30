"""Memory-only stream doubles. Exercise real request cancellation without a child."""
import json
from threading import Event
from time import perf_counter_ns as tick
from types import SimpleNamespace
from unittest.mock import patch


def check(t, api, fmt, items, measured, step, compare):
    class Loop:
        status = 200

        def __init__(self, engine):
            self.engine = engine
            self.shutdown_requested = Event()
            self.sock = self

        def shutdown(self, how):
            self.shutdown_requested.set()

        def request(self, method, path, body, headers):
            assert path == '/completion'
            row = t.LOCAL.row
            row['ns']['send'] = tick()
            payload = json.loads(body)
            self.warm = payload['n_predict'] == 0
            if self.warm:
                assert self.engine.item.header.startswith(payload['prompt'][4:])
                assert self.engine._screen and row['warm']
            elif payload.get('stream') and payload['id_slot'] == 1:
                assert payload['prompt'].startswith('head'+self.engine.item.header)
            target = str(self.engine.item.target+1)
            content = 'SelectTab"]' if payload['id_slot'] == 0 else target
            chunks = [] if self.warm else [dict(content=content)]
            chunks.append(dict(stop=True, timings=dict(prompt_n=1, cache_n=1)))
            self.chunks = iter(b'data: '+json.dumps(c).encode()+b'\n' for c in chunks)
            if getattr(t.LOCAL, 'gate', None):
                t.LOCAL.gate.trigger('sent')

        def getresponse(self):
            return self

        def readline(self, _):
            if self.warm and self.engine.hold:
                assert self.shutdown_requested.wait(2)
                return b''
            return next(self.chunks)

        def read(self):
            return b'{"stop":true}'

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            pass

        def close(self):
            pass

    class Fake(measured(t, t.engine.Engine, 'vulkan', api, 'A')):
        def _launch(self, *files):
            self.item = items[0]
            self._head, self._tail = 'head', 'tail'
            self._checks = self._check_prefixes()
            self._static = {slot: 100 for slot in (2, *self._checks)}
            self._used, self._pristine = set(self._checks), True

        def _reap(self):
            pass

        def _connect(self, timeout):
            return Loop(self)

    cases = []
    with patch.object(t.engine, 'SimpleQueue', t.Mailbox), Fake(dict(rows=[])) as e:
        e.prime(api.PRIME)
        for item in items:
            e.item = item
            for delay in (80, 'ready'):
                e.hold = delay != 'ready'
                for arm in 'ABC':
                    row = step(e, api, fmt, item, arm, delay)
                    assert row['correct'] and row['proposed_tab']
                    if arm == 'B':
                        assert row['warm_posts'] == 0
                    elif e.hold:
                        assert row['warm_posts'] == 1 and not row['warm_completed']
                    else:
                        assert row['warm_completed'] == row['warm_posts']
                        assert (row['warm_completed'] > 1) == (arm == 'C')
                    cases.append(row)
        for arm in 'AC':
            step(e, api, fmt, item, arm, 'cancel')
    assert compare(cases)['same']
    assert not compare([dict(cases[0], signature='changed'), *cases[1:]])['same']
