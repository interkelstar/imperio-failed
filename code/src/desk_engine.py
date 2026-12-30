"""Private local text inference. Model output has no execution authority."""
import http.client
from contextlib import contextmanager
import json
import os
from pathlib import Path
from queue import Empty, SimpleQueue
import secrets
import socket
import subprocess
from threading import Event, Lock, Thread
from time import perf_counter as monotonic, sleep

import psutil
from next_child import keep_child_local

ROOT = Path(__file__).resolve().parents[1] / '.local' / 'desk-engine'
SERVER = ROOT/'signed/llama-app.exe'
MODELS = {'e4': 'gemma-4-E4B_q4_0-it-00001-of-00004.gguf'}
BACKENDS = ('auto', 'cpu', 'vulkan')
LOOPBACK = '127.0.0.1'
CONTEXT = 4096
CHECK_BUDGET = 6144


def _environment(token):
    # Do not inherit server options, tracing, tool settings or credentials.
    env = {k: v for k, v in os.environ.items()
           if k.upper() in ('SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'NUMBER_OF_PROCESSORS',
                            'LOCALAPPDATA', 'USERPROFILE', 'PROCESSOR_ARCHITECTURE')}
    env.update(PATH=str(Path(env['SYSTEMROOT'])/'System32'), LLAMA_API_KEY=token,
               HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
               NO_PROXY=LOOPBACK, ALL_PROXY='http://127.0.0.1:1',
               HTTP_PROXY='http://127.0.0.1:1', HTTPS_PROXY='http://127.0.0.1:1')
    return env


def _interrupt(channel):
    if channel:
        try:
            channel.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


class _BackendUnavailable(RuntimeError):
    """The local worker exited before model readiness."""


