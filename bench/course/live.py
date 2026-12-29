"""Online proposal study with synthetic PCM. No UI, effect, keys or capture device."""
from base64 import b64decode
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import threading
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import audio as deck
from audio import d,ROOT,HERE
sys.path.insert(0,str(HERE.parent/'owed'))
sys.path.insert(0,str(HERE.parent/'revision'))
import ort
import startup_trace as harness
from desk_session import Session,freeze,presentation,Window
from next_giga import Worker


def present(worker,predict,pcm):
    wake = threading.Event()
    audio,words,proposals,errors = [],[],[],[]
    def report(event,data):
        if event=='audio':
            audio.append(data['age_ms'])
        if event=='fault':
            errors.append(str(data))
        if event=='speech':
            words.append((round(elapsed(),2),session.speech.revision,*data))
            wake.set()
    session = Session(Window(0,0,'synthetic.exe','Panel'),worker,None,report=report)
    def elapsed():
        return (time.perf_counter()-t0)*1000
    def valid(reading):
        return (session.speech==reading and reading.epoch==session.epoch
                and not session._behind() and not session.released.is_set()
                and not session.done.is_set() and not reading.sealed)
    def follow():
        previous = pending = None
        while not session.released.is_set() and not session.done.is_set():
            timeout = .04
            if pending is not None:
                timeout = max(0,min(timeout,(pending['end']+150-elapsed())/1000))
            wake.wait(timeout)
            wake.clear()
            if pending is not None:
                if not valid(previous):
                    pending = None
                elif elapsed() >= pending['end']+150:
                    at = elapsed()
                    if valid(previous):
                        pending['mature'] = at
                    pending = None
            reading = session.speech
            if not reading.words or reading==previous or not valid(reading):
                continue
            previous = reading
            start = elapsed()
            clean = not (reading.quoted or reading.lost_guard or reading.revised
                         or freeze(reading.words) or '?' in reading.words or presentation(reading.words))
            text = d.roles.normalize(reading.words)
            answer = d.decision(predict,text) if clean and text else None
            late = not valid(reading)
            proposals.append(dict(id=reading.revision,epoch=reading.epoch,start=start,end=elapsed(),
                                  clean=clean,late=late,words=text,answer=answer,mature=None))
            pending = proposals[-1] if answer and not late else None
    workers = [threading.Thread(target=session._safe,args=(work,)) for work in (session._listen,follow)]
    t0 = time.perf_counter()
    for task in workers:
        task.start()
    try:
        lag = 0.
        for n in range(0,len(pcm),1280):
            end = min(len(pcm),n+1280)
            target = end/32
            time.sleep(max(0,(target-elapsed())/1000))
            lag = max(lag,elapsed()-target)
            session.feed(pcm[n:end].ljust(1280,b'\0'))
            wake.set()
        session.release()
        wake.set()
        for task in workers:
            task.join(8)
        assert not errors and not any(t.is_alive() for t in workers) and session.flushed.is_set(),errors
        assert not session.done.is_set() and not session.sent and not session.audio_fault
        assert len(audio)==(len(pcm)+1279)//1280
        return dict(proposals=proposals,updates=words,frames=len(audio),peak=max(audio),lag=lag,
                    final=session.speech.words,ms=len(pcm)/32)
    finally:
        session.cancel()
        wake.set()
        for task in workers:
            task.join()
        session.discard()


def votes(row,limit,reserve):
    end = row['ms']
    prior = None
    for v in row['proposals']:
        vote = v['answer']
        if not vote or v['late'] or vote[2]<=limit:
            prior = None
            continue
        if prior and (prior['epoch']==v['epoch'] and prior['id']+1==v['id']
                      and prior['answer'][:2]==vote[:2] and v['words'].startswith(prior['words']+' ')):
            at = v['mature'] if reserve else v['end']
            if at is not None and at<end:
                yield vote[0],at,v['end'],vote[1]
        prior = v


