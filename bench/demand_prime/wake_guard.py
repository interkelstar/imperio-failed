"""Contain real Resident helpers and sample only the experiment's own processes."""
from contextlib import contextmanager, ExitStack
import os
from pathlib import Path
import subprocess
import sys
from threading import Event, Thread
from time import perf_counter as clock
from types import SimpleNamespace
from unittest.mock import patch


BLOCKED = {'desk_actions','desk_session','desk_ui','desk_keys','desk_surface','desk_access',
           'imperio_desktop','comtypes','pynput','keyboard','PySide6','sounddevice','pyaudio',
           'next_audio','soundcard','pyautogui'}


def offline(name,args):
    if name=='import' and args[0].partition('.')[0] in BLOCKED:
        raise RuntimeError('No desktop, input or capture imports')
    if name in ('socket.connect','socket.bind','socket.getaddrinfo'):
        dst = args[:2] if name=='socket.getaddrinfo' else args[1]
        if isinstance(dst,tuple) and dst[0]=='127.0.0.1' and type(dst[1]) is int:
            return
        raise OSError('Loopback only')
    if name in ('socket.sendto','socket.gethostbyname','socket.gethostbyaddr'):
        raise OSError('Offline experiment')


def reject(*args,**kwargs):
    raise RuntimeError('No decoder exchange in standby')


def initial(obs):
    m = obs.memory()
    if m['available']<=9200 or m['headroom']<=8500:
        raise RuntimeError(f'Insufficient starting reserve {m}')


class Watch:
    def __init__(self,obs,trace):
        self.obs,self.trace = obs,trace
        self.pool = self.failure = None
        self.deadline = clock()+120
        self.failed = Event()
        self.bounds = dict(available=10**9,headroom=10**9)
        self.samples = 0

    def check(self):
        if self.failed.is_set():
            raise RuntimeError('Guard stopped trial: '+self.failure)
        if self.trace.error or self.trace.external:
            raise RuntimeError('Trace or endpoint error')

    def wait(self,event,seconds):
        limit = clock()+seconds
        while not event.wait(.025):
            self.check()
            if clock()>limit or not self.pool.thread.is_alive():
                raise TimeoutError('Resident did not reach requested state')
        self.check()

    def emergency(self,reason):
        self.failure = reason
        self.failed.set()
        if self.pool:
            self.pool.interrupt()
        with self.trace.lock:
            children = list(self.trace.children)
        for _,child in reversed(children):
            if child.poll() is None:
                try:
                    child.terminate()
                except OSError:
                    if child.poll() is None:
                        raise

    def supervise(self):
        try:
            while not self.trace.stop.is_set():
                mem = self.obs.memory()
                self.samples += 1
                for k in self.bounds:
                    self.bounds[k] = min(self.bounds[k],mem[k])
                if min(self.bounds.values())<=480:
                    raise MemoryError('System memory reserve')
                if clock() > self.deadline:
                    raise TimeoutError('Arm deadline')
                self.check()
                self.trace.stop.wait(.025)
        except Exception as exc:
            self.emergency(type(exc).__name__)

    def instrument(self,stack,t,runtime,home):
        import next_child
        import win32job
        watch = self
        keep = next_child.keep_child_local
        assert t.engine.keep_child_local is keep
        spawn = subprocess.Popen
        speech = [str(t.ROOT/'.local/py/python.exe'),'-B','-X','utf8',
                  str(t.ROOT/'src/next_giga.py'),'--desktop']

        def launch(argv,**kw):
            watch.check()
            if argv==speech:
                assert not self.trace.children
                assert kw['stdin']==kw['stdout']==subprocess.PIPE and kw['stderr']==subprocess.DEVNULL
                assert kw['creationflags']==subprocess.CREATE_NO_WINDOW
                kw['env'] = {k:v for k,v in os.environ.items() if k.upper() in
                             ('SYSTEMROOT','WINDIR','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE',
                              'PATH','PATHEXT','SYSTEMDRIVE','COMSPEC')}
                kw['env'].update(HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',
                                 TRANSFORMERS_OFFLINE='1')
            else:
                t.verify(argv,kw)
                assert self.trace.children and len(self.trace.children)<5
                assert all(c.poll() is not None for _,c in self.trace.children[1:])
            kw['env'].update({k:str(home) for k in ('TEMP','TMP','APPDATA','USERPROFILE','LOCALAPPDATA')})
            return spawn(argv,**kw)

        def register(role):
            def own(child):
                job = None
                try:
                    job = keep(child)
                    key = win32job.JobObjectExtendedLimitInformation
                    limits = win32job.QueryInformationJobObject(job,key)
                    flags = win32job.JOB_OBJECT_LIMIT_ACTIVE_PROCESS | win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
                    limits['BasicLimitInformation'].update(ActiveProcessLimit=1,LimitFlags=flags)
                    win32job.SetInformationJobObject(job,key,limits)
                    read = win32job.QueryInformationJobObject(job,key)['BasicLimitInformation']
                    assert read['ActiveProcessLimit']==1 and read['LimitFlags'] & flags == flags
                    proc = t.psutil.Process(child.pid)
                    expected = Path(sys.executable) if role=='speech' else t.APP
                    assert proc.ppid()==os.getpid() and Path(proc.exe()).resolve()==expected
                    with self.trace.lock:
                        label = role+str(len(self.trace.children))
                        self.trace.children.append((label,child))
                    self.trace.log('spawn',role=label)
                    watch.check()
                    return job
                except BaseException:
                    if job:
                        job.Close()
                    if child.poll() is None:
                        child.terminate()
                    child.wait(timeout=5)
                    raise
            return own

        witness = SimpleNamespace(Process=t.Witness,NoSuchProcess=t.psutil.NoSuchProcess)
        for module,name,fn in ((runtime.Worker,'exchange',reject), (subprocess,'Popen',launch),
                              (next_child,'keep_child_local',register('speech')),
                              (t.engine,'keep_child_local',register('language')),
                              (t.engine,'psutil',witness),(t.engine,'SimpleQueue',t.Mailbox)):
            stack.enter_context(patch.object(module,name,fn))


