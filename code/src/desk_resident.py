"""One owner for cold start, recovery, slot erasure and idle release outside Qt."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import os
from queue import Queue
from threading import Event, Lock, Thread

from desk_engine import Engine
from desk_intent import PRIME
from next_giga import Worker

# The desktop loads its CPU encoders before starting worker threads.
# NumPy's BLAS pools reserve hundreds of MiB even for tiny dot products.
# Keep ONNX Runtime's own inference threads and the caller's environment.
_blas = os.environ.get('OPENBLAS_NUM_THREADS')
os.environ['OPENBLAS_NUM_THREADS'] = '1'
try:
    from next_relevance import Encoder, Retrieval
finally:
    if _blas is None:
        os.environ.pop('OPENBLAS_NUM_THREADS', None)
    else:
        os.environ['OPENBLAS_NUM_THREADS'] = _blas
    del _blas


def screen_models():
    retrieval = Retrieval()
    retrieval.comparison = Encoder()
    # These two tokenizers have different normalization, padding, added
    # tokens and limits. Only share the identical, read-only Unigram core.
    # Compare serialized models once before publication to any consumer.
    primary = retrieval.tokens.model
    secondary = retrieval.comparison.tokens.model
    if type(primary) is type(secondary) and primary.__getstate__() == secondary.__getstate__():
        retrieval.comparison.tokens.model = primary
    return retrieval


class Resident:
    def __init__(self):
        self.worker = self.engine = self.retrieval = None
        self.queue = Queue()
        self.status = Queue()
        self.ready = Event()
        self.clean = Event()
        self.clean.set()
        self.pending_erase = 0
        self.quit = Event()
        self.lock = Lock()
        self.desired = None
        self.backend = None
        self.thread = Thread(target=self._run, name='Imperio models')
        self.thread.start()

    def request(self, active, backend='auto', *, waking=False):
        with self.lock:
            self.ready.clear()
            self.desired = object()
            # A decoder replaced while a wake was in the queue is a recovery.
            # Only the speech-ready pair at request time can take the shortcut.
            warm = (self.worker, self.retrieval) if active and waking else None
            self.queue.put((self.desired, active, backend, warm))

    def erase(self):
        # A new capture may start before the old gesture drains. Keep its
        # ASR live but fence all access to the previous model contexts.
        with self.lock:
            self.pending_erase += 1
            self.clean.clear()
            self.queue.put(None)

    def available(self):
        engine = self.engine
        return (engine is not None and engine.proc is not None
                and engine.proc.poll() is None and self.retrieval is not None)

    def need(self, cancelled):
        while True:
            if self.quit.is_set() or cancelled():
                raise InterruptedError
            if not self.ready.wait(.04) or not self.clean.wait(.04):
                continue
            with self.lock:
                if self.quit.is_set() or cancelled():
                    raise InterruptedError
                if self.pending_erase or not self.ready.is_set():
                    continue
                if not self.available():
                    raise RuntimeError('Model unavailable')
                return self.engine, self.retrieval

    def _off(self):
        if self.engine:
            self.engine.close()
        self.engine = None

    def _language(self, backend, cancelled, *, waking=False):
        engine = Engine(backend=backend, cancelled=cancelled)
        try:
            if waking and engine.backend == 'vulkan':
                engine.prime(PRIME, waking=True)
            else:
                engine.prime(PRIME)
            return engine
        except BaseException:
            engine.close()
            raise

    def _publish_speech(self, worker):
        # Until publication the cold futures or the recovery path own
        # the child, including cleanup if shutdown wins this race.
        with self.lock:
            if self.quit.is_set():
                raise InterruptedError
            self.worker = worker
            self.status.put(('asr', ''))

    def _retire_speech(self):
        worker, self.worker = self.worker, None
        if worker:
            worker.close()

    def _recover_speech(self):
        if self.quit.is_set():
            raise InterruptedError
        if self.worker and self.worker.proc.poll() is None:
            return
        self._retire_speech()
        if self.quit.is_set():
            raise InterruptedError
        worker = Worker(cancelled=self.quit.is_set, desktop=True)
        try:
            self._publish_speech(worker)
        except BaseException:
            worker.close()
            raise

    def _cold(self, backend):
        # Overlap only disjoint native processes, once. Keep ORT imports on
        # the owner thread before the first capture-enabled notification.
        interrupt = Event()
        def cancelled():
            return self.quit.is_set() or interrupt.is_set()
        with ThreadPoolExecutor(2, thread_name_prefix='Imperio cold start') as pool:
            pending = []
            try:
                pending.append(pool.submit(self._language, backend, cancelled))
                pending.append(pool.submit(Worker, cancelled=cancelled, desktop=True))
                self.retrieval = screen_models()
                if cancelled():
                    raise InterruptedError
                speech = pending[-1].result()
                if cancelled():
                    raise InterruptedError
                self._publish_speech(speech)
                pending.pop()
            except BaseException:
                interrupt.set()
                # Both processes may already exist when the encoder fails.
                # Neither result belongs to the resident until published.
                with ExitStack() as cleanup:
                    for future in pending:
                        try:
                            orphan = future.result()
                        except Exception:
                            continue
                        cleanup.callback(orphan.close)
                raise
            # Keep the speech-ready tier available on a language failure.
            self.engine = pending[0].result()
            self.backend = backend

    def _run(self):
        try:
            while not self.quit.is_set():
                request = self.queue.get()
                if self.quit.is_set():
                    break
                if request is None:
                    try:
                        if self.available():
                            self.engine.forget()
                    except Exception:
                        self._off()
                        self.status.put(('error', 'Перезапустите локальную модель'))
                    finally:
                        with self.lock:
                            self.pending_erase -= 1
                            if not self.pending_erase:
                                self.clean.set()
                    continue
                token, load, backend, warm = request
                if token is not self.desired:
                    continue
                try:
                    if load and self.retrieval is None and self.worker is None and self.engine is None:
                        self._cold(backend)
                    if self.quit.is_set():
                        break
                    # Encoding sessions are part of the speech-ready tier.
                    # Initializing ORT during a wake can block Python audio
                    # callbacks for close to a second even on another thread.
                    if self.retrieval is None:
                        self.retrieval = screen_models()
                    self._recover_speech()
                    if self.quit.is_set():
                        break
                    if not load:
                        self._off()
                        state = ('off', '')
                    else:
                        if not self.available() or self.backend != backend:
                            resume = (warm is not None and self.engine is None and self.worker is not None
                                      and self.worker is warm[0] and self.retrieval is warm[1]
                                      and self.backend in (None, backend))
                            self._off()
                            self.engine = self._language(backend, self.quit.is_set, waking=resume)
                            self.backend = backend
                        state = ('ready', self.engine.backend.upper())
                except Exception:
                    self._off()
                    state = ('error', 'Не удалось подготовить локальную модель')
                with self.lock:
                    if token is self.desired and not self.quit.is_set():
                        self.status.put(state)
                        self.ready.set()
        finally:
            try:
                self._off()
            finally:
                self.retrieval = None
                self._retire_speech()

    def interrupt(self):
        with self.lock:
            self.quit.set()
            self.queue.put(None)

    def close(self):
        self.interrupt()
        self.thread.join()
