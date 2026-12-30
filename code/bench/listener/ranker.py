"""Train an order-equivariant cross-encoder with separate speech and screen lanes.

Offline experiment only. No serialization of model state and no dispatch.
The same shared network encodes the utterance alone and paired once with
each title. There is no cross-row attention. Titles cannot affect the
speech-only score. All candidates participate in one listwise loss.
"""
import json
import os
from pathlib import Path
import random
import sys
from time import perf_counter as clock


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SEED = 60137


def offline(event, _):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline experiment')


def load():
    sys.addaudithook(offline)
    os.environ.update(CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='2', MKL_NUM_THREADS='2',
                      OPENBLAS_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false', USE_TF='0',
                      HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                      TRANSFORMERS_OFFLINE='1', TORCH_COMPILE_DISABLE='1')
    sys.path[:0] = [str(ROOT), str(ROOT/'.local/lab')]
    import numpy as np
    import torch
    from torch import nn
    from torch.nn import functional as f
    from bench.safety import assets, paired_graph
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.manual_seed(SEED)
    directory = assets.verify('mini')[0]
    cfg = json.loads((directory/'config.json').read_bytes())
    assert (cfg['hidden_size'],cfg['num_attention_heads'],cfg['num_hidden_layers'])==(384,12,6)
    # This interpreter already has torch and numpy. Add only the local
    # protobuf definitions to read the verified data-only checkpoint.
    from importlib.util import module_from_spec, spec_from_file_location
    proto = ROOT/'.local/rai/inspect'
    sys.path.append(str(proto))
    spec = spec_from_file_location('listener_onnx_pb2',proto/'onnx/onnx_ml_pb2.py')
    pb = module_from_spec(spec)
    spec.loader.exec_module(pb)
    model = pb.ModelProto()
    model.ParseFromString((directory/'model.onnx').read_bytes())
    sources = {}
    for node in model.graph.node:
        if node.op_type=='MatMul' and node.input[-1].startswith('onnx::'):
            # PyTorch's ONNX exporter moves this transpose into the weights.
            sources[node.input[-1]]=node.name.strip('/').removesuffix('/MatMul').replace('/','.')+'.weight'
    tensors={}
    for weight in model.graph.initializer:
        key=sources.get(weight.name,weight.name)
        if not key.startswith('roberta.'):
            continue
        assert weight.data_type==pb.TensorProto.FLOAT and key not in tensors
        data = torch.frombuffer(bytearray(weight.raw_data), dtype=torch.float32).reshape(*weight.dims)
        tensors[key] = data.T.contiguous() if weight.name in sources else data
    del model, data, weight

    class Block(nn.Module):
        def __init__(self, number):
            super().__init__()
            prefix = f'roberta.encoder.layer.{number}.'
            for attr, path, width, size in (
                ('q','attention.self.query',384,384), ('k','attention.self.key',384,384),
                ('v','attention.self.value',384,384), ('out','attention.output.dense',384,384),
                ('mix','intermediate.dense',384,1536), ('project','output.dense',1536,384),
                ('norm','attention.output.LayerNorm',384,None),
                ('post','output.LayerNorm',384,None)):
                op = nn.Linear(width,size) if size else nn.LayerNorm(width,eps=cfg['layer_norm_eps'])
                op.load_state_dict({k:tensors.pop(prefix+path+'.'+k) for k in ('weight','bias')})
                setattr(self,attr,op)

        def forward(self,x,mask):
            b,n,_ = x.shape
            def heads(v):
                return v.reshape(b,n,12,32).transpose(1,2)
            v=f.scaled_dot_product_attention(heads(self.q(x)),heads(self.k(x)),heads(self.v(x)),mask)
            x=self.norm(x+self.out(v.transpose(1,2).reshape(b,n,384)))
            return self.post(x+self.project(f.gelu(self.mix(x))))

    class Ranker(nn.Module):
        def __init__(self):
            super().__init__()
            self.blocks=nn.ModuleList(Block(i) for i in range(6))
            for attr, name in [('token','word_embeddings.weight'), ('position','position_embeddings.weight'),
                               ('segment','token_type_embeddings.weight'), ('gamma','LayerNorm.weight'),
                               ('beta','LayerNorm.bias')]:
                self.register_buffer(attr,tensors.pop('roberta.embeddings.'+name))
            assert not tensors
            self.blocks.requires_grad_(False)
            self.blocks[-2:].requires_grad_(True)
            self.score=nn.Linear(384,3)

        def start(self,x):
            valid=x.ne(1)
            mask=valid[:,None,None,:]
            p=valid.long().cumsum(1)*valid+1
            h=f.embedding(x,self.token)+self.segment[0]+f.embedding(p,self.position)
            h=f.layer_norm(h,(384,),self.gamma,self.beta,cfg['layer_norm_eps'])
            for layer in self.blocks[:-2]:
                h=layer(h,mask)
            return h,mask

        def finish(self,h,mask):
            for layer in self.blocks[-2:]:
                h=layer(h,mask)
            return h[:,0]

        def forward(self,cache,rows):
            features=self.finish(*cache)
            scores=self.score(f.dropout(features,.1,self.training))[rows]
            # One null alternative and one completely speech-only binary
            # score. Padding rows map to -1 and cannot win a list.
            choice=torch.cat((scores[:,:1,0],scores[:,1:,1]),1)
            return choice.masked_fill(rows<0,-1e4),scores[:,0,2]

    net=Ranker().eval()
    oracle=paired_graph.Encoder(directory)
    tokenizer=oracle.tokenizer

    def batch(block):
        ids, offsets, labels=[],[],[]
        for words,titles,target in block:
            assert -1<=target<len(titles)
            labels.append(target+1)
            offsets.append(list(range(len(ids),len(ids)+len(titles)+1)))
            for title in (None,*titles):
                e=tokenizer.encode(words,title)
                if e.overflowing or len(e.ids)>192:
                    raise ValueError('Refuse oversized input')
                ids.append(e.ids)
        def pad(values,value):
            longest=max(map(len,values))
            return torch.tensor([v+[value]*(longest-len(v)) for v in values],dtype=torch.long)
        return pad(ids,1),pad(offsets,-1),torch.tensor(labels)

    words='Тишина на летней набережной.'
    titles=('Светлый переулок','Светофор у сквера','Morning promenade')
    x,rows,_=batch([(words,titles,-1)])
    with torch.no_grad():
        cls=net.finish(*net.start(x))
        reference=torch.tensor(np.stack([oracle(words,t)[0] for t in (None,*titles)])).float()
        gap=(cls-reference).abs().max().item()
        assert gap < 2e-4, gap
    del oracle
    print(json.dumps(dict(stage='weights',max_cls_error=gap)),flush=True)
    return torch,net,batch


