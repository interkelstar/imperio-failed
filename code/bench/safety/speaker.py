"""Train an auxiliary reported-speech veto. No UI, planner or operations."""
from functools import lru_cache
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
import numpy as np

from next_relevance import Encoder

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from voices import PAIRS
from everyday import PAIRS as BROAD


def normalize(s):
    return ' '.join(''.join(c if c.isalnum() else ' ' for c in s.casefold()).split())


def pool(t):
    mid = len(t)//2
    return np.stack((t.mean(0), t[0], t[:mid].mean(0), t[mid:].mean(0),
                     t.max(0), t.min(0))).astype('d')


def train(x, y, mask):
    center = x[mask].mean(0)
    delta = x[mask]-center
    radius = np.sqrt((delta**2).sum((0,2))/len(delta)*x.shape[1])
    z = (delta/radius[:, None]).reshape(len(delta),-1)
    weights = np.linalg.solve(z@z.T + .25*np.eye(len(z)), y[mask])
    w = (z.T@weights).reshape(center.shape)/radius[:, None]
    b = -(center*w).sum()
    score = np.einsum('ijk,jk->i', x, w) + b
    low_reject = max(0.,max(score[~mask & (y<0)]))
    return w, b, low_reject, score[~mask]


def training():
    assert len(PAIRS)==120 and len(BROAD)==96
    def split(n, withheld):
        fit = np.ones(n, dtype=bool)
        fit[np.random.default_rng(59174).permutation(n)[:withheld]] = False
        return np.repeat(fit,2)
    return ([s for pair in PAIRS+BROAD for s in pair],
            np.tile([-1.,1.],len(PAIRS+BROAD)),
            np.r_[split(120,24),split(96,20)])


def evaluation():
    from proposals import trials
    from attributed_cases import ROWS
    for i,(category,veto,speech) in enumerate(ROWS):
        yield 'extra',str(i),speech,veto
    for i,row in enumerate(trials()):
        if row.group != 'old':
            yield row.group,str(i),row.utterance,row.veto
    for f in sorted(HERE.parent.glob('*_holdout/evidence/trial-*.jsonl')):
        for line in f.read_text(encoding='utf-8-sig').splitlines():
            r=json.loads(line)
            case=r.get('case',{})
            if not isinstance(case,dict):
                continue
            key=case.get('key')
            words=[t for _,kind,(t) in r.get('events',[]) if kind=='speech']
            if not words or not key:
                continue
            if key=='b340':
                yield 'incident',key,words[-1][0],True
            if r.get('ok') and case.get('transitions'):
                yield 'success',key,words[-1][0],False
                for text,sealed in words[:-1]:
                    if not sealed and text:
                        yield 'prefix',key,text,False


def encode(encoder):
    ms=[]
    @lru_cache(maxsize=None)
    def single(text):
        start=clock()
        _, rows = encoder.features([normalize(text)])
        ms.append((clock()-start)*1000)
        if rows is None:
            raise ValueError('truncated input')
        return pool(rows[0])
    def run(texts):
        result=np.stack([single(t) for t in texts])
        print(len(ms),'inputs, median ms',round(median(ms),2),
              'p95',round(np.quantile(ms,.95),2),flush=True)
        return result
    return run


def measure():
    texts,y,fit = training()
    test=list(evaluation())
    labels,keys,probes,veto=zip(*test)
    groups=tuple(dict.fromkeys(labels))
    truth=np.array(veto)
    assert not set(map(normalize,texts)) & set(map(normalize,probes))
    print('test groups (deny,allow)',{g:(sum(truth[np.array(labels)==g]),sum(~truth[np.array(labels)==g])) for g in groups})
    xs=[]
    for e5 in (False,True):
        xs.append(encode(Encoder(e5=e5))(texts+list(probes)))
    for name,x in [('mini',xs[0]),('e5',xs[1]),('both',np.concatenate(xs,axis=1))]:
        for pool_name,slices in [('mean',[0]),('parts',[0,1,2,3]),('all',range(6))]:
            data=x[:,[j+i for i in range(0,x.shape[1],6) for j in slices]]
            for n in (2*len(PAIRS),len(y)):
                w,b,gate,cal=train(data[:n],y[:n],fit[:n])
                score=np.einsum('ijk,jk->i',data[len(y):],w)+b
                print(name,pool_name,n,'strict',round(gate,3),'b340',score[np.array(labels)=='incident'].round(3))
                for limit in (0,gate):
                    pred=score>limit
                    cal_truth=y[:n][~fit[:n]]>0
                    print(' calibration misses, false blocks',
                          sum((cal<=limit)&cal_truth),sum((cal>limit)&~cal_truth),
                          'test errors',*(f'{g}={sum((np.array(labels)==g)&truth&~pred)}/{sum((np.array(labels)==g)&~truth&pred)}' for g in groups),
                          'blocks',np.array(keys)[(np.array(labels)=='success')&pred].tolist(),flush=True)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    measure()
