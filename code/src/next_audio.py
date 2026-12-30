"""Packet ingress for the Next host. No microphone is opened on import."""
from collections import deque
from queue import Empty
from threading import Condition
from time import monotonic, perf_counter
from weakref import ref


FRAME_SAMPLES = 640
MAX_FRAMES = 30
MAX_AGE = .85
ERRORS = {
    'overflow': 'Переполнилась очередь звука',
    'stale': 'Устарел блок звука',
    'device': 'Проверь микрофон в Windows',
    'device_overflow': 'Микрофон пропустил часть звука',
    'packet': 'Неполный блок звука',
}


class Ingress:
    """Keep the original limits and cancel the whole gesture on lost context."""
    def __init__(self, session):
        self._session = ref(session)
        self._queue = deque()
        self._ready = Condition()
        session.audio_fault = ''

    def fail(self, code):
        session = self._session()
        if session is not None and not session.done.is_set() and not session.audio_fault:
            session.audio_fault = code
            session.cancel(ERRORS[code])
            self.discard()
            session.report('audio_fault', code)

    def put(self, pcm):
        # Called by WASAPI or by a synthetic producer. Never wait for
        # decoder, model, UI observation or queue space.
        session = self._session()
        if session is None or session.released.is_set() or session.done.is_set():
            return
        if not pcm or len(pcm) % 2 or len(pcm) > 2 * FRAME_SAMPLES:
            self.fail('packet')
            return
        received, start = monotonic(), perf_counter()
        with self._ready:
            if session.released.is_set() or session.done.is_set():
                return
            if len(self._queue) >= MAX_FRAMES:
                fault = 'overflow'
            elif self._queue and start - self._queue[0][1] > MAX_AGE:
                fault = 'stale'
            else:
                self._queue.append((received, start, pcm))
                self._ready.notify()
                return
        self.fail(fault)

    def get(self, timeout=None):
        session = self._session()
        if session is None:
            raise Empty
        with self._ready:
            if not self._queue and not session.done.is_set():
                self._ready.wait(timeout)
            if not self._queue or session.done.is_set():
                raise Empty
            depth = len(self._queue)
            received, start, pcm = self._queue.popleft()
        age = perf_counter()-start
        if age > MAX_AGE:
            self.fail('stale')
        session.report('audio', dict(age_ms=1000*age, depth=depth))
        if session.done.is_set():
            raise Empty
        return received, pcm

    def empty(self):
        with self._ready:
            return not self._queue

    def discard(self):
        with self._ready:
            self._queue.clear()
            self._ready.notify_all()


def record(session):
    """Only capture during an active gesture. A drop invalidates the session."""
    from audio import device_lock, microphone, sd

    def callback(data, frames, timing, status):
        if session.released.is_set():
            raise sd.CallbackAbort
        if status:
            session.frames.fail('device_overflow' if status.input_overflow else 'device')
            raise sd.CallbackAbort
        if frames != FRAME_SAMPLES or len(data) != 2 * frames:
            session.frames.fail('packet')
            raise sd.CallbackAbort
        session.feed(bytes(data))
        if session.released.is_set():
            raise sd.CallbackAbort

    try:
        with device_lock:
            if session.released.is_set():
                return
            stream = sd.RawInputStream(device=microphone(''), samplerate=16000, channels=1,
                                       dtype='int16', blocksize=FRAME_SAMPLES, latency='low',
                                       callback=callback, extra_settings=sd.WasapiSettings(auto_convert=True))
            try:
                if session.released.is_set():
                    return
                stream.start()
                while not session.released.wait(.04):
                    if not stream.active and not session.released.is_set():
                        session.frames.fail('device')
                        break
                stream.abort()
            finally:
                stream.close()
    except Exception:
        if not session.released.is_set():
            session.frames.fail('device')
