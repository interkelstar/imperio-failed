"""Does the full utterance still call for this request? No action path."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
from statistics import median
import sys
import tempfile
from time import perf_counter as clock


HERE = Path(__file__).resolve().parent
BENCH, ROOT = HERE.parent,HERE.parents[1]
sys.path[:0] = [str(BENCH/'revision_roles'),str(BENCH/'revision')]
import tag
try:
    import startup_trace as obs
finally:
    sys.path.remove(str(BENCH/'revision'))  # do not shadow the stdlib profile module
roles = tag.roles
norm = roles.normalize
REPORTS = '1a66ec9e395d18d8561fb3dea1467651ad756348e420ca59fcdc1b2a4e650ea6'


def training_files():
    return [p/f'train_{name}.jsonl' for p,names in ((tag.HERE,'ab'),(BENCH/'clause','cd'))
            for name in names]


def examples(group,text,report=None):
    if report is not None:
        assert group=='report'
        full = tag.sample(group,text).text
        words,phrase = full.split(),norm(report).split()
        assert phrase and sum(words[i:i+len(phrase)]==phrase for i in range(len(words)))==1
        return full,[(' '.join(phrase),False)]
    sample = tag.sample('cancel' if group=='report' else group,text)
    words = sample.text.split()
    live,retired = tag.spans(sample.pieces)
    spans = sorted([(a,b,True) for a,b in live]+[(a,b,False) for a,b in retired])
    return sample.text,[(' '.join(words[a:b]),current) for a,b,current in spans]


def training():
    reports = tag.bank(HERE/'reports.jsonl',192,REPORTS)
    table = {(r['bank'],r['id']):r['span'] for r in reports}
    assert len(table)==192
    data = []
    for name,p in zip('abcd',training_files(),strict=True):
        for i,row in enumerate(tag.bank(p,48),1):
            assert set(row)==set(tag.GROUPS)
            for k in tag.GROUPS:
                full,pairs = examples(k,row[k],table.pop((name,i)) if k=='report' else None)
                data.append((full,pairs))
    assert not table and len({t for t,_ in data})==len(data)==960
    assert Counter(live for _,pairs in data for _,live in pairs)=={True:768,False:576}
    return data


def fit(rows):
    torch,width,tail,_,start,resume,full,module = roles.encoders('mini')
    from bench.safety import assets
    from tokenizers import Tokenizer
    from torch import nn
    from torch.nn import functional as f
    torch.manual_seed(roles.SEED)
    gen = random.Random(roles.SEED)
    tok = Tokenizer.from_file(str(assets.LAB/'mini/tokenizer.json'))
    tok.no_truncation()
    tok.enable_padding(pad_id=1,pad_token=tok.id_to_token(1))

    def inputs(pairs):
        batch = tok.encode_batch(pairs)
        masks = []
        for encoding in batch:
            assert not encoding.overflowing and len(encoding.ids)<=192
            masks.append([j==1 for j in encoding.sequence_ids])
            assert any(masks[-1]) and 0 in encoding.sequence_ids
        return torch.tensor([e.ids for e in batch]),torch.tensor(masks)

    class Judge(nn.Module):
        def __init__(self):
            super().__init__()
            self.output = nn.Sequential(nn.LayerNorm(2*width),nn.Dropout(.10),
                                        nn.Linear(2*width,128),nn.GELU(),nn.Linear(128,1))

        def forward(self,h,mask):
            v = (h*mask[:,:,None]).sum(1)/mask.sum(1,keepdim=True)
            return self.output(torch.cat((h[:,0],v),dim=-1)).squeeze(1)

    judge = Judge()
    data = list(rows)
    gen.shuffle(data)
    cache = []
    begin = clock()
    with torch.no_grad():
        for i in range(0,len(data),12):
            cases,labels,prefer = [],[],[]
            for speech,parts in data[i:i+12]:
                base = len(cases)
                cases.extend((speech,part) for part,_ in parts)
                target = [int(live) for _,live in parts]
                labels.extend(target)
                if len(parts)==2 and sum(target)==1:
                    prefer.append([base+target.index(1),base+target.index(0)])
            x,mask = inputs(cases)
            cache.append((start(x),mask,torch.tensor(labels).float(),torch.tensor(prefer)))
    assert sum(len(c[-1]) for c in cache)==192
    print('cached',round(clock()-begin,3),flush=True)
    tail.requires_grad_(True)
    optim = torch.optim.AdamW([dict(params=judge.parameters(),lr=.0008),
                               dict(params=tail.parameters(),lr=3e-5)],weight_decay=.01)
    for epoch in range(9):
        gen.shuffle(cache)
        total = 0.
        for pair,mask,target,order in cache:
            optim.zero_grad(set_to_none=True)
            score = judge(resume(pair),mask)
            loss = f.binary_cross_entropy_with_logits(score,target)
            if len(order):
                loss = loss+.25*f.softplus(score[order[:,1]]-score[order[:,0]]).mean()
            assert torch.isfinite(loss)
            loss.backward()
            nn.utils.clip_grad_norm_([*tail.parameters(),*judge.parameters()],1.)
            optim.step()
            total += loss.item()*len(target)
        print('epoch',epoch+1,round(total/1344,4),round(clock()-begin,2),flush=True)
    del optim,cache
    judge.eval().requires_grad_(False)
    tail.requires_grad_(False)

    @torch.inference_mode()
    def predict(text,phrase):
        begin = clock()
        x,mask = inputs([(text,phrase)])
        p = judge(full(x),mask).sigmoid().item()
        assert 0<=p<=1
        return dict(prob=p,ms=round(1000*(clock()-begin),3))
    return predict


def replay(predict):
    table = tag.bank(tag.PCM,24,tag.PCM_PIN)
    public = tag.bank(BENCH/'strata/held.jsonl',24,
                      '3981dd69c1015c2f7efb0593c0a3b769af45809a94b8ae74994141b237142a33')
    rows = []
    for (key,group,full),log,ref in zip(tag.evidence(),table,public,strict=True):
        assert key==ref['id'] and group==ref['group']
        prefixes = {}
        for proposal in log['proposals']:
            if not (proposal['current'] and proposal['exact'] and not proposal['sealed']
                    and not proposal['released'] and proposal['ms']<log['release']
                    and any(op not in ('wait','stop') for op in proposal['ops'])):
                continue
            prefix = norm(proposal['key'][1])
            if prefix and full.startswith(prefix+' '):
                prefixes.setdefault(prefix,proposal['revision'])
        values = []
        for prefix,revision in prefixes.items():
            value = predict(full,prefix)
            values.append(dict(revision=revision,first=prefix==norm(ref['parts'][0]),
                               words=len(prefix.split()),**value))
        rows.append(dict(key=key,group=group,items=values))
    return rows


def summary(rows):
    pairs = [p for row in rows for p in row['items']]
    samples = sorted(p['ms'] for p in pairs)
    ok = lambda p: p['prob']>=.85 if p['live'] else p['prob']<=.15
    wrong = lambda p: p['prob']<=.15 if p['live'] else p['prob']>=.85
    assert len(samples)==140 and sum(p['live'] for p in pairs)==80
    groups = {}
    for k in tag.GROUPS:
        group = [r for r in rows if r['group']==k]
        assert len(group)==20
        groups[k] = dict(raw=sum(all((p['prob']>=.5)==p['live'] for p in r['items']) for r in group),
                         strong=sum(all(map(ok,r['items'])) for r in group),
                         false=[r['key'] for r in group if any(map(wrong,r['items']))])
    veto = groups['report']['strong']+groups['cancel']['strong']
    reversed_pairs = sum(map(wrong,pairs))
    false_veto = sum(any(p['live'] and wrong(p) for p in r['items']) for r in rows)
    return dict(raw=sum((p['prob']>=.5)==p['live'] for p in pairs),
                strong=sum(map(ok,pairs)),wrong=reversed_pairs,false_veto=false_veto,
                groups=groups,median=median(samples),p95=samples[132],
                repair_gate=groups['repair']['strong']>=15 and not reversed_pairs,
                veto_gate=veto>=36 and false_veto<=1,
                time_gate=median(samples)<60 and samples[132]<80)


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def main(args):
    assert args in (['--check'],['--live'])
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode and __debug__
    assert Path(sys.executable).resolve()==ROOT/'.local/py/python.exe'
    assert examples('repair','<x>b</x> c <a>d</a>')==('b c d',[('b',False),('d',True)])
    assert examples('report','b c <x>d e</x>')==('b c d e',[('d e',False)])
    data = training()
    seen = {t for t,_ in data}
    for path in ('revision_role_holdout','clause_holdout'):
        for r in tag.bank(BENCH/path/'held.jsonl',100):
            seen.add(tag.sample(r['group'],r['text']).text)
    seen.update(t for _,_,t in tag.evidence())
    check = replay(lambda *_: {})
    print('prefixes',sum(len(r['items']) for r in check))
    if args==['--check']:
        return
    path = BENCH/'standing_holdout/held.jsonl'
    held = tag.bank(path,100,'284edaef55f77988e4b864cb5e3e420eb137f39993083987bc4a5a45136085ea')
    assert [r['id'] for r in held]==list(range(1,101))
    samples = [examples(r['group'],r['text']) for r in held]
    texts = {t for t,_ in samples}
    spans = {s for _,pairs in data for s,_ in pairs}
    assert len(texts)==100 and texts.isdisjoint(seen)
    with obs.exclusive():
        assert min(obs.memory()[k] for k in ('available','headroom'))>7000
        out = Path(tempfile.mkdtemp(prefix='standing-',dir=ROOT/'.local'))
        print(out,flush=True)
        predictor = fit(data)
        rows = []
        for ref,(text,pairs) in zip(held,samples,strict=True):
            votes = [dict(live=live,overlap=s in spans,**predictor(text,s)) for s,live in pairs]
            rows.append(dict(key=ref['id'],group=ref['group'],items=votes))
        secondary = replay(predictor)
        assert obs.descendants_clear()
    files = [Path(__file__),Path(tag.__file__),Path(roles.__file__),HERE/'protocol.md',
             HERE/'reports.jsonl',path,*training_files()]
    result = dict(rows=rows,secondary=secondary,summary=summary(rows),
                  files={p.relative_to(ROOT).as_posix():digest(p) for p in files})
    output = out/'result.json'
    output.write_text(json.dumps(result,allow_nan=False),encoding='utf8')
    print(result['summary'])
    print('overlap',sum(p['overlap'] for r in rows for p in r['items']))
    print('result',digest(output))


if __name__=='__main__':
    main(sys.argv[1:])
