"""Whole new speech through the installed listener. No UI, audio device or actions."""
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path
import random
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SEED = 434227
KINDS = ('visit','self','ask','show')


def offline(event,args):
    if event in ('socket.connect','socket.sendto','socket.getaddrinfo'):
        raise OSError('Offline experiment')


def jobs(pin):
    raw = (HERE/'held.jsonl').read_bytes().replace(b'\r\n',b'\n')
    assert sha256(raw).hexdigest()==pin
    rows = [json.loads(s) for s in raw.splitlines()]
    assert len(rows)==len(set(r['text'] for r in rows))==48
    rng = random.Random(SEED)
    todo = []
    for group in KINDS:
        indexes = [i for i,r in enumerate(rows) if r['kind']==group]
        assert len(indexes)==12
        rng.shuffle(indexes)
        for i,speed in zip(indexes,[.86,.94,1.04,1.13]*3,strict=True):
            todo.append((i,rows[i]['text'],group,speed))
    rng.shuffle(todo)
    return todo


def synth(pin):
    import audioop
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    ort.set_seed(SEED)
    voice = PiperVoice.load(str(ROOT/'.local/voice.onnx'))
    for i,text,_,speed in jobs(pin):
        config = SynthesisConfig(length_scale=speed)
        pcm = b''.join(c.audio_int16_bytes for c in voice.synthesize(text,config))
        pcm = audioop.ratecv(pcm,2,1,voice.config.sample_rate,16000,None)[0]
        active = [p for p in range(0,len(pcm),320) if audioop.rms(pcm[p:p+320],2)>100]
        clip = pcm[active[0]:active[-1]+320]
        print(json.dumps([i,b64encode(clip).decode('ascii')]),flush=True)


def play(worker,clip):
    from desk_session import Session
    from desk_access import Window
    audio,words = [],[]
    def report(event,data):
        if event=='audio':
            audio.append(data['age_ms'])
        if event=='speech':
            words.append((round(1000*(time.monotonic()-start),2),*data))
    session = Session(Window(0,0,'synthetic.exe','Panel'),worker,None,report=report)
    listener = threading.Thread(target=session._safe,args=(session._listen,))
    start = time.monotonic()
    listener.start()
    try:
        late = 0.
        for n in range(0,len(clip),1280):
            end = min(len(clip),n+1280)
            deadline = start+end/32000
            time.sleep(max(0,deadline-time.monotonic()))
            late = max(late,time.monotonic()-deadline)
            session.feed(clip[n:end].ljust(1280,b'\0'))
        session.release()
        listener.join(8)
        assert not listener.is_alive() and not session.done.is_set() and session.flushed.is_set()
        assert len(audio)==(len(clip)+1279)//1280 and not session.audio_fault
        speech = session.speech
        return dict(frames=len(audio),peak=max(audio),lag=1000*late,ms=len(clip)/32,
                    text=speech.words,other=speech.alternate,blocked=speech.lost_guard,
                    ready=speech.epoch==session.epoch and speech.sealed,updates=words)
    finally:
        session.cancel()
        listener.join()
        session.discard()


def capture(pin):
    sys.path.insert(0,str(HERE.parent/'revision'))
    from startup_trace import exclusive,descendants_clear,INSTALLED,APP
    from next_giga import Worker
    import desk_session
    assert (APP==INSTALLED and Path(desk_session.__file__).resolve().is_relative_to(APP)
            and sha256((APP/'src/desk_session.py').read_bytes()).hexdigest()==SESSION)
    with exclusive():
        render = subprocess.run([ROOT/'.local/py/python.exe','-B','-I','-X','utf8',__file__,'synth',pin],
                                check=True,stdout=subprocess.PIPE,timeout=240,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        clips = render.stdout.splitlines()
        assert len(clips)==48
        path = ROOT/'.local'/f'owed-{time.time_ns()}.jsonl'
        print(path.name,flush=True)
        worker = Worker(desktop=True)
        try:
            with path.open('x',encoding='utf8',newline='\n') as out:
                for line,(index,_,_,rate) in zip(clips,jobs(pin),strict=True):
                    i,payload = json.loads(line)
                    assert i==index
                    clip = b64decode(payload,validate=True)
                    record = play(worker,clip)
                    record.update(index=i,rate=rate,pcm=sha256(clip).hexdigest(),pin=pin)
                    print(json.dumps(record,ensure_ascii=False),file=out,flush=True)
                    print(i,record['frames'],round(record['peak'],2),flush=True)
        finally:
            worker.close()
        assert descendants_clear()
        print(path.name,sha256(path.read_bytes()).hexdigest())


if __name__ == '__main__':
    if not __debug__ or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise RuntimeError('Use private interpreter with -I -B')
    sys.addaudithook(offline)
    mode,pin = sys.argv[1:]
    if mode=='synth':
        assert Path(sys.executable).resolve()==ROOT/'.local/py/python.exe'
        synth(pin)
    else:
        assert mode=='capture'
        SESSION = '80b29c5f93758f6a540f7b205111c58ae672f59e80b1905e28b255c5c866dbe3'
        capture(pin)
