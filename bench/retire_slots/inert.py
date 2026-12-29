"""Memory-only boundary checks. No sockets, executables, desktop or model data."""
import json
from types import SimpleNamespace
from unittest.mock import patch


def verify(candidate, api):
    class Fake(candidate):
        broken = reject = False

        def _launch(self, *files):
            self.proc = SimpleNamespace(poll=lambda: None)
            self._head, self._tail = 'head', 'tail'
            self._checks = self._check_prefixes() if self._policy else {}
            self._static = {slot: 100 for slot in (2, *self._checks)} if self._policy else {}
            self._used, self._changed = set(self._checks), set()
            self._baseline, self._uncertain = None, False
            self._pristine = True
            self.cleared, self.sent = [], []

        def _reap(self):
            self.proc = None

        def _connect(self, timeout):
            raise RuntimeError('Synthetic connection failure')

        def _post(self, method, path, body, timeout):
            assert path == '/completion' and not (self._reader and self._reader.is_alive())
            self.cleared.append(body['id_slot'])
            return dict(stop=True, truncated=self.reject)

        def _receive(self, body, epoch, replies, abandon):
            slot = body['id_slot']
            marked = slot in self._changed or slot in self._used or slot == 1 and self._screen
            self.sent.append((slot, marked))
            if self.broken:
                return super()._receive(body, epoch, replies, abandon)
            replies.put('A')
            replies.put({'prompt_n': 1})

        def check(self, expected, *, prefix=None):
            self.cleared.clear()
            if prefix is None:
                self.forget()
            else:
                self.prime(prefix)
            assert self.cleared == expected, (self.cleared, expected)
            assert not self._used and not self._changed and not self._screen and not self._uncertain
            assert self._baseline is self.proc and self._reserved == self._static
            assert all(marked for _, marked in self.sent)

    for backend in ('vulkan', 'cpu'):
        with Fake(backend) as e:
            public = [0, 2, *e._checks]
            e.check(public if backend == 'vulkan' else [0], prefix=api.PRIME)
            e.cancel()
            e.check([])
            e.check([])
            assert e.prepare('synthetic menu')
            e.cancel()
            e.check([1])
            # A request cancelled before completion is still dirty.
            for slot in (0, 1, 2, 3, 4):
                try:
                    e.ask(e._checks.get(slot, '')+'fixture', slot=slot, on_token=lambda _: e.cancel())
                    raise AssertionError('Cancelled result escaped')
                except InterruptedError:
                    pass
                assert e.sent[-1] == (slot, True)
                e.check([slot])
            e.ask('x')
            e.ask('y', slot=2)
            api.withdrawal_conflict(e, 'fixture', lambda: True)
            e.check([0, 2, 5])
            # A shared KV spill dirties scratch, not the logical slot.
            e._reserved = {k: 470 for k in e._static}
            e.ask('я'*1800, slot=2)
            assert e.sent[-1] == (1, True)
            e.check([1])
            e.check(public, prefix='')
            e.check(public, prefix=api.PRIME)
            e._baseline = object()
            e.check([1, *public])
            e.broken = True
            try:
                e.ask('failed')
                raise AssertionError('Reader failure escaped')
            except RuntimeError as err:
                assert str(err) == 'Local inference failed'
            assert e._uncertain
            e.check([1, *public])
            e.broken = False
            e.ask('reject erase')
            e.reject = True
            try:
                e.forget()
                raise AssertionError('Truncated restore accepted')
            except RuntimeError as err:
                assert str(err) == 'Slot did not clear'
            assert e._closed.is_set() and e.proc is None and 0 in e._changed
        with Fake(backend, policy_cache=False) as plain:
            plain.check([0], prefix=api.PRIME)
            plain.ask('policy', slot=2)
            plain.check([1, 0])


def pipeline(t, api, candidate, measured, cases, reset, trial, compare):
    """Exercise the measurement hooks with memory-only responses before live use."""
    class Loop:
        status = 200
        sock = None

        def request(self, method, path, body, headers):
            assert path == '/completion'
            payload = json.loads(body)
            content = 'Wait"]' if payload['id_slot'] == 0 else 'A'
            self.lines = iter([b'data: '+json.dumps(dict(content=content)).encode()+b'\n',
                               b'data: {"stop":true}\n'])
            if getattr(t.LOCAL, 'gate', None):
                t.LOCAL.gate.trigger('sent')

        def getresponse(self):
            return self

        def readline(self, _):
            return next(self.lines)

        def read(self):
            return b'{"stop":true}'

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            pass

        def close(self):
            pass

    for backend in ('vulkan', 'cpu'):
        pair = []
        for arm, base in [('A', t.engine.Engine), ('B', candidate)]:
            class Simulated(measured(t, base, backend, api, arm)):
                def _launch(self, *files):
                    self.proc = SimpleNamespace(poll=lambda: None)
                    self._head, self._tail = 'head', 'tail'
                    self._checks = self._check_prefixes()
                    self._static = {slot: 100 for slot in (2, *self._checks)}
                    self._used, self._changed = set(self._checks), set()
                    self._baseline, self._uncertain = None, False
                    self._pristine = True

                def _reap(self):
                    self.proc = None

                def _connect(self, timeout):
                    return Loop()

            record = dict(arm=arm, rows=[], cases=[])
            with patch.object(t.engine, 'SimpleQueue', t.Mailbox), Simulated(record) as e:
                reset(e, api, 0, initial=True)
                for case in cases:
                    record['cases'].append(trial(t, e, api, case, 0))
            record['complete'] = True
            pair.append(record)
        assert [x['restored'] for x in pair[1]['cases']] == [[], [1], [0], [0], [2], [5], [0,2,5]]
        assert compare(pair, (0,))['same']
