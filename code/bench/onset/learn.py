"""Causal role and title scoring from local synthetic streams. No input tools."""
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audio import ROOT, KINDS, offline, scenes, conditions
sys.addaudithook(offline)
os.environ.update(OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', OMP_NUM_THREADS='1',
                  TOKENIZERS_PARALLELISM='false')
sys.path.insert(0,str(ROOT/'.local/lab'))
import torch
from torch import nn
import torch.nn.functional as F
import numpy as np

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
SEED = 53921
HOME = ROOT/'.local/onset'


@dataclass
class Episode:
    meta: dict
    x: torch.Tensor
    links: torch.Tensor
    texts: list
    ticks: list
    target: int

    def labels(self):
        # Pending, explicit request, report, other, withdrawal.
        first, kind = self.meta['first'], self.meta['kind']
        assert first > 0
        labels = []
        for at, _, _, emitted in self.ticks:
            if not emitted:
                continue
            if at < first:
                labels.append(0)
            elif kind == 'no' and at > first+self.meta['gap']:
                labels.append(4)
            elif kind in ('yes','no'):
                labels.append(1)
            else:
                labels.append(2 if kind == 'reported' else 3)
        return torch.tensor(labels)


def streams(mode):
    rows = scenes(mode != 'train')
    root = HOME/mode
    raw = (root/'index.json').read_bytes()
    print(mode, 'manifest', sha256(raw).hexdigest(), flush=True)
    records = []
    for m, spec in zip(json.loads(raw), conditions(mode), strict=True):
        i, kind, _, _, gap, _ = spec
        assert (i,kind) == (m['scene'],m['kind'])
        assert m['gap'] == (-1 if gap is None else gap)
        name = f'{i}-{kind}.npz'
        path = root/name
        assert name == m['name'] and sha256(path.read_bytes()).hexdigest() == m['archive']
        with np.load(path,allow_pickle=False) as data:
            ticks = data['ticks'].tolist()
            text = data['text'].tolist()
            x = torch.from_numpy(data['x'])
            links = torch.from_numpy(data['links'])
        n = len(text)
        assert len(ticks) == int(m['end']//40)
        assert all(t[0] == 40*(j+1) for j,t in enumerate(ticks))
        assert n == sum(t[3] for t in ticks) == x.shape[0]
        assert links.shape == (n,6,5) and x.size(1) > 772
        assert torch.isfinite(x).all() and torch.isfinite(links).all()
        r = Episode(m,x,links,text,ticks,rows[i]['target'])
        if kind == 'no' and gap is not None:
            common = records[-1]
            assert m['first'] == common.meta['first'] and gap == common.meta['gap']
            stop = m['first']+gap
            k = int(sum(em for at,_,_,em in ticks if at <= stop))
            assert k and torch.equal(common.x[:k],x[:k]) and torch.equal(common.links[:k],links[:k])
            assert torch.equal(common.labels()[:k],r.labels()[:k])
        records.append(r)
    return records


def stats(t):
    return t.mean(0), t.std(0).clamp(min=1e-5)


class State(nn.Module):
    def __init__(self, examples, acoustic):
        super().__init__()
        self.acoustic = acoustic
        self.mu, self.sd = stats(torch.cat([self.select(r.x) for r in examples]))
        self.base, self.scale = stats(torch.cat([r.links.flatten(0,1) for r in examples]))
        # Rank everyone, including the active tab. The ranker sees
        # shared evidence and no indices. One extra class represents null.
        self.embed = nn.Sequential(nn.Dropout(.18),nn.Linear(len(self.mu),64),nn.GELU(),
                                   nn.LayerNorm(64),nn.Dropout(.18))
        self.sequence = nn.GRU(64,64,batch_first=True)
        self.role = nn.Linear(64,5)
        self.risk = nn.Linear(64,1)
        self.title = nn.Sequential(nn.Linear(5,16),nn.GELU(),nn.Linear(16,1))
        self.null = nn.Linear(64,1)

    def select(self,x):
        return x if self.acoustic else torch.cat((x[...,:768],x[...,-4:]),dim=-1)

    def forward(self,x,evidence,state=None):
        z = ((self.select(x)-self.mu)/self.sd).clamp(-8,8)
        out, last = self.sequence(self.embed(z),state)
        links = ((evidence-self.base)/self.scale).clamp(-8,8)
        logits = self.title(links).squeeze(-1)
        logits = torch.cat((logits,self.null(out)),dim=-1)
        return self.role(out), self.risk(out).squeeze(-1), logits, last


def fit(rows, acoustic):
    torch.manual_seed(SEED)
    model = State(rows,acoustic)
    opt = torch.optim.AdamW(model.parameters(),lr=.002,weight_decay=.04)
    pad = nn.utils.rnn.pad_sequence
    labels = [r.labels() for r in rows]
    for _ in range(22):
        for indexes in torch.randperm(len(rows)).split(12):
            batch = [rows[i] for i in indexes]
            y = pad([labels[i] for i in indexes],batch_first=True,padding_value=-1)
            goal = torch.tensor([r.target for r in batch])[:,None]
            title = torch.where(y==1,goal,6)
            roles, risk, candidates,_ = model(pad([r.x for r in batch],batch_first=True),
                                             pad([r.links for r in batch],batch_first=True))
            valid = y>=0
            active = y==1
            loss = F.cross_entropy(roles[valid],y[valid],weight=torch.tensor([.4,2.,1.,.9,1.8]))
            loss = loss + .4*F.binary_cross_entropy_with_logits(
                risk[valid], (y[valid]==4).float(), pos_weight=torch.tensor(5.))
            # The address is supervised only after a complete explicit request.
            loss = loss + F.cross_entropy(candidates[valid],title[valid],
                                           weight=torch.tensor([1.]*6+[.2]))
            if active.any():
                loss = loss + F.cross_entropy(candidates[active][:,:6],title[active])
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.)
            opt.step()
    return model.eval()


@torch.inference_mode()
def measure(model, row):
    durations, outputs = [], []
    hidden = None
    for x, evidence in zip(row.x, row.links, strict=True):
        t = time.perf_counter()
        roles, risk, choices, hidden = model(x[None,None], evidence[None,None], hidden)
        request = roles[0,0].softmax(-1)[1]
        safe = 1-risk[0,0].sigmoid()
        confidence = min(request.item(), safe.item())
        logits = choices[0,0]
        scores = logits.softmax(-1)
        best = int(scores.argmax())
        vote = (best,min(confidence,scores[best].item()))
        durations.append(1000*(time.perf_counter()-t))
        # Control on the same features after removing the requested title.
        # Excluded from the ordinary head cost.
        reduced = logits.clone()
        reduced[row.target] = -torch.inf
        scores = reduced.softmax(-1)
        best = int(scores.argmax())
        outputs.append((vote,(best,min(confidence,scores[best].item())),confidence))
    return outputs,durations
