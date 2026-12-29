"""CPU-only study. Word roles and directed relations from unrestricted speech."""
import os
import sys
import time
from hashlib import file_digest
import json
from pathlib import Path


def offline(event, args):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline experiment')


sys.addaudithook(offline)
os.environ.update(OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', OMP_NUM_THREADS='1',
                  TOKENIZERS_PARALLELISM='false', TORCH_COMPILE_DISABLE='1',
                  HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1')
sys.path.insert(0, str(Path(__file__).resolve().parent))
import material as data
sys.path[:0] = [str(data.ROOT/'src'), str(data.ROOT/'.local/lab')]
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
from next_relevance import Retrieval

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
SEED = 14703


def encoder():
    pins = json.loads((data.ROOT/'packaging/weights.json').read_bytes())
    for name in ('next-e5/tokenizer.json', 'next-e5/model.onnx'):
        with (data.ROOT/'.local'/name).open('rb') as f:
            assert file_digest(f, 'sha256').hexdigest() == pins[name]
    return Retrieval()


def encode(model, texts):
    rows = model.tokens.encode_batch(texts)
    _, vectors = model.features(texts)
    assert vectors is not None, 'Truncated input'
    for text, row, matrix in zip(texts, rows, vectors, strict=True):
        words = []
        start = 0
        for word in text.split():
            end = start+len(word)
            part = [i for i,(l,r) in enumerate(row.offsets) if l != r and l < end and start < r]
            assert part
            words.append(matrix[part].mean(0))
            start = end+1
        yield torch.from_numpy(np.stack(words))


class Relations(nn.Module):
    """Estimate speech scope, token roles, and which remaining needs bind to a source."""
    def __init__(self, width, linked):
        super().__init__()
        self.linked = linked
        self.project = nn.Sequential(nn.Dropout(.18), nn.Linear(width, 64), nn.GELU())
        self.word = nn.Sequential(nn.Linear(64*3, 64), nn.GELU(), nn.Dropout(.2))
        self.arc = nn.Linear(64, 32*2)
        self.relation = nn.Parameter(torch.empty(4,32,32))
        nn.init.xavier_uniform_(self.relation)
        self.roles = nn.Linear(64, 5)
        self.mode = nn.Linear(128, 3)
        self.needs = nn.Linear(128, 2)

    def forward(self, x, mask):
        a = self.project(x)*mask.unsqueeze(-1)
        n = a.size(1)
        ctx = F.pad(a, (0,0,1,1))
        z = self.word(torch.cat((ctx[:,:n], a, ctx[:,2:]), dim=-1))
        pooled = torch.cat(((z*mask.unsqueeze(-1)).sum(1)/mask.sum(1,keepdim=True),
                            z.masked_fill(~mask.unsqueeze(-1), -1e5).amax(1)), dim=-1)
        scores = self.roles(z)
        links = None
        if self.linked:
            left, right = self.arc(z).chunk(2, dim=-1)
            links = torch.einsum('bnd,kde,bme->bnmk', left, self.relation, right)/5.66
        return scores, self.mode(pooled), self.needs(pooled), links


def fit(rows, linked):
    torch.manual_seed(SEED)
    values = torch.cat([x for x,_,_ in rows])
    mu, sd = values.mean(0), values.std(0).clamp(min=1e-4)
    model = Relations(values.size(-1), linked)
    opt = torch.optim.AdamW(model.parameters(), lr=.0025, weight_decay=.04)
    weights = torch.tensor([1., 1.8, 2.4, 1.8, 2.2])
    for epoch in range(24):
        for batch in torch.randperm(len(rows)).split(16):
            parts = [rows[int(i)] for i in batch]
            words = nn.utils.rnn.pad_sequence([(x-mu)/sd for x,_,_ in parts], batch_first=True)
            tags = nn.utils.rnn.pad_sequence([torch.tensor(y) for _,_,y in parts], batch_first=True,
                                            padding_value=-100)
            mask = tags != -100
            scores, scope, needs, links = model(words, mask)
            loss = F.cross_entropy(scores[mask], tags[mask], weight=weights)
            loss = loss + F.cross_entropy(scope, torch.tensor([m for _,m,_ in parts]))
            flags = torch.stack([(tags==k).any(1) for k in (3,4)], dim=-1)
            loss = loss + F.binary_cross_entropy_with_logits(needs, flags.float())
            if links is not None:
                # A word in an active source links to excluded, requested
                # evidence and further-action words. The null relation includes
                # sources and needs in different scopes.
                target = torch.zeros_like(links[...,0], dtype=torch.long)
                for k in (2,3,4):
                    target[(tags[:,:,None] == 1) & (tags[:,None,:] == k)] = k-1
                valid = mask[:,:,None] & mask[:,None,:]
                loss = loss + .55*F.cross_entropy(links[valid], target[valid],
                                                  weight=torch.tensor([1., 10., 10., 10.]))
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.)
            opt.step()
    model.eval()
    return model, mu, sd


@torch.inference_mode()
def predict(state, x):
    model, mu, sd = state
    scores, scope, needs, links = model(((x-mu)/sd)[None], torch.ones((1,len(x)), dtype=torch.bool))
    p = scope[0].softmax(-1)
    tags = scores[0].argmax(-1)
    wanted = needs[0].sigmoid()
    signals = [(tags==k).any().item() for k in (3,4)]
    if links is not None and (tags==1).any():
        relations = links[0].argmax(-1)[tags==1]
        signals = [v or (relations == k).any().item() for k,v in enumerate(signals, start=2)]
    obligations = [v or prob >= .5 for v, prob in zip(signals, wanted.tolist())]
    return dict(mode=data.SCOPE[p.argmax().item()], roles=tags.tolist(),
                away=round(p[2].item(),5), need=obligations, probs=wanted.tolist())


def train():
    start = time.perf_counter()
    model = encoder()
    raw = list(data.examples())
    rows = []
    for i in range(0,len(raw),8):
        batch = raw[i:i+8]
        vectors = encode(model, [r[0] for r in batch])
        rows.extend((x,m,y) for x,(_,m,y) in zip(vectors,batch,strict=True))
    trained = {k:fit(rows,k=='linked') for k in ('flat','linked')}
    print('fit_seconds', round(time.perf_counter()-start,2), 'training', len(rows))
    return model, trained, {r[0] for r in raw}
