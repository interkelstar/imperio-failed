"""Memory-only probes. Nothing here opens a connection or starts a process."""
import json
from unittest.mock import patch


def check(t, api, measured, pair, prompts, clocks, evaluate):
    class Response:
        status = 200
        sock = None

        def __init__(self, engine):
            self.engine = engine

        def request(self, method, path, body, headers):
            assert path == '/completion'
            q = json.loads(body)
            slot = q['id_slot']
            if not q.get('stream'):
                self.engine.prefix.pop(slot, None)
                return
            warm = q['n_predict'] == 0
            ready = self.engine.prefix.get(slot) == q['prompt']
            chunks = []
            if warm:
                assert q['grammar'] == 'root ::= "."' and q['stop'] == ['.']
                self.engine.prefix[slot] = q['prompt']
                chunks.append(dict(content='', tokens=[], id_slot=-1, stop=False, tokens_predicted=0))
                chunks.append(dict(content='', tokens=[42], id_slot=-1, stop=False, tokens_predicted=1))
            else:
                answer = {0:'SelectTab"]',2:'A',5:'B'}[slot]
                if self.engine.drift and slot == 2 and ready:
                    answer = 'B'
                chunks.append(dict(content=answer, id_slot=-1, stop=False))
            fresh = 1 if ready else 18
            chunks.append(dict(stop=True, id_slot=slot, content='', tokens=[], truncated=False,
                               stop_type='word' if warm else 'limit', stopping_word='.' if warm else '',
                               tokens_predicted=1, timings=dict(prompt_n=fresh, cache_n=32-fresh, predicted_n=1)))
            if warm and self.engine.bad:
                self.engine.bad(chunks)
            self.chunks = iter(b'data: '+json.dumps(c).encode()+b'\n' for c in chunks)

        def getresponse(self):
            return self

        def readline(self, size):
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
        drift = False
        bad = None

        def _launch(self, *files):
            self._head, self._tail = 'head', 'tail'
            self._checks = self._check_prefixes()
            self._static = {slot: 100 for slot in (2, *self._checks)}
            self._used, self._pristine = set(self._checks), True
            self.prefix = {}

        def _reap(self):
            pass

        def _connect(self, timeout):
            return Response(self)

    rows = []
    with patch.object(t.engine, 'SimpleQueue', t.Mailbox), Fake(dict(rows=[], arm='A')) as e:
        e.prime(api.PRIME)
        for i, key in enumerate(('dispatch-16', 'split-21-13', 'split-33-11')):
            row = pair(e, api, key, prompts[key], bool(i % 2))
            assert row['warm'] and not row['different'] and not e.prefix
            rows.append(row)
        e.drift = True
        changed = pair(e, api, 'dispatch-16', prompts['dispatch-16'], False)
        assert changed['different'] == [2]
    for bad, key, required in (
            (lambda cs: cs[1].update(content='X'), 'text', True),
            (lambda cs: cs[-1].update(id_slot=-1), 'assigned', False),
            (lambda cs: cs[-1].update(stopping_word='X'), 'stop_match', False),
            (lambda cs: cs[-1].update(tokens_predicted=2), 'terminal', True),
            (lambda cs: cs[-1]['timings'].update(predicted_n=0), 'sampled', 1),
            (lambda cs: cs.pop(), 'terminal', False)):
        with patch.object(t.engine, 'SimpleQueue', t.Mailbox), Fake(dict(rows=[], arm='A')) as e:
            e.prime(api.PRIME)
            e.bad = bad
            try:
                pair(e, api, 'dispatch-16', prompts['dispatch-16'], True)
            except AssertionError as error:
                proof = e.record['rows'][-1]['receipt']
                assert error.args == (proof,) and proof[key] == required and e._socket is None
            else:
                raise AssertionError('Invalid prefill accepted')
    outcome = evaluate(rows, clocks)['ideal']['timing']
    assert outcome['Cirrus']['episodes'] == 11 and outcome['split-control']['episodes'] == 8
    print('Inert streams and slot checks passed')
