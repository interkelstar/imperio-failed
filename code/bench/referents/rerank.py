"""Independent local source and passage scoring. No actuator, screen or microphone."""
from copy import deepcopy
from hashlib import sha256
import json
from math import isfinite
import os
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock, time_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE))
from reranker_data import data


PURPOSE = ('Given a Russian request, identify the specific document the user actually wants '
           'brought into view now. Resolve any correction and exclude withdrawn or quoted requests. '
           'Do not select a source merely because it might answer a question.')
ANSWER = ('Given a Russian question, retrieve a passage that directly provides the requested '
          'information for the correct subject and meets all constraints in the request.')
# Use the model's message delimiters and the yes/no format of the upstream scorer.
HEAD = ('<|im_start|>system\nDecide if the Document satisfies the Query and the Instruct. '
        'Answer only "yes" or "no".<|im_end|>\n<|im_start|>user\n')
TAIL = '<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'


def safe(text):
    return json.dumps(text, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e')


def offline(event, _):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise PermissionError('Local benchmark')


def load(mode):
    sys.addaudithook(offline)
    folder = data()
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                      HF_HOME=str(folder/'cache'), TORCH_COMPILE_DISABLE='1', OMP_NUM_THREADS='3',
                      OPENBLAS_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false', MKL_NUM_THREADS='3',
                      CUDA_VISIBLE_DEVICES='', USE_TF='0')
    sys.path.insert(0, str(ROOT/'.local/lab'))
    import torch
    torch.set_num_threads(3)
    torch.set_num_interop_threads(1)
    torch.manual_seed(7)
    from safetensors.torch import load_file
    from transformers.models.qwen3.modeling_qwen3 import Qwen3Config, Qwen3Model, Qwen3RotaryEmbedding
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(str(folder/'tokenizer.json'))
    cfg = Qwen3Config.from_dict(json.loads((folder/'config.json').read_bytes()))
    assert cfg.tie_word_embeddings and cfg.num_hidden_layers == 28
    cfg._attn_implementation = 'sdpa'
    with torch.device('meta'):
        model = Qwen3Model(cfg)
    weights = load_file(str(folder/'model.safetensors'), device='cpu')
    assert all(name.startswith('model.') for name in weights)
    model.load_state_dict({k.removeprefix('model.'): v for k,v in weights.items()}, assign=True)
    del weights
    model.rotary_emb = Qwen3RotaryEmbedding(cfg, device='cpu')
    model.eval().requires_grad_(False)
    assert all(t.device.type == 'cpu' for t in (*model.parameters(), *model.buffers()))
    model.float()
    if mode == 'int8':
        from torch.ao.quantization import quantize_dynamic
        from torch.ao.nn.quantized.dynamic import Linear
        quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8, inplace=True)
        assert sum(isinstance(m,Linear) for m in model.modules()) == 28*7
    else:
        assert mode == 'fp32'
    def tokens(text):
        return tok.encode(text, add_special_tokens=False).ids
    final = [tok.token_to_id(x) for x in ('yes','no')]
    assert [[v] for v in final] == [tokens(x) for x in ('yes','no')]
    output = model.embed_tokens.weight[final].contiguous()
    static = {}
    tail = tokens(TAIL)

    @torch.inference_mode()
    def rank(task, words, options, *, fast=True):
        # The static prefix may persist. Never share words or outcomes
        # across utterances. Each document sees only its own continuation.
        prefix = tokens(HEAD+'<Instruct>: '+task+'\n<Query>:')
        def item(doc):
            return tokens(' '+safe(words)+'\n<Document>: '+safe(doc))+tail
        separate = [item(doc) for doc in options]
        n = len(options)
        assert 1 <= n <= 24 and max(map(len,separate))+len(prefix) <= 512
        if fast:
            if task not in static:
                static[task] = model(input_ids=torch.tensor([prefix]), use_cache=True).past_key_values
            cache = deepcopy(static[task])
            common = 0
            for group in zip(*separate):
                if len(set(group)) != 1:
                    break
                common += 1
            shared = min(common, min(map(len,separate))-1)
            if shared:
                cache = model(input_ids=torch.tensor([separate[0][:shared]]), use_cache=True,
                              past_key_values=cache).past_key_values
            cache.batch_repeat_interleave(n)
            separate = [ids[shared:] for ids in separate]
        else:
            cache = None
            separate = [prefix+ids for ids in separate]
        last = [len(ids)-1 for ids in separate]
        # All padding is strictly to the right of the scored position.
        # The causal mask rules it out. No token from another document
        # can enter a branch's attention.
        block = torch.tensor([ids+[cfg.bos_token_id]*(max(last)+1-len(ids)) for ids in separate])
        state = model(input_ids=block, past_key_values=cache, use_cache=fast).last_hidden_state
        logits = torch.nn.functional.linear(state[range(n),last], output)
        scores = (logits[:,0]-logits[:,1]).tolist()
        assert all(map(isfinite,scores))
        return scores
    return rank


