"""Test-only Engine adapter. Scope, evidence, execution and postconditions stay in Session."""
from contextlib import ExitStack
from queue import Empty, SimpleQueue
import subprocess
import sys
from threading import Lock, Thread
from time import perf_counter_ns
from unittest.mock import patch

from abi import HERE, require
from service import get, put
from monitor import observe


ATTRIBUTION_PROBES = ('Перейди на соседнюю вкладку.',
                      'Он просил меня перейти на соседнюю вкладку.')


def attribution_setup(server, api):
    """Observe the actual Engine's positive bias on public synthetic probes only."""
    if not hasattr(api, 'attribution_conflict'):
        return None, []
    receive, settings = server._receive, []

    def observe_request(body, *args):
        settings.append(body.get('logit_bias'))
        return receive(body, *args)

    with patch.object(server, '_receive', observe_request):
        results = [api.attribution_conflict(server, text, lambda: True)
                   for text in ATTRIBUTION_PROBES]
    require(len(settings) == len(results) and all(s == settings[0] for s in settings),
            'Unexpected per-request attribution bias')
    (label, weight), = settings[0]
    require(label == 'A' and 0 < weight < 100, 'Unsupported attribution policy')
    token, = server._post('POST', '/tokenize', dict(content=label, add_special=False,
                                                   parse_special=False))['tokens']
    return (weight, token), results