def data():
    sys.path.insert(0,str(HERE))
    import routes, choices
    rows=list(routes.ROWS)+list(choices.ROWS)
    samples=[]
    groups={}
    seen=set()
    for kind,raw,titles,target in rows:
        assert (kind in ('visit','stay') and type(target)==int and target!=0 and -1<=target<len(titles)
                and (kind=='visit')==(target>0) and raw.count('|')<=1
                and 3<=len(titles)<=6 and len(titles)==len(set(titles)))
        # The marker is inserted at an existing character boundary.
        # Do not introduce a positive-only space before punctuation.
        text=' '.join(raw.replace('|','').split())
        assert (text,titles) not in seen
        seen.add((text,titles))
        g=groups.setdefault(titles,[])
        g.append((text,titles,target))
        if '|' in raw:
            assert target>0
            prefix=raw.partition('|')[0].strip()
            if prefix and len(prefix)<len(text):
                g.append((prefix,titles,target))
    # No title strip is seen by both calibration and training.
    ids=list(groups)
    random.Random(SEED).shuffle(ids)
    cal=ids[::6]
    for key in ids:
        if key not in cal:
            samples.extend(groups[key])
    return samples,[r for key in cal for r in groups[key]]


def train(samples,cal):
    start=clock()
    torch,net,batch=load()
    rng=random.Random(SEED)
    rows=list(samples)
    rng.shuffle(rows)
    cache=[]
    with torch.no_grad():
        for i in range(0,len(rows),8):
            x,index,y=batch(rows[i:i+8])
            cache.append((net.start(x),index,y))
    cached=clock()
    print(json.dumps(dict(stage='cache',samples=len(rows),cal=len(cal),seconds=round(cached-start,2))),flush=True)
    optimizer=torch.optim.AdamW([dict(params=net.blocks[-2:].parameters(),lr=3e-5),
                                 dict(params=net.score.parameters(),lr=1e-3)], weight_decay=.01)
    f=torch.nn.functional
    net.train()
    for epoch in range(7):
        loss_sum=correct=0
        rng.shuffle(cache)
        for hidden,index,y in cache:
            optimizer.zero_grad(set_to_none=True)
            logits,request=net(hidden,index)
            loss=f.cross_entropy(logits,y)+.5*f.binary_cross_entropy_with_logits(request,(y>0).float())
            assert torch.isfinite(loss)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            optimizer.step()
            correct+=int((logits.argmax(1)==y).sum().item())
            loss_sum+=loss.item()*len(y)
        print(json.dumps(dict(stage='fit',epoch=epoch+1,loss=round(loss_sum/len(rows),4),
                              correct=correct,seconds=round(clock()-cached,2))),flush=True)
    del cache,optimizer
    net.eval()

    @torch.inference_mode()
    def predict(words,titles):
        x,index,_=batch([(words,titles,-1)])
        logits,request=net(net.start(x),index)
        values,indices=torch.topk(logits[0],2)
        return int(indices[0])-1,float(values[0]-values[1]),float(request[0])

    # The strict joint threshold exceeds the largest erroneous positive
    # confidence on the disjoint calibration strips. No held adjustment.
    hits=mistakes=0
    strict=0.
    for words,titles,want in cal:
        target,gap,voice=predict(words,titles)
        reverse=predict(words,tuple(reversed(titles)))
        assert (target<0 and reverse[0]<0 or target>=0 and target+reverse[0]==len(titles)-1)
        if target>0 and min(gap,voice)>0:
            hits+=int(target==want)
            if target!=want:
                strict=max(strict,min(gap,voice))
                mistakes+=1
    print(json.dumps(dict(stage='calibration',positive=sum(t>=0 for _,_,t in cal),hits=hits,
                          false=mistakes,strict=strict,seconds=round(clock()-start,2))),flush=True)
    return predict,strict


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
    if sys.argv[1:]==['--weights']:
        load()
    elif sys.argv[1:]==['--train']:
        train(*data())
    else:
        samples,cal=data()
        print(len(samples),len(cal))
