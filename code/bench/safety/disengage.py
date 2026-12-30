"""Offline training and reserved text evaluation of a withdrawal veto. No application input."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import ast
import argparse
import json
from statistics import median
import sys
import textwrap
from time import perf_counter as clock
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from withdraw import Encoder, normalized, data, FIT, CAL, HELD, FINAL, Counter, read


def family(rows):
    for group in rows:
        for index,text in enumerate(group):
            yield ('cancel' if index==1 else 'direct' if index==0 else 'preserve'),text


def parts(model,text):
    words=normalized(text)
    _,rows=model.features([words])
    if not rows:
        raise ValueError('Truncated or missing speech')
    x,=rows
    return np.stack((x.mean(0),x[0],x[len(x)//2:].mean(0),
                     x[2*len(x)//3:].mean(0))).astype('d')


def learn(model):
    from ordinary_changes import ROWS as training
    from ordinary_limits import ROWS as calibration
    assert len(training)>=60 and len(calibration)>=36
    fit=[r for r in data(FIT) if r[0]!='report']+list(family(training))
    cal=[r for r in data(CAL) if r[0]!='report']+list(family(calibration))
    assert not {normalized(s) for _,s in fit} & {normalized(s) for _,s in cal}
    x=np.stack([parts(model,t) for _,t in fit])
    y=np.array([1. if label=='cancel' else -1. for label,_ in fit])
    center=(x[y>0].mean(0)+x[y<0].mean(0))*.5
    delta=x-center
    scale=np.sqrt(np.where(y>0,len(y)/(2*(y>0).sum()),len(y)/(2*(y<0).sum())))
    radius=np.sqrt(np.square(delta).sum((0,2))*x.shape[1]/len(x))
    z=(delta/radius[:,None]).reshape(len(x),-1)*scale[:,None]
    head=(z.T@np.linalg.solve(z@z.T+.25*np.eye(len(y)),y*scale)).reshape(center.shape)/radius[:,None]
    bias=-(center*head).sum()
    scores=[(kind,(parts(model,text)*head).sum()+bias) for kind,text in cal]
    good=[s for k,s in scores if k!='cancel']
    threshold=max(0.,np.quantile(good,.95,method='higher'))
    print('training',len(fit),'calibration',len(cal),'threshold',threshold,
          'blocked',dict(Counter(k for k,s in scores if s>threshold)),flush=True)
    return np.r_[bias-threshold,head.ravel()].astype('<f4')


def trials(held):
    yield 'practice',list(data(HELD))
    for fn,digest in [
        ('withdraw_cases','7f36ffef7e87f595847fe0312627065678a2ab8ffdbb78ada82b35119c1eb92d'),
        ('withdraw_final','ac14d29f6556ff614884e172ebca6faa869248fa63a4b6a250e1da2cc00c8b00')]:
        yield fn,read(HERE/(fn+'.py'),digest)
    historical=[]
    incident=[]
    for path in sorted(HERE.parent.glob('*_holdout/evidence/trial-*.jsonl')):
        for line in path.read_bytes().splitlines():
            r=json.loads(line)
            case=r.get('case',{})
            if not isinstance(case,dict):
                continue
            texts=[v[0] for _,k,v in r.get('events',[]) if k=='speech' and v[1]]
            if not texts:
                continue
            if r.get('ok') and case.get('transitions'):
                historical.append(('direct',texts[-1]))
            if case.get('key')=='b449':
                incident.extend([('cancel',texts[-1]),('cancel',' '.join(case['phrase']))])
    assert len(incident)==2
    yield 'old',historical
    yield 'incident',incident
    if held:
        path,digest=held
        content=Path(path).read_bytes()
        assert sha256(content).hexdigest()==digest
        assignment,=ast.parse(content.decode('utf-8-sig')).body
        cases=ast.literal_eval(assignment.value)
        assert Counter(k for k,_ in cases)==dict(direct=25,cancel=25,preserve=25)
        yield 'new',cases


def measure(cpu,head,held,engine):
    for name,cases in trials(held):
        counts=Counter()
        hits=Counter()
        confirmed=Counter()
        times=[]
        for i,(k,text) in enumerate(cases):
            counts[k]+=1
            start=clock()
            s=parts(cpu,text).ravel()@head[1:]+head[0]
            times.append(round((clock()-start)*1000,2))
            if s<=0:
                continue
            hits[k]+=1
            veto=None
            if engine:
                prompt=FINAL+json.dumps(text,ensure_ascii=False)+'\nAnswer:'
                veto=engine.ask(prompt,1,grammar='root ::= "A" | "B"',slot=2)!='B'
                if veto:
                    confirmed[k]+=1
            print(name,i,k,round(s,4),veto)
        print('summary',name,dict(counts),dict(hits),dict(confirmed),median(times),flush=True)


def emit(head):
    raw=head.tobytes()
    print("CANCEL_DIGEST = '"+sha256(raw).hexdigest()+"'")
    print('_CANCEL_BYTES = b64decode(')
    for line in textwrap.wrap(b64encode(raw).decode(),96):
        print("    b'"+line+"'")
    print('    , validate=True)')


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    parser=argparse.ArgumentParser()
    parser.add_argument('--held',nargs=2)
    parser.add_argument('--language',action='store_true')
    parser.add_argument('--emit',action='store_true')
    options=parser.parse_args()
    cpu=Encoder(e5=True)
    head=learn(cpu)
    print('sha256',sha256(head.tobytes()).hexdigest())
    if options.emit:
        emit(head)
    elif options.language:
        sys.path.insert(0,str(HERE.parent/'engine'))
        from foreground import BenchEngine, watch, PRIME
        info={}
        with BenchEngine('vulkan','e4') as e,watch(e,info):
            e.prime(PRIME)
            measure(cpu,head,options.held,e)
            e.forget()
        print(info)
        assert info['samples'] and not info['unexpected']
    else:
        measure(cpu,head,options.held,None)
