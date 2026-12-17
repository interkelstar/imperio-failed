"""One leased FLM server and one Whisper instance, with bounded idle lifetime."""
import atexit
import threading
from contextlib import contextmanager

class Pool:
    def __init__(self,seconds=90):
        self.seconds=seconds
        self.guard=threading.Lock()
        self.serial=threading.Lock()
        self.asr_lock=threading.Lock()
        self.engine=self.revision=self.followup=self.timer=None
        self.epoch=0
        self.users=0

    @contextmanager
    def busy(self):
        with self.guard:
            self.users+=1
            if self.timer:
                self.timer.cancel()
                self.timer=None
            generation=self.epoch
        try:
            yield generation
        finally:
            with self.guard:
                self.users-=1
                if not self.users:
                    self.timer=threading.Timer(self.seconds,self.expire)
                    self.timer.daemon=True
                    self.timer.start()

    def expire(self):
        self.release(threading.current_thread())

    def release(self,timer=None):
        with self.guard:
            if timer and (self.timer is not timer or self.users):
                return
            self.epoch+=1
            if self.timer:
                self.timer.cancel()
            old=self.engine
            self.engine=self.timer=self.revision=self.followup=None
        if old:
            old.close()

    def speech(self,followup=False):
        slot='followup' if followup else 'revision'
        with self.busy() as epoch, self.asr_lock:
            instance=getattr(self,slot)
            if instance is None:
                from open_speech import Revision
                from reconcile import SMALL
                instance=Revision(SMALL if followup else None)
                with self.guard:
                    if epoch!=self.epoch:
                        raise InterruptedError()
                    setattr(self,slot,instance)
            return instance

    @contextmanager
    def lease(self,session=None):
        with self.busy() as epoch, self.serial:
            if epoch!=self.epoch or (session and session.cancel.is_set()):
                raise InterruptedError()
            engine=self.engine
            if not engine or engine.proc.poll() is not None:
                from local_ai import Engine
                def register(starting):
                    with self.guard:
                        if epoch!=self.epoch:
                            raise InterruptedError()
                        self.engine=starting
                engine=Engine(session=session,on_start=register)
                try:
                    from matching import Ranker
                    engine.ranker=Ranker()
                except Exception:
                    engine.ranker=None  # The language model can still ground controls.
            if session:
                session.engine=engine
            try:
                yield engine
            finally:
                if session:
                    session.engine=None

    def prime(self):
        with self.lease() as engine:
            self.speech()
            engine.ask('Reply OK',limit=3)

pool=Pool()
atexit.register(pool.release)
