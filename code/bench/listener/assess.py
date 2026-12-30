"""Causal synthetic revision replay. Does not grant or issue any action."""
import base64
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter as clock


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0]=[str(HERE),str(HERE.parent/'omni'),str(ROOT)]
from grounded import emit, timings
from fresh import Spec, recognize
import ranker


def held_rows():
    import ast
    raw=(HERE/'held.py').read_bytes()
    assert sha256(raw).hexdigest()=='a89b1568214a356174f4350669a5ae971de1425bc5084ed2a7c0dc70082b8149'
    assignment,=ast.parse(raw).body
    assert isinstance(assignment,ast.Assign) and assignment.targets[0].id=='ROWS'
    ROWS=ast.literal_eval(assignment.value)
    assert len(ROWS)==72 and Counter(x[0] for x in ROWS)==dict.fromkeys(
        ('visit','compound','repair','withdraw','ambiguous','other'),12)
    for kind,words,titles,active,target in ROWS:
        assert 3<=len(titles)<=7 and 0<=active<len(titles)
        assert words and -1<=target<len(titles) and active!=target
        assert (target>=0)==(kind in ('visit','compound','repair'))
        yield kind,words,titles,active,target


def render():
    import audioop
    import onnxruntime as ort
    from piper import PiperVoice
    ort.set_seed(61391)
    voice=PiperVoice.load(str(ROOT/'.local/voice.onnx'))
    for i,(_,text,*_) in enumerate(held_rows()):
        raw=b''.join(c.audio_int16_bytes for c in voice.synthesize(text))
        rate=round(voice.config.sample_rate*(.97,1.04,1.13,1.21)[i%4])
        wave=audioop.ratecv(raw,2,1,rate,16000,None)[0]
        active=[j for j in range(0,len(wave)-319,320) if audioop.rms(wave[j:j+320],2)>100]
        wave=wave[active[0]:active[-1]+320]
        emit(index=i,pcm=base64.b64encode(wave).decode('ascii'),digest=sha256(wave).hexdigest())


def materials(group):
    if group=='held':
        from bench.acoustic.study import child
        lines=child(HERE/'assess.py','--render').splitlines()
        for i,(row,line) in enumerate(zip(held_rows(),lines,strict=True)):
            kind,_,titles,active,target=row
            record=json.loads(line)
            pcm=base64.b64decode(record['pcm'],validate=True)
            assert i==record['index'] and sha256(pcm).hexdigest()==record['digest']
            yield Spec(f'h{i+1:02}',kind,titles,active,None if target<0 else target,
                       len(pcm)/32,record['digest'],None,None),pcm
    else:
        from current_tab import material
        yield from material(group)


def stream(spec,events,predict,limits,times):
    # A single speculative service lane. When a call ends, give only
    # the newest received text a turn. Never vote with a late output.
    from desk_session import freeze, presentation, quotation, extension
    pairs={name:[] for name in limits}
    last=None
    available=0
    sealed={}
    unfiltered={}
    skipped=late=0
    for i,(at,words,final) in enumerate(events):
        if not words:
            last=None
            continue
        start=max(at,available)
        until=min(events[i+1][0],spec.end) if not final else float('inf')
        if start>=until:
            skipped+=1
            last=None
            continue
        begin=clock()
        choice,gap,voice=predict(words,spec.titles)
        elapsed=(clock()-begin)*1000
        available=start+elapsed
        times['classify'].append(elapsed)
        if available>=until:
            late+=1
            last=None
            continue
        eligible=(choice>=0 and choice!=spec.active and not freeze(words)
                  and not quotation(words) and not presentation(words) and '?' not in words)
        score=min(gap,voice) if eligible else -float('inf')
        if final:
            sealed={name:choice if score>cut else None for name,cut in limits.items()}
            unfiltered={name:choice if choice>=0 and choice!=spec.active
                        and min(gap,voice)>cut else None for name,cut in limits.items()}
            break
        if last and last[1]==choice and extension(last[0],words):
            for name,cut in limits.items():
                if min(last[2],score)>cut:
                    pairs[name].append((choice,round(spec.end-available,2),round(until-available,2)))
        last=words,choice,score
    return dict(key=spec.key,kind=spec.kind,target=spec.target,digest=spec.digest,
                events=len(events),skipped=skipped,late=late,sealed=sealed,pairs=pairs,
                unfiltered=unfiltered)


def report(group,mode,records,times):
    hits,risks,leads,rooms=[],[],[],[]
    counts=Counter()
    for r in records:
        want=r['target']
        votes=r['pairs'][mode]
        pred=r['sealed'].get(mode)
        counts['negative' if want is None else 'visit']+=1
        counts['sealed_correct']+=int(pred==want and pred is not None)
        counts['sealed_false']+=int(pred!=want and pred is not None)
        raw=r['unfiltered'].get(mode)
        counts['raw_correct']+=int(raw==want and raw is not None)
        counts['raw_false']+=int(raw!=want and raw is not None)
        counts['raw_repair_correct']+=int(r['kind'] in ('repair','new_target')
                                          and want is not None and want==raw)
        if any(v!=want for v,*_ in votes):
            counts['risk_'+r['kind']]+=1
            risks.append(r['key'])
        elif votes:
            counts['hit_'+r['kind']]+=1
            counts['room100']+=int(max(p[2] for p in votes)>100)
            hits.append(r['key'])
            leads.append(votes[0][1])
            rooms.append(votes[0][2])
    emit(stage='summary',group=group,mode=mode,counts=counts,hits=len(hits),risks=len(risks),
         hit_ids=hits,risk_ids=risks,lead_ms=timings(leads),room_ms=timings(rooms),
         classify_ms=timings(times['classify']),queue_ms=timings(times['peak_queue']))


def main(groups):
    import pywin32_bootstrap
    from next_giga import Worker
    import win32api
    import win32event
    lock=win32event.CreateMutex(None,False,r'Local\ImperioVoice_1')
    try:
        assert win32api.GetLastError()!=183
        predict,threshold=ranker.train(*ranker.data())
        limits=dict(pair=0.,strict=threshold)
        for group in groups:
            assert group in ('held','named','prior')
            examples=list(materials(group))
            assert len(examples)==dict(held=72,named=48,prior=29)[group]
            emit(stage='clips',group=group,n=len(examples),seconds=round(sum(s.end for s,_ in examples)/1000,3))
            times=defaultdict(list)
            records=[]
            with closing(Worker(desktop=True)) as worker:
                for spec,pcm in examples:
                    speech=recognize(worker,pcm,times)
                    row=stream(spec,speech,predict,limits,times)
                    records.append(row)
                    emit(stage='clip',group=group,**row)
            for mode in limits:
                report(group,mode,records,times)
    finally:
        lock.Close()


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
    if sys.argv[1:]==['--render']:
        render()
    elif sys.argv[1:]:
        main(sys.argv[1:])
    else:
        print('Use named prior held to measure all groups.')
