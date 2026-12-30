"""Calibrate high-precision attribution on out-of-domain examples only."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from speaker import Encoder, PAIRS, BROAD, encode, evaluation, train, training


def candidates(x,y,fit):
    for n,labels in [('reports',len(PAIRS)*2),('mixed',len(y))]:
        for pool in ('mean','parts'):
            features=x[:labels,:(1 if pool=='mean' else 4)]
            target=y[:labels]
            active=fit[:labels]
            w,b,_,cal=train(features,target,active)
            direct=cal[target[~active]<0]
            print(n,pool,'calibration',np.quantile(direct,[.8,.9,.95,1]).round(3))
            for q in (.8,.9,.95):
                threshold=max(0.,np.quantile(direct,q))
                yield (n,pool,q),w,b-threshold


def score(x,w,b):
    return np.einsum('ijk,jk->i',x[:,:len(w)],w)+b


def main():
    texts,y,fit=training()
    tests=list(evaluation())
    labels,keys,probes,veto=map(np.asarray,zip(*tests))
    groups=[('reports',(labels=='extra')&(np.arange(len(labels))<20)),
            ('otherquotes',(labels=='extra')&veto&(np.arange(len(labels))>=20)),
            ('valid',(labels=='extra')&~veto),('oldreports',labels=='reported'),
            ('oldvalid',(labels!='extra')&~veto&~np.isin(labels,['prefix','success'])),
            ('incident',labels=='incident'),('success',labels=='success'),('prefix',labels=='prefix')]
    features=encode(Encoder(e5=True))(texts+list(probes))
    print('positive veto counts',[(k,int(sum(m))) for k,m in groups])
    for key,w,b in candidates(features,y,fit):
        pred=score(features[len(y):],w,b)>0
        print(key,*(int(sum(m&pred)) for _,m in groups))


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    main()