class Serial:
    backend, model, supports_grammar = 'vulkan', 'e4', True

    def __init__(self, server_class, stats, *, one=False):
        from desk_engine import _environment
        import desk_intent as api
        from next_child import keep_child_local

        self.stats = stats
        self.lease, self.guard = Lock(), Lock()
        self.closed = False
        self.epoch = self.demand = 0
        self.public = api.PRIME
        self.calls = []
        self.queue = SimpleQueue()
        self.stack = ExitStack()
        # The baseline supplies only the model's real public template. It exits
        # before the worker starts. No gesture or browser exists at this point.
        with server_class('vulkan', 'e4') as server:
            head, tail = server._head, server._tail
            sample = head + self.public + 'Speech: "Синтетическая запись"' + tail + '["'
            ids = server._post('POST', '/tokenize', dict(content=sample, add_special=True,
                                                        parse_special=True))['tokens']
            checks = server._check_prefixes()
            bias, expected = attribution_setup(server, api)
        require(server.proc.poll() is not None, 'Template server did not exit')
        env = _environment('')
        env.pop('LLAMA_API_KEY')
        self.proc = subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8',
                                      str(HERE/'service.py'), '--worker'],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     cwd=HERE, env=env, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            self.stack.callback(self._reap)
            self.stack.callback(keep_child_local(self.proc).Close)
            self.reader = Thread(target=self._read, name='Synthetic local inference responses')
            self.reader.start()
            self.send(dict(cmd='begin', head=head, tail=tail, test=sample, ids=ids, bias=bias,
                           checks=checks, one=one, grammar=api.BROWSER_RULE, names=list(api.BROWSER_TOOLS)))
            phase, placement = self.receive(60)
            require(phase == 'ready', 'Unexpected startup response')
            self.stats['runtime'] = placement
            self.monitor = self.stack.enter_context(ExitStack())
            self.monitor.enter_context(observe(self.proc.pid, emit=lambda **v: stats.update(counters=v)))
            if expected:
                decisions = [api.attribution_conflict(self, text, lambda: True)
                             for text in ATTRIBUTION_PROBES]
                stats['attribution'] = dict(server=expected, direct=decisions, bias=bias[0])
                require(decisions == expected, 'Attribution probe mismatch')
        except BaseException:
            self.stack.close()
            raise

    def _read(self):
        try:
            while True:
                self.queue.put(get(self.proc.stdout))
        except Exception:
            self.queue.put(None)

    def send(self, command):
        put(self.proc.stdin, command)

    def receive(self, timeout=25):
        try:
            packet = self.queue.get(timeout=timeout)
        except Empty:
            self.closed = True
            raise TimeoutError('No model response') from None
        if packet is None:
            self.closed = True
            raise RuntimeError('Model worker exited')
        return packet

    def _reap(self):
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.wait(10)
        self.proc.stdin.close()
        if hasattr(self, 'reader') and self.reader.ident:
            self.reader.join(5)
            require(not self.reader.is_alive(), 'Stalled worker reader')
        self.proc.stdout.close()

    def cancel(self):
        with self.guard:
            self.epoch += 1

    def close(self):
        try:
            self.cancel()
            with self.lease:
                if not self.closed:
                    self.closed = True
                    # Stop polling a live PID before asking that PID to exit.
                    self.monitor.close()
                    self.send(dict(cmd='close'))
                    phase, stats = self.receive()
                    require(phase == 'closed' and self.proc.wait(10) == 0, 'Worker shutdown failure')
                    self.stats['sampler'] = stats
        finally:
            self.stack.close()

    def _exchange(self, request, check, on_token, stamp):
        check()
        self.send(request)
        interrupted = None
        while True:
            phase, payload, *extra = self.receive()
            if phase in ('valid', 'piece'):
                if interrupted is None:
                    try:
                        check()
                        if phase == 'piece':
                            stamp.setdefault('first_ns', perf_counter_ns())
                            if on_token:
                                on_token(payload)
                            check()
                    except BaseException as exc:
                        # Keep framing intact even when Session stops streaming
                        # by throwing InterruptedError from its progress callback.
                        interrupted = exc
                self.send(interrupted is None)
                continue
            require(phase in ('done', 'cancelled') and len(extra) == 1, 'Invalid worker response')
            stamp['cost'] = extra[0]
            if interrupted is not None:
                raise interrupted
            require(phase == 'done', 'Spurious cancellation')
            check()
            return payload

    def _call(self, request, current=None, on_token=None):
        warm = request['cmd'] == 'prepare'
        with self.guard:
            epoch = self.epoch
            if not warm:
                self.demand += 1
        stamp = dict(kind=request['cmd'], start_ns=perf_counter_ns(),
                     slot=request.get('query', {}).get('slot', 1 if warm else None))

        def check():
            if (self.closed or epoch != self.epoch or warm and self.demand or
                    current is not None and not current()):
                raise InterruptedError

        acquired = False
        try:
            check()
            if warm:
                acquired = self.lease.acquire(blocking=False)
                if not acquired:
                    stamp['state'] = 'busy'
                    return False
            else:
                while not self.lease.acquire(timeout=.015):
                    check()
                acquired = True
            stamp['acquired_ns'] = perf_counter_ns()
            reply = self._exchange(request, check, on_token, stamp)
            stamp['state'] = 'done'
            return reply
        except InterruptedError:
            stamp['state'] = 'cancelled'
            if warm:
                return False
            raise
        finally:
            stamp.setdefault('state', 'fault')
            stamp['end_ns'] = perf_counter_ns()
            if acquired:
                self.lease.release()
            with self.guard:
                if not warm:
                    self.demand -= 1
                self.calls.append(stamp)

    def prime(self, prefix):
        import desk_intent as api
        require(prefix == api.PRIME, 'Unexpected policy')
        self._call(dict(cmd='reset', public={0: api.PRIME, 2: getattr(api, 'ATTRIBUTION', api.SCOPE_PRIME),
                                            3: api.AFTER_VISIT, 4: api.SCROLL_SOURCE}))

    def forget(self):
        self.prime(self.public)

    def prepare(self, prompt, current=None, *, slot=1):
        if slot != 1 or not prompt:
            return False
        return self._call(dict(cmd='prepare', text=prompt[:600]), current)

    def ask(self, prompt, limit=96, *, current=None, on_token=None, grammar=None,
            stop=None, prefix='', slot=0, attribution=False):
        require(not stop and grammar and 0 < len(prompt) <= 16384 and
                0 <= len(prefix) <= 64 and '<|' not in prefix,
                'Unsupported desktop inference request')
        require(not attribution or (limit == 1 and slot == 2 and not prefix and not on_token
                                     and grammar == 'root ::= "A" | "B"'),
                'Unexpected attribution request')
        return self._call(dict(cmd='ask', query=dict(slot=slot, prompt=prompt,
                                                    grammar=grammar, limit=limit, prefix=prefix,
                                                    attribution=attribution)),
                          current, on_token)
