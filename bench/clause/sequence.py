"""Learn an ordering of live and retired obligations. No text slicing for use in actions."""
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import random
from statistics import median
import sys
import tempfile
from time import perf_counter as clock


HERE = Path(__file__).resolve().parent
BENCH, ROOT = HERE.parent, HERE.parents[1]
sys.path[:0] = [str(BENCH/'revision_roles'),str(BENCH/'revision')]
try:
    import tag
    import startup_trace as obs
finally:
    sys.path.remove(str(BENCH/'revision'))
roles = tag.roles
LABELS = ('A','X','R','AA','XA','AX')
LIMIT = .85


def reference(row):
    active,retired = tag.spans(row.pieces)
    spans = sorted([(a,b,'A') for a,b in active]+[(a,b,'X') for a,b in retired])
    code = ''.join(v[2] for v in spans) or 'R'
    assert code in LABELS
    if len(spans)<2:
        return code,0,0
    return code,spans[0][1],spans[1][0]


def fit(fit_rows, model):
    torch,width,tail,batch,start,resume,full,module = roles.encoders(model)
    from torch import nn
    from torch.nn import functional as f
    torch.manual_seed(roles.SEED)
    rng = random.Random(roles.SEED)

    class Head(nn.Module):
        def __init__(self):
            super().__init__()
            self.outer = nn.Linear(width,6)
            self.inner = nn.Linear(width,3)
            self.gap = nn.Sequential(nn.Linear(width*2,96),nn.GELU(),nn.Linear(96,3))
            self.drop = nn.Dropout(.12)

        def forward(self,h,valid,left):
            x = self.drop(h)
            global_scores = self.outer(x[:,0])
            # Gap j immediately precedes the first subtoken of a new word.
            # Ignore standalone separators when finding its left neighbor.
            before = x.gather(1,left[:,:,None].expand(-1,-1,x.shape[-1]))
            cells = self.gap(torch.cat([before,x[:,1:]],dim=-1))
            cells = cells+global_scores[:,None,3:]
            cells = cells-valid.sum(1).clamp(min=1).log()[:,None,None]
            cells = cells.masked_fill(~valid[:,:,None],-torch.inf)
            scores = torch.cat([global_scores[:,:3],cells.flatten(1)],dim=1)
            return scores,self.inner(x)

    def inputs(texts):
        x,alignment = batch(texts)
        # A standalone separator may carry -1. Attach it to the left
        # for boundary indexing only. Keep original labels in the part loss.
        indices = torch.tensor(alignment)
        previous = torch.where(indices>=0,torch.arange(indices.shape[1]),0).cummax(dim=1).values
        words = indices.gather(1,previous)
        gaps = words[:,1:]
        valid = (gaps==words[:,:-1]+1) & (gaps>0)
        assert valid.sum(1).tolist()==[len(t.split())-1 for t in texts]
        return x,alignment,gaps,valid,previous[:,:-1]

    def labels(data,alignment,gaps,valid):
        target = torch.zeros((len(data),3+3*gaps.shape[1]),dtype=torch.bool)
        pieces = []
        for i,(r,indices) in enumerate(zip(data,alignment,strict=True)):
            code,lo,hi = reference(r)
            j = LABELS.index(code)
            if j<3:
                target[i,j] = True
            else:
                target[i,j::3] = valid[i] & (gaps[i]>=lo) & (gaps[i]<=hi)
            assert target[i].sum().item()==hi-lo+1
            pieces.append([-100 if k<0 else (r.pieces[k]+1)//2 for k in indices])
        return target,torch.tensor(pieces)

    head = Head()
    data = list(fit_rows)
    rng.shuffle(data)
    cache = []
    begin = clock()
    with torch.no_grad():
        for i in range(0,len(data),16):
            rows = data[i:i+16]
            x,a,gaps,valid,left = inputs([r.text for r in rows])
            cache.append((start(x),valid,left,*labels(rows,a,gaps,valid)))
    print('cached',len(data),round(clock()-begin,3),flush=True)
    tail.requires_grad_(True)
    optim = torch.optim.AdamW([dict(params=head.parameters(),lr=.0015),
                               dict(params=tail.parameters(),lr=3e-5)],weight_decay=.01)
    weight = torch.tensor([.25,1.,1.5])
    for epoch in range(9):
        rng.shuffle(cache)
        total = 0.
        for pair,valid,left,target,parts in cache:
            optim.zero_grad(set_to_none=True)
            scores,local = head(resume(pair),valid,left)
            z = torch.logsumexp(scores,dim=1)
            good = torch.logsumexp(scores.masked_fill(~target,-torch.inf),dim=1)
            loss = (z-good).mean()+.65*f.cross_entropy(local.flatten(0,1),parts.flatten(),weight=weight)
            assert torch.isfinite(loss)
            loss.backward()
            nn.utils.clip_grad_norm_([*tail.parameters(),*head.parameters()],1.)
            optim.step()
            total += loss.item()*len(parts)
        print('epoch',epoch+1,round(total/len(data),4),round(clock()-begin,2),flush=True)
    del optim,cache
    head.eval().requires_grad_(False)
    tail.requires_grad_(False)

    @torch.inference_mode()
    def predict(text):
        begin = clock()
        x,_,gaps,valid,left = inputs([text])
        scores,_ = head(full(x),valid,left)
        p = scores[0].softmax(0)
        matrix = p[3:].view(-1,3)[valid[0]]
        probs = torch.cat([p[:3],matrix.sum(0)]).tolist()
        assert math.isclose(sum(probs),1.,abs_tol=1e-5)
        index = probs.index(max(probs))
        gap = int(matrix[:,index-3].argmax())+1 if index>=3 else 0
        return dict(probs=probs,gaps=matrix.tolist(),answer=LABELS[index],gap=gap,
                    repair=index>=4 and probs[index]>=LIMIT,veto=sum(probs[1:3])>=LIMIT,
                    ms=round(1000*(clock()-begin),3))
    return predict


def pinned(p):
    return sha256(p.read_bytes()).hexdigest()


def summary(rows):
    assert len(rows)==100
    samples = sorted(r['ms'] for r in rows)
    exact = sum(r['repair'] and r['correct'] for r in rows)
    wrong = sum(r['repair'] and not r['correct'] for r in rows)
    veto = sum(r['veto'] and r['target'] in ('X','R') for r in rows)
    rejects = sum(r['veto'] and r['target'] not in ('X','R') for r in rows)
    return dict(correct=sum(r['correct'] for r in rows),exact_repair=exact,wrong=wrong,
                veto=veto,rejects=rejects,median=median(samples),p95=samples[94],
                repair_gate=exact>=15 and wrong==0,veto_gate=veto>=36 and rejects<=1,
                time_gate=median(samples)<120 and samples[94]<160)


def main(args):
    assert args in (['--check'],['--inputs']) or len(args)==3 and args[0]=='--live' and args[1] in ('mini','russian')
    assert Path(sys.executable).resolve()==ROOT/'.local/py/python.exe'
    for k,t,answer in (
            ('repair','<a>a b</a> c d <x>e</x>',('AX',2,4)),
            ('repair','<x>a</x> <a>b</a>',('XA',1,1)),
            ('add','c <a>a</a> z <a>b</a>',('AA',2,3)),
            ('cancel','<x>e</x> a',('X',0,0)),
            ('report','b c',('R',0,0))):
        assert reference(tag.sample(k,t))==answer
    if args==['--check']:
        return
    fit_rows = tag.train()
    files = [tag.HERE/('train_'+s+'.jsonl') for s in 'ab']
    for suffix in 'cd':
        files.append(HERE/f'train_{suffix}.jsonl')
        for group in tag.bank(files[-1],48):
            assert set(group)==set(tag.GROUPS)
            fit_rows.extend(tag.sample(k,group[k]) for k in tag.GROUPS)
    seen = {r.text for r in fit_rows}
    assert len(seen)==len(fit_rows)==960
    print(Counter(reference(r)[0] for r in fit_rows))
    if args==['--inputs']:
        return
    _,name,pin = args
    assert len(pin)==64
    held = tag.bank(BENCH/'clause_holdout/held.jsonl',100,pin)
    evaluation = [tag.sample(r['group'],r['text']) for r in held]
    assert [r['id'] for r in held]==list(range(1,101))
    texts = {r.text for r in evaluation}
    previous = tag.evidence()
    assert len(texts)==100 and texts.isdisjoint(seen) and texts.isdisjoint(t for _,_,t in previous)
    assert Counter(reference(r)[0] for r in evaluation)==dict(A=20,X=20,R=20,AX=5,XA=15,AA=20)
    old = tag.bank(BENCH/'revision_role_holdout/held.jsonl',100,
                   '4384a72a274840df6d8317ca92cbd2d5ad75891a411b5dce8da279caced7b256')
    assert texts.isdisjoint(tag.sample(d['group'],d['text']).text for d in old)
    with obs.exclusive():
        assert min(obs.memory()[k] for k in ('available','headroom'))>7000
        out = Path(tempfile.mkdtemp(prefix='clause-',dir=ROOT/'.local'))
        print(out,flush=True)
        predictor = fit(fit_rows,name)
        rows = []
        for i,r in enumerate(evaluation,1):
            value = predictor(r.text)
            target,lo,hi = reference(r)
            correct = target==value['answer'] and lo<=value['gap']<=hi
            rows.append(dict(key=i,target=target,lo=lo,hi=hi,correct=correct,**value))
        replay = [dict(key=i,target=k,**predictor(t)) for i,k,t in previous]
        assert obs.descendants_clear()
    files.extend([Path(__file__),Path(tag.__file__),Path(roles.__file__),HERE/'protocol.md'])
    data = dict(model=name,pin=pin,rows=rows,replay=replay,labels=LABELS,summary=summary(rows),
                files={p.relative_to(ROOT).as_posix():pinned(p) for p in files})
    path = out/'result.json'
    path.write_text(json.dumps(data,allow_nan=False),encoding='utf8')
    for k in LABELS:
        group = [r for r in rows if r['target']==k]
        print(k,dict(roles=sum(r['answer']==k for r in group),
                     exact=sum(r['correct'] for r in group),strong=[r['key'] for r in group if r['repair']],
                     veto=sum(r['veto'] for r in group)))
    print(data['summary'])
    print('result',pinned(path))


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode and __debug__
    main(sys.argv[1:])