def choice(scores, unique):
    if not scores:
        return None
    best = max(scores)
    if scores.count(best) != 1 or unique and sum(s > 0 for s in scores) != 1:
        return None
    return scores.index(best)


def evaluate(rows, logs):
    assert [r['id'] for r in rows] == [e['id'] for e in logs]
    for r,e in zip(rows,logs):
        for key in ('tabs','lines'):
            assert len(r.get(key,())) == len(e.get(key,()))
            assert all(map(isfinite,e.get(key,())))
    for key, target in (('tabs','target'), ('lines','answer')):
        pairs = [(r[target],e[key]) for r,e in zip(rows,logs) if r.get(key)]
        if not pairs:
            continue
        for unique in (False,True):
            good = wrong = extra = missing = clean = 0
            for expected, scores in pairs:
                selected = choice(scores,unique)
                if key == 'tabs' and selected == 0:
                    selected = None
                if expected is None:
                    if selected is None: clean += 1
                    else: extra += 1
                elif selected == expected: good += 1
                elif selected is None: missing += 1
                else: wrong += 1
            print(key,'only-yes' if unique else 'top',dict(good=good, wrong=wrong, missing=missing,
                                                          extra=extra, clean=clean))
            changes = [choice(e[key],unique) != choice(e[key+'_plain'],unique)
                       for e in logs if key+'_plain' in e]
            print('branch decision differences',sum(changes),'of',len(changes))
        timings = [x[key+'_ms'] for x in logs if x.get(key)]
        print(key, 'median / maximum ms', median(timings), max(timings))
    for unique in (False,True):
        for location in ('stay','visit'):
            subset = [(r,e) for r,e in zip(rows,logs) if r.get('lines') and
                      ('stay' if r['target'] is None else 'visit') == location]
            if not subset:
                continue
            hits = sum((choice(e['tabs'],unique) or None) == r['target'] and
                       choice(e['lines'],unique) == r['answer'] for r,e in subset)
            print('joint',location,'only-yes' if unique else 'top',hits,'of',len(subset))
    print('full versus branched maximum absolute logit gap', max(x['diff'] for x in logs))


def replay(rows, mode, digest):
    import psutil
    # Keep revision/profile.py out of the model's stdlib import path.
    sys.path.insert(0,str(HERE.parent/'revision'))
    try:
        from startup_trace import memory, exclusive, check_idle
    finally:
        sys.path.pop(0)
    def check(margin):
        info = memory()
        assert min(info['available'], info['headroom']) > margin, info
        assert not psutil.Process().net_connections()
        return info
    with exclusive():
        check_idle()
        print(check(6144), flush=True)
        start = clock()
        rank = load(mode)
        print('loaded',mode, round(clock()-start,3),check(2304),flush=True)
        path = ROOT/'.local'/f'scores-{mode}-{time_ns()}.jsonl'
        print(path,flush=True)
        events = []
        with path.open('x',encoding='utf8',newline='\n') as stream:
            for i,row in enumerate(rows):
                event = dict(id=row['id'], mode=mode, digest=digest, diff=0)
                for key, task in (('tabs',PURPOSE),('lines',ANSWER)):
                    if not row.get(key):
                        continue
                    check(2048)
                    start = clock()
                    scores = rank(task,row['speech'],row[key])
                    event[key+'_ms'] = round((clock()-start)*1000,3)
                    event[key] = scores
                    if i%10 == 0 or i == len(rows)-1:
                        plain = rank(task,row['speech'],row[key],fast=False)
                        gap = max(abs(a-b) for a,b in zip(plain,scores,strict=True))
                        event[key+'_plain'] = plain
                        event['diff'] = max(gap,event['diff'])
                        if mode == 'fp32':
                            assert gap < .01, gap
                event['memory'] = check(2048)
                event['peak_private'] = psutil.Process().memory_info().peak_pagefile >> 20
                events.append(event)
                print(json.dumps(event),file=stream,flush=True)
                if i%10 == 0:
                    print(i,row['id'],event['tabs_ms'],event['peak_private'],flush=True)
        print('journal',sha256(path.read_bytes()).hexdigest())
        evaluate(rows,events)


if __name__ == '__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    action, dataset, digest, *rest = sys.argv[1:]
    raw = (HERE/dataset).read_bytes()
    assert sha256(raw).hexdigest() == digest
    rows = list(map(json.loads,raw.decode('utf-8-sig').splitlines()))
    assert len(rows) == len({row['id'] for row in rows}) == 48
    if action == 'audit':
        journal, = rest
        logs = list(map(json.loads,Path(journal).read_bytes().splitlines()))
        assert all(x['digest'] == digest for x in logs)
        evaluate(rows,logs)
    else:
        assert not rest and action in ('fp32','int8','probe')
        replay(rows[:2] if action == 'probe' else rows, 'fp32' if action == 'probe' else action, digest)