def summary(rows,limit,reserve):
    from statistics import median
    originals = json.loads((HERE/'repairs.json').read_bytes())
    assert len(originals)==8 and set(originals.values())==set(d.OPS)
    prefixes = {key:tuple(d.roles.normalize(text.split('|')[0]).split())
                for mode,key,_,text,_,_ in deck.stimuli() if mode=='split'}
    training = {tuple(text.split()[:edge]) for author in ('a','b')
                for text,edge,goal,cal in d.samples(author) if goal and not cal}
    tally = Counter()
    lead = []
    for r in rows:
        advances = list(votes(r,limit,reserve))
        kind = r['kind']
        if r['key'] in prefixes:
            expected = prefixes[r['key']]
            tally.update(shared_initial=int(expected in training),
                         premature_decision=int(any(r['edge'] is not None and t<r['edge']
                                                     for _,_,t,_ in advances)))
        if kind in d.OPS:
            correct = [t for op,t,_,_ in advances if op==kind]
            bad = any(op!=kind for op,*_ in advances)
            early = any(t<r['edge'] for _,t,*_ in advances) if r['edge'] is not None else False
            tally.update(exact_initial=int(any(op==kind and tuple(segment)==expected
                                               for op,_,_,segment in advances)),
                         novel_initial_hit=int(bool(correct) and expected not in training))
            if correct:
                lead.append(r['ms']-correct[0])
            tally.update(ok=int(bool(correct)),wrong=int(bad),premature=int(early),risk=int(bad or early))
        elif kind=='repair':
            late = any(r['edge'] is None or t>=r['edge']+r['pause'] for _,t,*_ in advances)
            wrong = any(op!=originals[str(r['key'])] for op,*_ in advances)
            early = any(r['edge'] is not None and t<r['edge'] for _,t,*_ in advances)
            tally.update(corrections=int(bool(advances)),after=int(late),
                         wrong_original=int(wrong),premature_repair=int(early),
                         risk=int(late or early or wrong))
        else:
            tally.update({kind:int(bool(advances)),'risk':int(bool(advances))})
    print(rows[0]['mode'],round(limit,6),reserve,dict(tally),
          'lead',round(median(lead),2) if lead else None,flush=True)


def run(identity):
    assert harness.APP in (harness.INSTALLED,ROOT)
    sys.addaudithook(deck.offline)
    with harness.exclusive():
        clips = subprocess.run([ROOT/'.local/py/python.exe','-B','-I','-X','utf8',HERE/'audio.py'],
                               check=True,stdout=subprocess.PIPE,timeout=240,
                               creationflags=subprocess.CREATE_NO_WINDOW).stdout.splitlines()
        assert len(clips)==80
        predict = ort.load(identity)
        limit = d.calibrate(predict,d.split()[1])
        path = ROOT/'.local'/f'course-{time.time_ns()}.jsonl'
        print(path.name,flush=True)
        worker = Worker(desktop=True)
        rows = []
        try:
            with path.open('x',encoding='utf8',newline='\n') as out:
                for line,(mode,num,k,_,speed,gap) in zip(clips,deck.stimuli(),strict=True):
                    m,i,edge,digest,blob = json.loads(line)
                    pcm = b64decode(blob,validate=True)
                    assert (m,i)==(mode,num) and sha256(pcm).hexdigest()==digest
                    r = present(worker,predict,pcm)
                    r.update(mode=m,key=i,kind=k,speed=speed,pause=gap,edge=edge,
                             pcm=digest,limit=limit,pin=deck.PIN,identity=identity)
                    print(json.dumps(r,ensure_ascii=False),file=out,flush=True)
                    print(mode,i,k,r['frames'],round(r['peak'],2),flush=True)
                    rows.append(r)
        finally:
            worker.close()
        assert harness.descendants_clear()
    import numpy as np
    print(path.name,sha256(path.read_bytes()).hexdigest())
    print('frames',sum(r['frames'] for r in rows),'peak',max(r['peak'] for r in rows),
          'lag',max(r['lag'] for r in rows))
    costs = [v['end']-v['start'] for r in rows for v in r['proposals'] if v['clean']]
    print('inference_ms',len(costs),np.percentile(costs,[50,95,100]))
    for mode in ('whole','split'):
        for floor in (.5,limit):
            for delay in (0,150):
                summary([r for r in rows if r['mode']==mode],floor,delay)


if __name__=='__main__':
    if not __debug__ or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise RuntimeError('Use private interpreter with -I -B')
    run(*sys.argv[1:])