class Engine:
    """One active request. Isolate speech, observed labels and semantic checks."""

    supports_grammar = True
    _pristine = False

    def __init__(self, backend='auto', model='auto', *, cancelled=None, policy_cache=True):
        self.model = 'e4' if model == 'auto' else model
        if self.model not in MODELS or backend not in BACKENDS:
            raise ValueError('Unknown engine setting')
        self.backend = 'vulkan' if backend == 'auto' else backend
        self.proc = self._job = self._socket = self._reader = None
        self._closed = Event()
        self._cancelled = cancelled
        self._guard = Lock()
        self._lease = Lock()
        self._demand = 0
        self._epoch = 0
        self._public = ''
        self._policy = policy_cache and self.model == 'e4'
        self._checks = {}
        self._reserved = {}
        self._used = set()
        self._baseline = None
        self._changed = set()
        self._uncertain = False
        self._screen = False
        self._token = secrets.token_urlsafe(32)
        self.ms = self.ttft_ms = 0
        self.usage = {}
        with self._interruptible():
            self._files = SERVER, ROOT/'models'/MODELS[self.model]
            try:
                self._launch(*self._files)
            except _BackendUnavailable:
                if backend != 'auto' or self._stopping():
                    raise
                # Retry startup only, after the failed worker is gone. Never
                # resubmit a speech request after an inference failure.
                self.backend = 'cpu'
                self._launch(*self._files)
        self._retry_prime = backend == 'auto' and self.backend == 'vulkan'

    def _stopping(self):
        return self._closed.is_set() or (self._cancelled is not None and self._cancelled())

    @contextmanager
    def _interruptible(self):
        """Bound shutdown even in a blocking readiness poll or a long prefill."""
        if self._stopping():
            self.close()
            raise InterruptedError('Engine shutdown')
        if self._cancelled is None:
            yield
            return
        finished = Event()
        interrupted = Event()

        def watch():
            while not finished.wait(.02):
                if self._cancelled():
                    interrupted.set()
                    # The owner thread alone releases the lifetime handle.
                    # Terminating our own helper unblocks the synchronous HTTP read.
                    if self.proc is not None and self.proc.poll() is None:
                        self.proc.terminate()
                    return

        monitor = Thread(target=watch, name='Imperio model startup', daemon=True)
        monitor.start()
        try:
            yield
        finally:
            finished.set()
            monitor.join()
            if interrupted.is_set() or self._cancelled():
                self.close()
                raise InterruptedError('Engine shutdown') from None

    def _launch(self, executable, weights):
        if not (weights.is_file() and executable.is_file()):
            raise FileNotFoundError('Local inference files missing')
        with socket.socket() as sock:
            sock.bind((LOOPBACK, 0))
            self.port = sock.getsockname()[1]
        self._checks = self._check_prefixes() if self._policy else {}
        self._used = set(self._checks)
        self._baseline = None
        self._changed.clear()
        self._uncertain = False
        contexts = 3 + len(self._checks) if self._policy else 2
        shared = contexts > 5
        capacity = 2*CONTEXT+CHECK_BUDGET if shared else CONTEXT*contexts
        # The pinned b13219 build handles serve in this child. Never start
        # an updater, shared daemon or a service in a user's profile.
        args = [str(executable), 'serve', '--model', str(weights), '--alias', 'imperio',
                '--host', LOOPBACK, '--port', str(self.port),
                '--offline', '--log-disable', '--no-webui', '--no-agent',
                '--cors-origins', 'localhost', '--no-mmproj', '--reasoning', 'off',
                '--cache-ram', '0', '--no-cache-idle-slots', '--no-context-shift',
                '--parallel', str(contexts), '--threads-http', '2', '--timeout', '25',
                '--threads', '4', '--threads-batch', '4', '--poll', '0',
                '--ctx-size', str(capacity), '--fit', 'off']
        if shared:
            args += ['--kv-unified', '--kv-unified-per-slot', str(CONTEXT), '--ubatch-size', '128']
        if self.backend == 'vulkan':
            # With the target Gemma model the rolling checkpoint cache loses
            # prefix tokens on successive short updates. Keep the full local
            # attention cache in volatile memory.
            args += ['--device', 'Vulkan0', '--gpu-layers', 'all', '--swa-full']
        else:
            args += ['--device', 'none', '--gpu-layers', '0', '--no-op-offload']
            if shared:
                args.append('--swa-full')
        try:
            self.proc = subprocess.Popen(
                args, env=_environment(self._token), cwd=executable.parent,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW)
            self._job = keep_child_local(self.proc)
            deadline = monotonic() + 55
            while monotonic() < deadline:
                if self._stopping():
                    raise InterruptedError('Engine shutdown')
                if self.proc.poll() is not None:
                    raise _BackendUnavailable('Inference worker exited during startup')
                if self._listening():
                    try:
                        if self._post('GET', '/health', timeout=1).get('status') == 'ok':
                            break
                    except (OSError, http.client.HTTPException, RuntimeError):
                        pass
                sleep(.08)
            else:
                raise TimeoutError('Inference worker failed to start')
            # Never send dynamic data to an unauthenticated instance.
            conn = self._connect(3)
            try:
                conn.request('GET', '/v1/models')
                if conn.getresponse().status != 401:
                    raise RuntimeError('Private model authentication unavailable')
            finally:
                conn.close()
            marker = secrets.token_hex(16)
            rendered = self._post('POST', '/apply-template', {
                'messages': [{'role': 'user', 'content': marker}],
                'chat_template_kwargs': {'enable_thinking': False},
            })['prompt']
            if rendered.count(marker) != 1:
                raise RuntimeError('Unsupported local prompt template')
            self._head, self._tail = rendered.split(marker)
            self._static = None
            self._reserve_public()
            self._pristine = True
        except BaseException:
            self._reap()
            raise

    @staticmethod
    def _check_prefixes():
        import desk_intent as api
        return dict(enumerate((
            api.AFTER_VISIT, api.SCROLL_SOURCE, api.WITHDRAWAL, api.BYLINE,
            api.INQUIRY, api.ANSWER_PROMPT, api.LINE_PROOF, api.CURRENT_FACT,
            api.AFTER_QUESTION, api.DOCUMENT_POSITION, api.REQUESTS_EVIDENCE,
            api.RESEARCH_SCOPE), 3))

    def _reserve_public(self):
        """Size only fixed instructions on this worker. No speech or observations."""
        self._reserved = {}
        if len(self._checks) <= 2:
            return
        if getattr(self, '_static', None) is None:
            from desk_intent import ATTRIBUTION
            limits = {}
            for slot, instruction in [(2, ATTRIBUTION), *self._checks.items()]:
                prefix = self._head+instruction
                result = self._post('POST', '/tokenize', dict(
                    content=prefix, add_special=True, parse_special=True), timeout=5)
                ids = result.get('tokens') if isinstance(result, dict) else None
                if (not isinstance(ids, list) or not 0 < len(ids) <= len(prefix.encode())
                        or any(type(i) is not int or i < 0 for i in ids)):
                    raise RuntimeError('Invalid public prefix measurement')
                limits[slot] = len(ids)+32
            if max(limits.values()) > CONTEXT or sum(limits.values()) > CHECK_BUDGET:
                raise RuntimeError('Public instructions exceed local context pool')
            self._static = limits
        self._reserved = self._static.copy()

    def _route(self, slot, formatted, limit):
        """Under the lease, bound shared KV even if a partial request is cancelled."""
        if not self._reserved or slot == 0:
            return slot
        if slot in (1, 2):
            for physical, instruction in self._checks.items():
                if physical >= 5 and formatted.startswith(self._head+instruction):
                    slot = physical
                    break
        if slot == 1:
            return slot
        # Reserve full 4096-token windows for planning and scratch. Charge
        # checks one token per UTF-8 byte plus template margin and generation,
        # retaining their high-water marks until a successful public reset.
        used = self._reserved[slot]
        size = min(CONTEXT, len(formatted.encode())+limit+32)
        if size > used:
            if sum(self._reserved.values())-used+size > CHECK_BUDGET:
                return 1  # Same request, no shortening or skipped checks.
            self._reserved[slot] = size
        return slot

    def _listening(self):
        if self.proc.poll() is not None:
            return False
        try:
            return any(c.status == 'LISTEN' and tuple(c.laddr) == (LOOPBACK, self.port)
                       for c in psutil.Process(self.proc.pid).net_connections('tcp'))
        except psutil.NoSuchProcess:
            return False

    def _connect(self, timeout):
        conn = http.client.HTTPConnection(LOOPBACK, self.port, timeout=timeout)
        try:
            conn.connect()
            if not self._listening():
                raise RuntimeError('Unknown inference endpoint')
            return conn
        except BaseException:
            conn.close()
            raise

    def _request(self, conn, method, path, body):
        conn.request(method, path, None if body is None else json.dumps(body).encode(),
                     {'Authorization': 'Bearer '+self._token,
                      'Content-Type': 'application/json', 'Connection': 'close'})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError('Local inference HTTP '+str(response.status))
        return response

    def _post(self, method, path, body=None, timeout=5):
        conn = self._connect(timeout)
        try:
            with self._request(conn, method, path, body) as response:
                return json.load(response)
        finally:
            conn.close()

    def _receive(self, body, epoch, replies, abandon):
        conn = None
        try:
            conn = self._connect(20)
            with self._guard:
                if abandon.is_set() or epoch != self._epoch or self._closed.is_set():
                    raise InterruptedError
                self._socket = conn.sock
            with self._request(conn, 'POST', '/completion', body) as response:
                while not abandon.is_set() and epoch == self._epoch and not self._closed.is_set():
                    line = response.readline(262144)
                    if abandon.is_set() or epoch != self._epoch or self._closed.is_set():
                        return
                    if not line or not line.endswith(b'\n'):
                        raise RuntimeError('Incomplete inference stream')
                    if not line.startswith(b'data:'):
                        continue
                    obj = json.loads(line[5:])
                    if obj.get('error') or obj.get('truncated'):
                        raise RuntimeError('Local inference rejected input')
                    if obj.get('content'):
                        replies.put(obj['content'])
                    if obj.get('stop'):
                        # Allowlist numbers only. A server may echo request
                        # content or sampling configuration in the last frame.
                        metrics = obj.get('timings', {})
                        replies.put({k: metrics[k] for k in (
                            'prompt_n', 'cache_n', 'predicted_n', 'prompt_ms',
                            'predicted_ms', 'predicted_per_second')
                            if type(metrics.get(k)) in (int, float)})
                        return
        except Exception:
            if not abandon.is_set() and epoch == self._epoch and not self._closed.is_set():
                self._uncertain = True
            replies.put(None)
        finally:
            with self._guard:
                self._socket = None
            if conn:
                conn.close()

    def prepare(self, prompt, current=None, *, slot=1):
        """Best effort, only from an active gesture's background worker."""
        if type(slot) is not int or slot != 1 or not isinstance(prompt, str) or not prompt:
            return False
        try:
            return self._infer(prompt[:600], 0, current=current, slot=1, warm=True)
        except (InterruptedError, RuntimeError):
            return False

    def ask(self, prompt, limit=96, *, current=None, on_token=None, grammar=None,
            stop=None, prefix='', slot=0, attribution=False, withdrawal=False):
        with self._guard:
            self._demand += 1
        try:
            return self._infer(prompt, limit, current=current, on_token=on_token,
                               grammar=grammar, stop=stop, prefix=prefix, slot=slot,
                               attribution=attribution, withdrawal=withdrawal)
        finally:
            with self._guard:
                self._demand -= 1

    def _infer(self, prompt, limit, *, current=None, on_token=None, grammar=None,
               stop=None, prefix='', slot=0, warm=False, attribution=False, withdrawal=False):
        """Check the caller's revision on its own thread, including during prefill."""
        if not isinstance(prompt, str) or not 0 < len(prompt) <= 16384:
            raise ValueError('Invalid prompt length')
        if not warm and (type(limit) is not int or not 1 <= limit <= 512):
            raise ValueError('Invalid generation limit')
        if not isinstance(prefix, str) or len(prefix) > 64 or '<|' in prefix:
            raise ValueError('Invalid response prefix')
        if type(slot) is not int or slot not in (0, 1, 2, 3, 4):
            raise ValueError('Invalid context slot')
        if attribution:
            from desk_intent import ATTRIBUTION
            if (limit != 1 or slot != 2 or prefix or stop or on_token
                    or grammar != 'root ::= "A" | "B"' or not prompt.startswith(ATTRIBUTION)):
                raise ValueError('Unexpected attribution request')
        if withdrawal:
            from desk_intent import WITHDRAWAL
            if (limit != 1 or slot != 1 or prefix or stop or on_token or warm or attribution
                    or grammar != 'root ::= "A" | "B"' or not prompt.startswith(WITHDRAWAL)):
                raise ValueError('Unexpected withdrawal request')
        with self._guard:
            self._retry_prime = False
            epoch = self._epoch

        def check():
            if (self._stopping() or epoch != self._epoch or (warm and self._demand) or
                    (current is not None and not current())):
                raise InterruptedError('Inference cancelled')

        check()
        if warm:
            if not self._lease.acquire(blocking=False):
                return False
        else:
            while not self._lease.acquire(timeout=.015):
                check()
        worker = None
        abandon = Event()
        try:
            # A cancelled request can still be draining in the native socket
            # stack. Wait only on the next inference thread, never the caller
            # cancelling the previous request. Keep at most one reader alive.
            while self._reader and self._reader.is_alive():
                if warm:
                    return False
                check()
                self._reader.join(.015)
            check()
            # The first public prime may have switched workers while waiting.
            if slot in self._checks:
                if not prompt.startswith(self._checks[slot]):
                    raise ValueError('Unexpected check prefix')
            elif slot >= 3:
                slot = 1 if slot == 3 else 2
            if slot == 2 and not self._policy:
                slot = 1
            started = monotonic()
            if not warm:
                self.ms = self.ttft_ms = 0
                self.usage = {}
            # Reserve the token delimiters for the model's own template.
            clean = prompt.replace('<|', '‹|').replace('|>', '|›')
            formatted = self._head+clean+('' if warm else self._tail+prefix)
            self._pristine = False
            if not warm:
                slot = self._route(slot, formatted, limit)
            self._screen |= slot == 1
            if slot in (0, 2):
                self._changed.add(slot)
            # Mark before handing data to the reader. A cancelled request
            # may still have placed a partial suffix in the model cache.
            if slot in self._checks:
                self._used.add(slot)
            body = dict(prompt=formatted,
                        temperature=0, n_predict=limit,
                        stream=True, id_slot=slot, cache_prompt=True, seed=0)
            if grammar is not None:
                body['grammar'] = grammar
            if attribution:
                # Only test for strong counterevidence. The maximum log odds
                # on 44 direct calibration examples, rounded to three decimals.
                # No sampling or probability data outside the model worker.
                body['logit_bias'] = [['A', 4.596]]
            if withdrawal:
                # Require the same strong (~99:1) margin as attribution.
                # This veto can only stop a previously corroborated request.
                body['logit_bias'] = [['B', 4.596]]
            if stop:
                body['stop'] = [stop] if isinstance(stop, str) else list(stop)
            replies = SimpleQueue()
            worker = Thread(target=self._receive, args=(body, epoch, replies, abandon), daemon=True)
            worker.start()
            self._reader = worker
            parts = []
            while True:
                check()
                try:
                    item = replies.get(timeout=.015)
                except Empty:
                    continue
                check()
                if item is None:
                    raise RuntimeError('Local inference failed')
                if isinstance(item, dict):
                    if warm:
                        return True
                    self.ms = round(1000*(monotonic()-started))
                    self.usage = item
                    check()
                    return ''.join(parts).strip()
                if warm:
                    continue
                if not parts:
                    self.ttft_ms = round(1000*(monotonic()-started))
                    item = prefix+item
                parts.append(item)
                if on_token:
                    on_token(item)
        except InterruptedError:
            raise
        except BaseException:
            self._uncertain = True
            raise
        finally:
            if worker and worker.is_alive():
                abandon.set()
                with self._guard:
                    _interrupt(self._socket)
            self._lease.release()

    def cancel(self):
        with self._guard:
            self._epoch += 1
            _interrupt(self._socket)

    def _restore(self, prefix, *, waking=False):
        # The pinned server gates /slots/0?action=erase on a disk
        # save directory. Never enable that feature. Replacing the
        # slot by the public instruction trims all dynamic suffixes.
        # Account by physical destination before the reader starts, even
        # on cancellation. Skip only a public context known to be clean
        # on this exact worker. An idle health check still probes it.
        reuse = False
        if self._policy:
            from desk_intent import PRIME, ATTRIBUTION
            if self._baseline is not None and self._baseline is not self.proc:
                self._uncertain = True
            reuse = (self.backend == 'vulkan' and not self._uncertain
                     and self.proc is not None and self.proc.poll() is None
                     and self._baseline is self.proc and prefix == self._public == PRIME
                     and (self._screen or self._changed or self._used))
        restore = [(1, '')] if self._screen or self._uncertain else []
        if not reuse or 0 in self._changed:
            restore.append((0, prefix))
        # A new CPU worker can spend seconds per distinct prefill. Build
        # its policy contexts only on demand. This exception is impossible
        # after even a cancelled attempt at warming or asking the worker.
        if self._policy and not (self._pristine and self.backend == 'cpu'):
            # Every action needs the speaker check. Reuse the policy slot
            # instead of allocating another full attention cache. A disputed
            # browser launch still gets its own fresh scope projection.
            if not reuse or 2 in self._changed:
                restore.append((2, ATTRIBUTION if prefix == PRIME else ''))
            reset = self._checks if self._uncertain or prefix != self._public else self._used
            # A user can start speaking while the language worker is off.
            # Only on that fresh worker, populate the other public contexts
            # on first use. All reservations and subsequent erasures are
            # unchanged, including after interrupted or failed requests.
            if (waking and self.backend == 'vulkan' and self._pristine and prefix is PRIME
                    and self._baseline is None and not self._public and not self._epoch
                    and not self._uncertain and not self._screen and not self._changed
                    and self._used == set(self._checks) and self.proc is not None
                    and self.proc.poll() is None and set(self._checks) == set(range(3, 15))):
                from desk_intent import WITHDRAWAL
                if self._checks[5] == WITHDRAWAL:
                    reset = (5,)
            restore.extend((i, self._checks[i] if prefix == PRIME else '') for i in sorted(reset))
        for slot, instruction in restore:
            keep = bool(instruction)
            result = self._post('POST', '/completion', dict(
                prompt=self._head+instruction if keep else '.', n_predict=1,
                temperature=0, id_slot=slot, cache_prompt=keep), timeout=20)
            if not result.get('stop') or result.get('truncated'):
                raise RuntimeError('Slot did not clear')

    def _exited_after_disconnect(self):
        # Windows can reset the socket before the process handle signals.
        # Only observe our own child. Never force an exit to enable a retry.
        deadline = monotonic()+2
        while not self._epoch and not self._stopping():
            if self.proc.poll() is not None:
                return True
            remaining = deadline-monotonic()
            if remaining <= 0:
                return False
            sleep(min(.02, remaining))
        raise InterruptedError('Engine shutdown')

    def prime(self, prefix, *, waking=False):
        """Replace prior inputs with a static, public instruction and an empty scene."""
        with self._interruptible(), self._lease:
            if not self._closed.is_set():
                try:
                    if self._reader:
                        self._reader.join(20)
                        if self._reader.is_alive():
                            raise TimeoutError('Native inference did not stop')
                    with self._guard:
                        retry = self._retry_prime
                        self._retry_prime = False
                    if retry:
                        from desk_intent import PRIME
                        retry = (prefix is PRIME and self.proc is not None
                                 and self.proc.poll() is None and not self._epoch)
                    try:
                        self._restore(prefix, waking=waking)
                    except (ConnectionError, http.client.IncompleteRead):
                        # Only a confirmed child exit during the first static
                        # prefill can retry. Never retry an HTTP rejection,
                        # dynamic request, cancellation or erasure.
                        if not retry or not self._exited_after_disconnect():
                            raise
                        failed = True
                    else:
                        failed = retry and self.proc.poll() is not None
                    if failed:
                        self._reap()
                        if self._epoch or self._stopping():
                            raise InterruptedError('Engine shutdown')
                        self.backend = 'cpu'
                        self._token = secrets.token_urlsafe(32)
                        self._launch(*self._files)
                        if self._epoch or self._stopping():
                            raise InterruptedError('Engine shutdown')
                        self._restore(prefix)
                        if self.proc.poll() is not None:
                            raise _BackendUnavailable('CPU worker exited during initial prefill')
                    self._public = prefix
                    self._pristine = False
                    self._reserve_public()
                    self._screen = False
                    self._used.clear()
                    self._baseline = self.proc
                    self._changed.clear()
                    self._uncertain = False
                except BaseException:
                    self.close()
                    raise

    def forget(self):
        """Discard the last interaction. Call outside the input loop."""
        self.prime(self._public)

    def close(self):
        self._closed.set()
        self.cancel()
        self._reap()

    def _reap(self):
        if self.proc is not None:
            try:
                if self.proc.poll() is None:
                    self.proc.terminate()
            finally:
                if self._job:
                    self._job.Close()
                    self._job = None
                self.proc.wait(timeout=5)
                if self._reader:
                    self._reader.join(2)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
