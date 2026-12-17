"""Audio I/O and decoding run outside the GUI event loop."""
from queue import Queue, Empty, Full
from threading import Event, Thread
import time
import sounddevice as sd
from speech import Model, Decoder

class Session:
    def __init__(self, signals, model, fixture=None, free=False):
        self.signals = signals
        self.model = model
        self.stop = Event()
        self.cancel = Event()
        self.done = Event()
        self.frames = Queue(100)
        self.fixture = fixture
        self.free = free
        self.failed = False

    def start(self):
        Thread(target=self.capture, daemon=True).start()
        Thread(target=self.decode, daemon=True).start()

    def abort(self):
        self.cancel.set()
        self.stop.set()

    def callback(self, data, count, timing, status):
        if self.stop.is_set():
            raise sd.CallbackAbort
        if status:
            self.failed = True
        try:
            self.frames.put_nowait(bytes(data))
        except Full:
            self.failed = True
            self.stop.set()
            raise sd.CallbackAbort

    def capture(self):
        try:
            if self.stop.is_set():
                return
            if self.fixture is not None:
                start = time.monotonic()
                for i in range(0,len(self.fixture),1280):
                    if self.stop.wait(start+(i+1280)/32000-time.monotonic()):
                        break
                    self.frames.put_nowait(self.fixture[i:i+1280])
                self.stop.set()
            else:
                stream = sd.RawInputStream(samplerate=16000,channels=1,dtype='int16',
                                           blocksize=640, callback=self.callback)
                try:
                    if not self.stop.is_set():
                        stream.start()
                        if not self.stop.wait(30):
                            self.abort()
                            self.signals.error.emit(self,'Time limit reached')
                        stream.abort()
                finally:
                    stream.close()
        except Exception:
            self.failed = True
        finally:
            self.done.set()

    def decode(self):
        try:
            decoder = Decoder(self.model,self.free)
            while not self.cancel.is_set():
                try:
                    frame = self.frames.get(timeout=.02)
                except Empty:
                    if not self.done.is_set() or not self.frames.empty():
                        continue
                    if self.failed:
                        raise RuntimeError()
                    self.signals.words.emit(self,decoder.feed(None),True)
                    return
                self.signals.words.emit(self,decoder.feed(frame),False)
        except Exception:
            self.abort()
            self.signals.error.emit(self,'Audio unavailable or interrupted')
