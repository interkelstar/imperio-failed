"""An open set of controls as labelled spans in the full utterance context."""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'actors'))
import roles

SEED = 260483


def corpus():
    rows = []
    for origin in 'ab':
        data = (HERE / ('train_'+origin+'.jsonl')).read_text('utf8')
        groups = [json.loads(v) for v in data.splitlines()]
        assert Counter(len(v['targets']) for v in groups)=={0:8,1:10,2:24,3:6}
        for entry in groups:
            assert entry.keys()=={'speech','targets','labels'}
            names = list(map(roles.normalize,entry['labels']))
            assert all(names) and len(set(names))==len(names)==4
            truth = entry['targets']
            assert all(0<=i<4 and b in (0,1) for i,b in truth)
            assert len(set(i for i,_ in truth))==len(truth)
            assert roles.normalize(entry['speech'])
            rows.append(entry)
    assert len({roles.normalize(row['speech']) for row in rows})==len(rows)
    return rows


def panel(speech, labels):
    # No control state, location, number, plan or previous predictions.
    text = roles.normalize(speech)
    groups = [-1]*len(text.split())
    for i,name in enumerate(labels):
        label = roles.normalize(name)
        assert label
        text += ' | '+label
        groups += [-1]+[i]*len(label.split())
    return text,groups


def encode(batch,requests,torch):
    lines,groups = zip(*(panel(*args) for args in requests))
    ids,offsets = batch(lines)
    locs = torch.tensor([[-1 if k<0 else cluster[k] for k in row]
                       for row,cluster in zip(offsets,groups,strict=True)])
    count = len(requests[0][1])
    pooling = (locs[:,None,:]==torch.arange(count)[None,:,None]).float()
    length = pooling.sum(-1,keepdim=True)
    assert length.min()>0 and all(len(labels)==count for _,labels in requests)
    return ids,pooling/length


def fit(name):
    t = time.perf_counter
    began = t()
    torch,width,tail,batch,start,resume,full,module = roles.encoders(name)
    torch.manual_seed(SEED)
    from torch import nn
    from torch.nn import functional as f
    rng = random.Random(SEED)

    class Links(nn.Module):
        def __init__(self):
            super().__init__()
            self.drop = nn.Dropout(.12)
            self.order = nn.Linear(width,4)
            self.state = nn.Linear(width,3)
            self.length = nn.Linear(width,4)

        def forward(self,h,pool):
            x = self.drop(h)
            item = pool@x
            return self.order(item),self.state(item),self.length(x[:,0])

    net = Links()
    samples = []
    for row in corpus():
        targets = {i:(j+1,b+1) for j,(i,b) in enumerate(row['targets'])}
        for _ in range(3):
            display = rng.sample(range(4),4)
            samples.append(((row['speech'],[row['labels'][k] for k in display]),
                            [targets.get(k,(0,0)) for k in display],len(targets)))
    rng.shuffle(samples)
    cache = []
    with torch.no_grad():
        for i in range(0,len(samples),12):
            cases,labels,n = zip(*samples[i:i+12])
            ids,pool = encode(batch,cases,torch)
            cache.append((start(ids),pool,torch.tensor(labels),torch.tensor(n)))
    cached = t()
    print(name,len(samples),'prepare',round(cached-began,2),flush=True)
    tail.requires_grad_(True)
    optim = torch.optim.AdamW([dict(params=net.parameters(),lr=.0015),
                               dict(params=tail.parameters(),lr=3e-5)],weight_decay=.01)
    for epoch in range(10):
        rng.shuffle(cache)
        total = 0.
        for pair,pool,y,n in cache:
            optim.zero_grad(set_to_none=True)
            index,value,count = net(resume(pair),pool)
            # Supervise both local slot ownership and the global matching.
            desired = y[:,:,0]
            ranking = index[:,:,1:]-index[:,:,:1]
            positions = (desired[:,:,None]==torch.arange(1,4)).long()
            present = positions.sum(1).bool()
            loss = (f.cross_entropy(index.flatten(0,1),desired.flatten())
                    + f.cross_entropy(value.flatten(0,1),y[:,:,1].flatten())
                    + .5*f.cross_entropy(count,n))
            if present.any():
                loss = loss + .65*f.cross_entropy(ranking.transpose(1,2)[present],positions.argmax(1)[present])
            assert torch.isfinite(loss)
            loss.backward()
            nn.utils.clip_grad_norm_([*tail.parameters(),*net.parameters()],1.)
            optim.step()
            total += loss.item()*len(y)
        print('epoch',epoch+1,round(total/len(samples),4),round(t()-cached,2),flush=True)
    del optim,cache
    net.eval().requires_grad_(False)
    tail.requires_grad_(False)

    @torch.inference_mode()
    def predict(speech,labels):
        ids,pool = encode(batch,[(speech,labels)],torch)
        indexes,states,count = net(full(ids),pool)
        assert all(torch.isfinite(v).all() for v in (indexes,states,count))
        return indexes[0].tolist(),states[0].tolist(),count[0].tolist()
    return predict
