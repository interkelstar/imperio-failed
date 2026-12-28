"""Independent CPU features for rejecting incompatible sources. No decisions or UI."""
from collections import Counter
import json
import os
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from contrast_source import dev, automatic_text, LAB, load
from next_relevance import Encoder

sys.path.insert(0,str(HERE.parent/'safety'))
import paired_graph
from assets import verify


def offline(event, _):
    if event in ('socket.connect','socket.sendto','socket.getaddrinfo'):
        raise OSError('Offline experiment')


def population(data):
    for direct, here, named, right, wrong, unrelated in data:
        yield 'named',named,right
        for title in (right,wrong):
            yield 'direct',direct,title
            yield 'here',here,title
        yield 'other',named,wrong
        yield 'other',named,unrelated


def norm(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1.e-9)


def joint(encoder, words, title):
    # The same two segments meet in every layer of self-attention.
    # Return interaction and pool statistics, no tokens or identities.
    items=encoder.tokens.encode_batch([(words,title)])
    item,=items
    if item.overflowing:
        raise ValueError('Truncated training sample')
    masks=np.array(item.sequence_ids)
    x=dict(input_ids=np.array([item.ids],np.int64),
           attention_mask=np.array([item.attention_mask],np.int64),
           token_type_ids=np.array([item.type_ids],np.int64))
    out=encoder.model.run(None,{k.name:x[k.name] for k in encoder.model.get_inputs()})[0][0]
    a,b=out[masks==0],out[masks==1]
    if not len(a) or not len(b):
        raise ValueError('Empty sequence')
    pair=norm(a)@norm(b).T
    # Weighted summaries of unsupported words and titles.
    def weak(tokens,delta):
        return (np.square(delta)+1.e-7)@tokens/(np.square(delta)+1.e-7).sum()
    m,n=pair.max(1),pair.max(0)
    mean=(out[0],a.mean(0),b.mean(0))
    missing=(weak(a,1.-m),weak(b,1.-n))
    align=np.hstack([np.quantile(v,np.linspace(0,1,6)) for v in (m,n)])
    return (*mean,*missing,align)


def hidden(encoder,words,title):
    p, e=encoder(words,title)
    q, f=encoder(title,words)
    return p,q,np.array([e,f])


def fit(x,y):
    # Small ridge head. One weight per feature, no training examples during use.
    center=(x[y>0].mean(0)+x[y<0].mean(0))/2.
    x=x-center
    scale=np.sqrt(np.where(y>0,len(y)/(2*(y>0).sum()),len(y)/(2*(y<0).sum())))
    radius=np.sqrt(np.mean((x*x).sum(1)))
    x=x*scale[:,None]/radius
    weights=np.linalg.solve(x@x.T+.25*np.eye(len(y)),y*scale)
    return center,x.T@weights/radius


def collect(encoder,extract,rows):
    records=[]
    times=[]
    for kind,words,title,*_ in rows:
        t=clock()
        values=extract(encoder,automatic_text(words),title)
        times.append(round(1000*(clock()-t),2))
        records.append(values)
    print('ms',median(times),sorted(times)[int(.95*len(times))],max(times),flush=True)
    return [np.stack(parts).astype('d') for parts in zip(*records,strict=True)]


def assess(name,values,forecast,byline,tags):
    assert np.isfinite(values).all()
    allow=np.array(byline)>0
    permitted=allow & (values>0)
    wrong=(tags=='other')
    worst=max(0.,max(values[allow & wrong],default=0.))
    print(name,'own fit',round(forecast,3),'other',
          np.flatnonzero(permitted & wrong).tolist(),'correct',dict(Counter(tags[permitted & ~wrong])),
          'oracle floor',round(worst,3),'correct',dict(Counter(tags[allow & ~wrong & (values>worst)])),flush=True)


def evaluate(name,train,cases,byline):
    if name=='nli':
        model=paired_graph.Encoder(verify('mini')[0])
        method=hidden
    else:
        model=Encoder(e5=name=='e5')
        method=joint
    print(name,'training',len(train),'evaluation',len(cases),flush=True)
    parts=collect(model,method,[*train,*cases])
    y=np.array([-1. if row[0]=='other' else 1. for row in train])
    tags=np.array([r[0] for r in cases])
    for key,selected in [('joint',parts[:-1]),('cls',parts[:1]),('align',parts[-1:]),('all',parts)]:
        x=[]
        for part in selected:
            block=part[:len(train)]
            sigma=np.sqrt(np.mean(((block-block.mean(0))**2).sum(1)))
            x.append(part/max(sigma,1.e-7))
        z=np.hstack(x)
        center,w=fit(z[:len(train)],y)
        scores=(z-center)@w
        assess(key,scores[len(y):],(y*scores[:len(y)]>0).mean(),byline,tags)


def main():
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    os.environ['TOKENIZERS_PARALLELISM']='false'
    sys.addaudithook(offline)
    digest=sys.argv[1]
    fit_rows=load(HERE/'publication_fit.py',digest,60)
    train=list(population(fit_rows))
    cases=dev()
    controls=[json.loads(line) for line in (LAB/'contrast-799881474.jsonl').read_text().splitlines()]
    assert all(r['i']==i and r['type']==case[0] for i,(r,case) in enumerate(zip(controls,cases,strict=True)))
    assert not {r[1] for r in train}.intersection(r[1] for r in cases)
    scores=[r['actual'] for r in controls]
    for name in ('mini','e5','nli'):
        evaluate(name,train,cases,scores)


if __name__=='__main__':
    main()
