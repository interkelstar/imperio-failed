"""Serialized load, recovery, slot erasure and idle release outside Qt."""
from queue import Queue
from threading import Event, Lock, Thread

from desk_engine import Engine
from desk_intent import PRIME
from next_giga import Worker
from next_relevance import Encoder, Retrieval


class Resident:
    def __init__(self):
        self.worker = self.engine = self.retrieval = None
        self.queue = Queue()
        self.status = Queue()
        self.ready = Event()
        self.quit = Event()
        self.lock = Lock()
        self.desired = None
        self.backend = None
        self.thread = Thread(target=self._run, name='Imperio models')
        self.thread.start()

    def request(self, active, backend='auto'):
        with self.lock:
            self.ready.clear()
            self.desired = object()
            self.queue.put((self.desired, active, backend))

    def erase(self):
        self.queue.put(None)

    def available(self):
        engine = self.engine
        return (engine is not None and engine.proc is not None
                and engine.proc.poll() is None and self.retrieval is not None)

    def need(self, cancelled):
        while not self.ready.wait(.04):
            if self.quit.is_set() or cancelled():
                raise InterruptedError
        if not self.available():
            raise RuntimeError('Model unavailable')
        return self.engine, self.retrieval

    def _off(self):
        if self.engine:
            self.engine.close()
        self.retrieval = self.engine = None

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
                    continue
                token, load, backend = request
                if token is not self.desired:
                    continue
                try:
                    if not self.worker or self.worker.proc.poll() is not None:
                        if self.worker:
                            self.worker.close()
                        self.worker = Worker(cancelled=self.quit.is_set, desktop=True)
                        self.status.put(('asr', ''))
                    if self.quit.is_set():
                        break
                    if not load:
                        self._off()
                        state = ('off', '')
                    else:
                        if not self.available() or self.backend != backend:
                            self._off()
                            self.engine = Engine(backend=backend, cancelled=self.quit.is_set)
                            self.engine.prime(PRIME)
                            # Do not initialize a large native ORT session on
                            # an audio turn, especially during rapid replacement.
                            retrieval = Retrieval()
                            retrieval.comparison = Encoder()
                            self.retrieval = retrieval
                            del retrieval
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
            self._off()
            if self.worker:
                self.worker.close()

    def interrupt(self):
        self.quit.set()
        self.queue.put(None)

    def close(self):
        self.interrupt()
        self.thread.join()