@contextmanager
def standby(obs,t,runtime,home):
    assert obs.descendants_clear()
    obs.check_idle()
    initial(obs)
    with (home/'resources.jsonl').open('x',encoding='utf8') as journal:
        class Trace(obs.Trace):
            def log(self,event,**data):
                super().log(event,**data)
                if event!='closed' and not guard.failed.is_set():
                    mem = obs.memory()
                    if min(mem['available'],mem['headroom'])<=480:
                        guard.emergency('MemoryError')
        trace = Trace(journal)
        guard = Watch(obs,trace)
        memory = Thread(target=guard.supervise,name='Standby reserve')
        sample = Thread(target=trace.sample,name='Owned endpoint sample')
        memory.start()
        sample.start()
        try:
            with ExitStack() as stack:
                guard.instrument(stack,t,runtime,home)
                guard.pool = runtime.Resident()
                stack.callback(guard.pool.close)
                yield guard
            assert not guard.pool.thread.is_alive()
            assert guard.pool.engine is guard.pool.worker is guard.pool.retrieval is None
        finally:
            trace.stop.set()
            sample.join()
            memory.join()
            codes = {role:obs.status(p) for role,p in trace.children}
            clear = obs.descendants_clear()
            trace.log('closed',codes=codes,descendants_clear=clear,samples=trace.samples,
                      external=trace.external,error=trace.error,guard=guard.failure,
                      reserve_samples=guard.samples,minimum_mib=guard.bounds)
            guard.check()
            assert trace.samples and guard.samples and clear and None not in codes.values()
            obs.check_idle()
        assert list(codes)==['speech0','language1','language2','language3','language4']
