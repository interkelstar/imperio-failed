"""One leased FLM server and one Whisper instance, with bounded idle lifetime."""
import atexit
import threading
from contextlib import contextmanager

class Pool:
    def __init__(self,seconds=90):
        self.seconds=seconds
        self.model='qwen3.5:4b'
        self.context=4096
        self.asr='asr'
        self.guard=threading.Lock()
        self.serial=threading.Lock()
        self.asr_lock=threading.Lock()
        self.rank_lock=threading.Lock()
        self.ranker=None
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
                if not self.users and self.seconds:
                    self.timer=threading.Timer(self.seconds,self.expire)
                    self.timer.daemon=True
                    self.timer.start()

    def configure(self,p):
        if (self.model,self.context,self.asr)!=(p.planner,p.context,p.final):
            self.release()
        self.model,self.context,self.asr=p.planner,p.context,p.final
        self.seconds=p.standby
        with self.busy():
            pass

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
            self.engine=self.timer=self.revision=self.followup=self.ranker=None
        if old:
            old.close()

    def speech(self,followup=False):
        slot='followup' if followup else 'revision'
        with self.busy() as epoch, self.asr_lock:
            instance=getattr(self,slot)
            if instance is None:
                from open_speech import Revision
                from reconcile import SMALL
                instance=Revision(SMALL if followup or self.asr=='small' else None)
                with self.guard:
                    if epoch!=self.epoch:
                        raise InterruptedError()
                    setattr(self,slot,instance)
            return instance

    @contextmanager
    def lease(self,session=None,expected=None):
        with self.busy() as epoch, self.serial:
            if (epoch!=self.epoch or (expected is not None and epoch!=expected)
                    or (session and session.cancel.is_set())):
                raise InterruptedError()
            engine=self.engine
            if not engine or engine.proc.poll() is not None:
                from local_ai import Engine
                def register(starting):
                    with self.guard:
                        if epoch!=self.epoch:
                            raise InterruptedError()
                        self.engine=starting
                engine=Engine(self.model,on_start=register,context=self.context)
            # Startup can outlive a button press or an explicit unload.
            if epoch!=self.epoch or (session and session.cancel.is_set()):
                raise InterruptedError()
            if session:
                session.engine=engine
            try:
                yield engine
            finally:
                if session:
                    session.engine=None

    def labels(self,epoch):
        with self.rank_lock:
            if self.ranker is None:
                try:
                    from matching import Ranker
                    ranker=Ranker()
                except Exception:
                    ranker=False
                with self.guard:
                    if epoch!=self.epoch:
                        raise InterruptedError()
                    self.ranker=ranker
            return self.ranker

    @contextmanager
    def planner(self,session):
        # UIA, speech and label ranking can run while FLM finishes a cancelled
        # request. Only actual inference needs the serial model lease.
        with self.busy() as epoch:
            if self.engine is None or self.engine.proc.poll() is not None:
                def start():
                    try:
                        with self.lease(expected=epoch):
                            pass
                    except Exception:
                        pass  # A real request retries and reports startup errors.
                threading.Thread(target=start,daemon=True).start()
            yield Planner(self,session,epoch)

    def prime(self):
        with self.lease() as engine:
            self.labels(self.epoch)
            from effects import warm_morphology
            warm_morphology()
            revision=self.speech()
            if not getattr(revision,'primed',False):
                # Initialize the encoder and decoder on generated samples,
                # without opening an input device or dispatching a transcript.
                from array import array
                tone=array('h',([0,900,1300,900,0,-900,-1300,-900]*800)).tobytes()
                revision.decode(tone,'ru',preview=True)
                revision.primed=True
            engine.ask('Reply OK',limit=3)

class Planner:
    def __init__(self,pool,session,epoch):
        self.pool=pool
        self.session=session
        self.epoch=epoch
        self.ranker=pool.labels(epoch)

    def ask(self,*args,**kwargs):
        with self.pool.lease(self.session,expected=self.epoch) as engine:
            result=engine.ask(*args,**kwargs)
            if self.session.cancel.is_set() or self.epoch!=self.pool.epoch:
                raise InterruptedError()
            return result

    def close(self):
        with self.pool.lease(self.session,expected=self.epoch) as engine:
            engine.close()

pool=Pool()
atexit.register(pool.release)
