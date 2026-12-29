"""Independent of scene data. Learn the responsible party and two argument spans."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import random
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LABELS = ('none','visit','self','ask','show')
AGENT = (3,4)
SEED = 274691


@dataclass(frozen=True)
class Request:
    text: str
    task: int
    pieces: tuple

    @property
    def actor(self):
        return 2 if self.task in AGENT else int(self.task == 2)


def request(raw, key):
    # Only annotations are segmented by hand. At inference the entire
    # normalized speech goes into both models, with no tag information.
    assert key in LABELS
    task = LABELS.index(key)
    tokens = []
    roles = []
    active = ''
    opened = set()
    word = ''
    for fragment in raw.replace('<',' <').replace('>','> ').split():
        if fragment in ('<s>','<q>'):
            assert not active and fragment not in opened
            active = fragment
            opened.add(active)
        elif fragment in ('</s>','</q>'):
            assert active == '<'+fragment[2:]
            active = ''
        else:
            assert '<' not in fragment and '>' not in fragment
            for c in fragment.casefold()+' ':
                if c.isalnum():
                    word += c
                elif word:
                    tokens.append(word)
                    roles.append(0 if not active else 1 if active == '<s>' else task)
                    word = ''
    assert not active and tokens and ({k for k in roles if k} ==
                                      ({1,task} if task else set()))
    text = ' '.join(tokens)
    assert text == normalize(raw.replace('<s>','').replace('</s>','')
                            .replace('<q>','').replace('</q>',''))
    return Request(text,task,tuple(roles))


def normalize(text):
    return ' '.join(''.join(c if c.isalnum() else ' ' for c in text.casefold()).split())


def groups(input_rows):
    seen = set()
    for raw in input_rows:
        row = {key:request(raw[key],key) for key in LABELS}
        for item in row.values():
            assert item.text not in seen
            seen.add(item.text)
        yield row


def training():
    rows = []
    for author in ('a','b'):
        entries = [json.loads(s) for s in (HERE/f'train_{author}.jsonl').read_text('utf8').splitlines()]
        assert len(entries)==36 and all(set(e)==set(LABELS) for e in entries)
        rows.extend(entries)
    return [v for group in groups(rows) for v in group.values()]


def encoders(name):
    def offline(event,_):
        if event in ('socket.connect','socket.sendto','socket.getaddrinfo'):
            raise OSError('Offline experiment')
    sys.addaudithook(offline)
    os.environ.update(CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='2', MKL_NUM_THREADS='2',
                      OPENBLAS_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false', USE_TF='0',
                      HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                      TRANSFORMERS_OFFLINE='1', TORCH_COMPILE_DISABLE='1')
    sys.path[:0] = [str(ROOT),str(ROOT/'.local/lab'),str(ROOT/'src')]
    from bench.safety import assets
    if name == 'mini':
        from bench.listener import ranker
        torch, module, _ = ranker.load()
        width = 384
        directory = assets.LAB/'mini'
        tail = module.blocks[-2:]
        start = module.start
        def resume(pair):
            h,mask = pair
            for layer in tail:
                h = layer(h,mask)
            return h
        pad = 1
    else:
        assert name == 'russian'
        directory,_ = assets.verify('russian')
        os.environ['HF_HOME'] = str(directory.parent/'cache')
        import torch
        torch.set_num_threads(2)
        torch.set_num_interop_threads(1)
        from safetensors.torch import load_file
        from transformers import ModernBertConfig, ModernBertForSequenceClassification
        cfg = ModernBertConfig.from_dict(json.loads((directory/'config.json').read_bytes()))
        cfg._attn_implementation = 'eager'
        cfg.compile_model = False
        wrapper = ModernBertForSequenceClassification(cfg)
        wrapper.load_state_dict(load_file(str(directory/'model.safetensors'),device='cpu'),strict=True)
        module = wrapper.model.eval().requires_grad_(False)
        width = cfg.hidden_size
        pad = cfg.pad_token_id
        tail = module.layers[-4:]
        def resume(pair):
            h,kw = pair
            for layer,args in zip(tail,kw,strict=True):
                h = layer(h,**args)
            return module.final_norm(h)
        def start(x):
            latent = []
            def capture(_layer,args,kwargs):
                latent.append((args[0],kwargs))
            hooks = [layer.register_forward_pre_hook(capture,with_kwargs=True) for layer in tail]
            try:
                full = module(input_ids=x,attention_mask=x.ne(pad).long()).last_hidden_state
            finally:
                for hook in hooks:
                    hook.remove()
            pair = latent[0][0],[kw for _,kw in latent]
            assert torch.allclose(resume(pair),full,atol=1e-5,rtol=1e-5)
            return pair
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(str(directory/'tokenizer.json'))
    tok.no_truncation()
    tok.enable_padding(pad_id=pad,pad_token=tok.id_to_token(pad))
    def batch(texts):
        enc = tok.encode_batch(texts)
        ids,alignment = [],[]
        for text, e in zip(texts,enc,strict=True):
            assert not e.overflowing and len(e.ids)<=160
            ids.append(e.ids)
            indexes = []
            for lo,hi in e.offsets:
                while lo<hi and text[lo].isspace():
                    lo+=1
                indexes.append(text[:lo].count(' ') if lo<hi else -1)
            assert set(indexes)==set(range(-1,len(text.split())))
            alignment.append(indexes)
        return torch.tensor(ids),alignment
    def full(x):
        if name == 'mini':
            return resume(start(x))
        return module(input_ids=x,attention_mask=x.ne(pad).long()).last_hidden_state
    return torch,width,tail,batch,start,resume,full,module


def fit(rows, name, *, export=None):
    begin = time.perf_counter()
    torch,width,tail,batch,start,resume,full,module = encoders(name)
    torch.manual_seed(SEED)
    from torch import nn
    from torch.nn import functional as f
    rng = random.Random(SEED)
    # Word scores encode both the operand and who must obtain it.
    class Frame(nn.Module):
        def __init__(self):
            super().__init__()
            self.parts = nn.Linear(width,5)
            self.agent = nn.Linear(width,3)
            self.scope = nn.Linear(width,5)
            self.drop = nn.Dropout(.12)

        def forward(self,h):
            x = self.drop(h)
            return self.parts(x),self.agent(x[:,0]),self.scope(x[:,0])

    frame = Frame()
    loaded = time.perf_counter()
    rows = list(rows)
    rng.shuffle(rows)
    cache = []
    with torch.no_grad():
        for i in range(0,len(rows),15):
            values = rows[i:i+15]
            x,indexes = batch([v.text for v in values])
            labels = [[v.pieces[k] if k>=0 else -100 for k in row]
                      for v,row in zip(values,indexes,strict=True)]
            cache.append((start(x),torch.tensor(labels),torch.tensor([v.actor for v in values]),
                          torch.tensor([v.task for v in values])))
    cached = time.perf_counter()
    print(name,len(rows),'load',round(loaded-begin,2),'cache',round(cached-loaded,2),flush=True)
    tail.requires_grad_(True)
    optim = torch.optim.AdamW([dict(params=frame.parameters(),lr=.0015),
                               dict(params=tail.parameters(),lr=3e-5)],weight_decay=.01)
    parts_weight = torch.tensor([.45,1.,1.5,1.5,1.5])
    for epoch in range(9):
        rng.shuffle(cache)
        total = 0.
        for pair,parts,actor,task in cache:
            optim.zero_grad(set_to_none=True)
            p,a,t = frame(resume(pair))
            loss = (f.cross_entropy(t,task)+.7*f.cross_entropy(a,actor)
                    +f.cross_entropy(p.flatten(0,1),parts.flatten(),weight=parts_weight))
            assert torch.isfinite(loss)
            loss.backward()
            nn.utils.clip_grad_norm_([*tail.parameters(),*frame.parameters()],1.)
            optim.step()
            total += loss.item()*len(actor)
        print('epoch',epoch+1,round(total/len(rows),4),round(time.perf_counter()-cached,2),flush=True)
    del optim,cache
    frame.eval().requires_grad_(False)
    tail.requires_grad_(False)
    if export is not None:
        export(module,frame,batch)

    @torch.inference_mode()
    def predict(text):
        text = normalize(text)
        x,(idx,) = batch([text])
        p,a,t = frame(full(x))
        assert torch.isfinite(p).all() and torch.isfinite(a).all() and torch.isfinite(t).all()
        indexes = torch.tensor(idx)
        word = torch.stack([p[0,indexes==k].mean(0) for k in range(len(text.split()))])
        return (word.argmax(1).tolist(),a[0].softmax(0).tolist(),t[0].softmax(0).tolist())
    return predict


if __name__ == '__main__':
    print('examples',len(training()))
