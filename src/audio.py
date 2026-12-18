"""Audio I/O and decoding run outside the GUI event loop."""
from queue import Queue, Empty, Full
from threading import Event, Thread
import time
import audioop
from threading import Lock
from contextlib import contextmanager
import sounddevice as sd
from speech import Model, Decoder

device_lock=Lock()

def inputs(refresh=False):
    if refresh:
        if not device_lock.acquire(False):
            raise RuntimeError('Microphone busy')
        try:
            sd._terminate()
            sd._initialize()
        finally:
            device_lock.release()
    api=next(a for a in sd.query_hostapis() if a['name']=='Windows WASAPI')
    return [(i,sd.query_devices(i)['name'],i==api['default_input_device']) for i in api['devices']
            if sd.query_devices(i)['max_input_channels']]

def microphone(name):
    items=[i for i,n,default in inputs() if (n==name if name else default)]
    if len(items)!=1:
        raise RuntimeError('Input unavailable')
    return items[0]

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
        self.mode = ''
        self.direct = False
        self.draft = self.goal = ''
        self.observed = 0
        self.early_review = False
        self.speculated = False
        self.navigation_approved = Event()
        self.rechecked = False
        self.check_word = False
        self.finished = Event()
        self.engine = self.marker = self.grounder = None
        self.failed = False
        self.level = self.quiet = 0
        self.stream_final=self.beam_final=''
        self.started=time.perf_counter()
        self.trace=[]
        self.diagnostic=False
        self.device=''
        self.opened=False
        self.transcript_revision=0
        self.prefix_audio=None

    def mark(self,event,**data):
        if self.fixture is not None or (self.diagnostic and len(self.trace)<1000):
            self.trace.append(dict(ms=round(1000*(time.perf_counter()-self.started)),event=event,**data))

    def start(self):
        Thread(target=self.capture, daemon=True).start()
        Thread(target=self.decode, daemon=True).start()
        if self.mode:
            Thread(target=self.prepare_speech,daemon=True).start()

    def prepare_speech(self):
        from residency import pool
        try:
            if not self.cancel.is_set():
                pool.speech()
        except Exception:
            pass  # Decode retries synchronously and reports errors.

    def abort(self):
        self.cancel.set()
        self.mark('cancel')
        self.stop.set()
        self.prefix_audio=None
        self.finished.set()
        # The session owns the one-shot visual worker. The shared FLM
        # process belongs to the pool, even while a request is running.
        if self.grounder and self.grounder.poll() is None:
            self.grounder.terminate()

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
                self.signals.ready.emit(self)
                start = time.monotonic()
                for i in range(0,len(self.fixture),1280):
                    if self.stop.wait(start+(i+1280)/32000-time.monotonic()):
                        break
                    self.frames.put_nowait(self.fixture[i:i+1280])
                self.stop.set()
            else:
                with device_lock:
                    if self.stop.is_set():
                        return
                    index=microphone(self.device)
                    stream=sd.RawInputStream(device=index,extra_settings=sd.WasapiSettings(auto_convert=True),
                        latency='low',samplerate=16000,channels=1,dtype='int16',blocksize=640,callback=self.callback)
                    try:
                        if not self.stop.is_set():
                            stream.start()
                            self.opened=True
                            self.mark('mic_open')
                            self.signals.ready.emit(self)
                            until=time.monotonic()+30
                            while not self.stop.wait(.07):
                                if not stream.active:
                                    raise RuntimeError('Device lost')
                                if time.monotonic()>=until:
                                    self.abort()
                                    self.signals.error.emit(self,'Time limit reached')
                                    break
                            stream.abort()
                    finally:
                        self.opened=False
                        stream.close()
        except Exception:
            self.failed = True
            self.stop.set()
        finally:
            self.mark('capture_end')
            self.done.set()

    def decode(self):
        try:
            decoder = Decoder(self.model,self.free)
            pcm=bytearray()
            while not self.cancel.is_set():
                try:
                    frame = self.frames.get(timeout=.02)
                except Empty:
                    if not self.done.is_set() or not self.frames.empty():
                        continue
                    if self.failed:
                        raise RuntimeError()
                    self.prefix_audio=None
                    text=decoder.feed(None)
                    if self.mode and not self.cancel.is_set():
                        from residency import pool
                        revision=pool.speech()
                        self.mark('revision_start')
                        self.stream_final=streaming_final=text
                        self.beam_final=base=text=revision.decode(pcm,self.model.lang)
                        self.mark('revision_end')
                        if self.mode in ('live','test') and self.model.lang=='ru':
                            from reconcile import navigation_speech
                            text=navigation_speech(base,streaming_final)
                        if self.mode=='live':
                            from reconcile import preserve_veto
                            text,self.check_word=preserve_veto(base,streaming_final,text)
                        if (self.mode=='agent' and not self.cancel.is_set()
                                and self.speculated and self.draft==streaming_final and text):
                            from agent import equivalent
                            if not equivalent(text,streaming_final):
                                # A different full-clip decode must independently corroborate Vosk.
                                greedy=revision.decode(pcm,self.model.lang,beam=1)
                                if equivalent(greedy,streaming_final):
                                    text=greedy
                        if (self.mode=='agent' and self.model.lang=='ru' and len(pcm)<=224000
                                and not self.cancel.is_set()):
                            from reconcile import SMALL,reconcile
                            if (SMALL/'model.bin').is_file():
                                def extra():
                                    self.rechecked=True
                                    return pool.speech(followup=True).decode(pcm,'ru')
                                try:
                                    from reconcile import split_noun
                                    # Greedy may have copied the stream. Require the independent beam pass.
                                    resolved=split_noun(base,streaming_final,extra)
                                    if resolved:
                                        self.check_word=True
                                        text=resolved
                                    elif self.navigation_approved.is_set():
                                        text=reconcile(text,streaming_final,extra)
                                except Exception:
                                    pass  # Keep the original full pass if the optional model fails.
                        if self.mode=='agent':
                            from reconcile import preserve_veto
                            text,self.check_word=preserve_veto(base,streaming_final,text,self.check_word)
                    self.signals.words.emit(self,text,True)
                    return
                if self.mode:
                    pcm.extend(frame)
                    if self.early_review and self.mode in ('agent','live'):
                        self.prefix_audio=pcm if len(pcm)<=(384000 if self.mode=='live' else 160000) else None
                self.level = audioop.rms(frame,2)
                self.quiet = self.quiet+1 if self.level<100 else 0
                self.signals.words.emit(self,decoder.feed(frame),False)
        except Exception:
            self.abort()
            self.signals.error.emit(self,'Audio unavailable or interrupted')
