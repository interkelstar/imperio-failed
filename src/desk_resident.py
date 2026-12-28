"""Serialized load, recovery, slot erasure and idle release outside Qt."""
from queue import Queue
from threading import Event, Thread

from desk_engine import Engine
from desk_intent import PRIME
from next_giga import Worker
from next_relevance import Retrieval


class Resident:
    def __init__(self):
        self.worker = self.engine = self.retrieval = None
        self.queue = Queue()
        self.status = Queue()
        self.ready = Event()
        self.quit = Event()
        self.thread = Thread(target=self._run, name='Imperio models')
        self.thread.start()

    def request(self, active):
        self.ready.clear()
        self.queue.put('load' if active else 'standby')

    def need(self, cancelled):
        while not self.ready.wait(.04):
            if self.quit.is_set() or cancelled():
                raise InterruptedError
        if not self.engine or not self.retrieval:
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
                try:
                    if request == 'erase':
                        if self.engine:
                            self.engine.forget()
                        continue
                    if not self.worker or self.worker.proc.poll() is not None:
                        if self.worker:
                            self.worker.close()
                        self.worker = Worker()
                        self.status.put(('asr', ''))
                    if request == 'standby':
                        self._off()
                        self.status.put(('off', ''))
                    else:
                        if not self.engine or self.engine.proc.poll() is not None:
                            self._off()
                            self.engine = Engine()
                            self.engine.prime(PRIME)
                            self.retrieval = Retrieval()
                        self.status.put(('ready', self.engine.backend.upper()))
                except Exception:
                    self._off()
                    self.status.put(('error', 'Не удалось подготовить локальную модель'))
                finally:
                    self.ready.set()
        finally:
            self._off()
            if self.worker:
                self.worker.close()

    def close(self):
        self.quit.set()
        self.queue.put('quit')
        self.thread.join()
