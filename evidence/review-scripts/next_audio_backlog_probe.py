"""Imperio Next synthetic audio backlog probe. Never open devices or attach to windows."""
import json, time, sys
from queue import Queue
from next_clips import phrase
import next_core as core
from next_giga import Worker
from time import monotonic as now
from speech import Decoder as Vosk
import psutil
class Sink:
    def focused(self):return True
    def observe(self):return 0
    def perform(self,op,delta,before,valid):
        return 0
class TracedQueue(Queue):
    def get(self,*a,**kw):
        ts,pcm=super().get(*a,**kw)
        ages.append(round((now()-ts)*1000))
        return ts,pcm
class TimedVosk(Vosk):
    def __init__(self,*a):
        t=now()
        super().__init__(*a)
        vosk.append(('create',round((now()-t)*1000)))
    def feed(self,*a):
        t=now()
        z=super().feed(*a)
        vosk.append(('feed',round((now()-t)*1000),z))
        return z
orig = Worker.exchange
def timed(self,n,pcm=b''):
    t=now()
    word=orig(self,n,pcm)
    if n>0:latency.append(round((now()-t)*1000))
    return word
Worker.exchange=timed
core.Decoder=TimedVosk
cases=['Прокрути в самый низ','Прокрути страницу в самый низ','Переключись на другую вкладку','Листай вниз','Прокрути вниз','Прокрути в самый низ']
if psutil.virtual_memory().available < 4*1024**3:sys.exit('RAM margin')
samples=[phrase(x)+bytes(32*1360) for x in cases]
m=core.Models(giga=True)
try:
    for source,data in zip(cases,samples):
        ages=[];latency=[];vosk=[];effects=[];speech=[]
        def report(k,v):
            if k=='speech':speech.append([round((now()-start)*1000),*v])
            if k in ('effect','error'):effects.append((k,v))
        s=core.Session(Sink(),m,report)
        s.frames=TracedQueue(30)
        start=now()
        s.begin()
        for i in range(0,len(data),1280):
            if s.done.is_set():break
            time.sleep(max(0,start+(i+1280)/32000-now()))
            s.feed(data[i:i+1280])
        s.release()
        if not s.done.wait(4):s.cancel()
        time.sleep(.15)
        print(json.dumps(dict(source=source,peak_age_ms=max(ages or [0]),peak_ipc_decode_ms=max(latency or [0]),vosk=vosk,speech=speech,events=effects,error=s.error),ensure_ascii=False),flush=True)
finally: m.close()
