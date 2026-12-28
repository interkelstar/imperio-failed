"""Reproduce the fixed E5 speech-act veto and check the shipped projection."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import sys
import textwrap

import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from speaker import Encoder, encode, training, train
from selective import score


def fit(encoder):
    texts,y,fit=training()
    features=encode(encoder)(texts)[:,:4]
    w,b,_,cal=train(features,y,fit)
    threshold=max(0.,np.quantile(cal[y[~fit]<0],.95))
    return np.r_[b-threshold,w.flatten()].astype('<f4').tobytes()


def validate(encoder,packed):
    import desk_speaker
    from speaker import evaluation, normalize
    from indirect import ROWS
    labels=training()[0]
    known=set(map(normalize,labels))
    assert not known.intersection(normalize(s) for _,_,s in ROWS)
    assert len(ROWS)==60
    assert sha256(packed).hexdigest()==desk_speaker.DIGEST
    all_cases=[('held',str(i),s,veto) for i,(_,veto,s) in enumerate(ROWS)]
    all_cases.extend(evaluation())
    texts=[r[2] for r in all_cases]
    x=encode(encoder)(texts)
    w=np.frombuffer(packed,dtype='<f4')
    reference=score(x,w[1:].reshape(4,-1),w[0])
    import time
    ms=[]
    results=[]
    for (_,_,text,_),expected in zip(all_cases, reference):
        start=time.perf_counter()
        veto=desk_speaker.indirect(encoder,text)
        ms.append((time.perf_counter()-start)*1000)
        results.append(veto)
        assert bool(expected>0)==veto
    print('runtime median / p95',np.quantile(ms,[.5,.95]))
    for tag in dict.fromkeys(r[0] for r in all_cases):
        group=[(k,wanted,actual) for (category,k,text,wanted),actual in zip(all_cases,results)
               if category==tag]
        print(tag,sum(v for _,v,_ in group),'vetoes expected out of',len(group),
              'missed',[k for k,v,r in group if v and not r],
              'blocked',[k for k,v,r in group if r and not v])


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    encoder=Encoder(e5=True)
    packed=fit(encoder)
    print(sha256(packed).hexdigest(),len(packed))
    if sys.argv[1:]==['--weights']:
        print(''.join(f"    b'{line}'\n" for line in textwrap.wrap(b64encode(packed).decode(),96)))
    elif sys.argv[1:]==['--verify']:
        validate(encoder,packed)
    else:
        raise SystemExit('Specify --weights or --verify')
