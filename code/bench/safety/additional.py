"""Does greater variation in everyday requests improve the veto?

Retain the same training, pooling and held threshold policy. Do not select
an operating point from application journals. No UI, speech, model proposals
or operation labels are inputs to this classifier.
"""
import numpy as np
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from speaker import Encoder, encode, train, training, normalize
from log_odds import samples
from desk_speaker import indirect


def run():
    from ordinary import PAIRS
    assert len(PAIRS)==100
    texts,labels,fit=training()
    texts.extend(t for pair in PAIRS for t in pair)
    more=np.ones(len(PAIRS),dtype=bool)
    more[np.random.default_rng(59174).permutation(len(PAIRS))[:20]]=False
    fit=np.r_[fit,np.repeat(more,2)]
    y=np.r_[labels,np.tile([-1.,1.],len(PAIRS))]
    tests=[r for r in samples() if r[0]!='cal']
    assert not set(map(normalize,texts)).intersection(normalize(s) for _,_,s,_ in tests)
    encoder=Encoder(e5=True)
    data=encode(encoder)(texts+[r[2] for r in tests])[:,:4]
    w,b,_,cal=train(data[:len(y)],y,fit)
    cutoff=max(0.,np.quantile(cal[y[~fit]<0],.95))
    pred=(data[len(y):]*w).sum(axis=(1,2))+b>cutoff
    current=np.array([indirect(encoder,text) for _,_,text,_ in tests])
    for key,deny in [('existing',current),('adapted',pred),('union',current|pred)]:
        for group in dict.fromkeys(t[0] for t in tests):
            rows=[(idx,v,d) for (cat,idx,text,v),d in zip(tests,deny) if cat==group]
            print(key,group,len(rows),'missed',[k for k,v,d in rows if v and not d],
                  'blocked',[k for k,v,d in rows if not v and d])


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    run()
