"""Local CPU training in memory. No remote model code, checkpoints or actions."""
import json
import os
from pathlib import Path
import random
import sys
from time import perf_counter as clock

BENCH = Path(__file__).resolve().parents[1]
SEED = 37051


def offline(event, _):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline experiment')


def train(rows, *, frozen=False):
    sys.addaudithook(offline)
    sys.path[:0] = [str(BENCH/'safety'), str(BENCH.parent/'.local/lab')]
    os.environ.update(CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='2', MKL_NUM_THREADS='2',
                      OPENBLAS_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false', USE_TF='0',
                      HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                      TRANSFORMERS_OFFLINE='1', TORCH_COMPILE_DISABLE='1')
    start = clock()
    from assets import verify
    directory, size = verify('russian')
    os.environ['HF_HOME'] = str(directory.parent/'cache')
    import torch
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.manual_seed(SEED)
    from torch import nn
    from torch.nn import functional as F
    from safetensors.torch import load_file
    from transformers import ModernBertConfig, ModernBertForSequenceClassification
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_file(str(directory/'tokenizer.json'))
    cfg = ModernBertConfig.from_dict(json.loads((directory/'config.json').read_bytes()))
    cfg._attn_implementation = 'eager'
    cfg.compile_model = False
    wrapper = ModernBertForSequenceClassification(cfg)
    wrapper.load_state_dict(load_file(str(directory/'model.safetensors'), device='cpu'), strict=True)
    base = wrapper.model.eval().requires_grad_(False)
    if len(base.layers) != 22 or cfg.hidden_size != 768:
        raise ValueError('Unexpected encoder')
    tokenizer.no_truncation()
    tokenizer.enable_padding(pad_id=cfg.pad_token_id, pad_token=tokenizer.id_to_token(cfg.pad_token_id))
    # One pointer to the last character-bearing token of the request span.
    # Token zero is a learned abstention. Auxiliary token membership is
    # trained through the entire prefix and excludes padding and specials.
    head = nn.Linear(cfg.hidden_size, 2)

    def batch(texts):
        enc = tokenizer.encode_batch(texts)
        if any(e.overflowing or len(e.ids) > 160 or e.ids[0] != cfg.cls_token_id for e in enc):
            raise ValueError('Invalid tokenization or oversized input')
        ends = []
        for text, e in zip(texts, enc):
            token_ends = []
            for lo, hi in e.offsets:
                while hi > lo and not text[hi-1].isalnum():
                    hi -= 1
                token_ends.append(hi if hi > lo else 0)
            ends.append(token_ends)
        inputs = dict(input_ids=torch.tensor([e.ids for e in enc]),
                      attention_mask=torch.tensor([e.attention_mask for e in enc]))
        return inputs, torch.tensor(ends)

    def scores(hidden, ends):
        pointer, inside = head(hidden).unbind(-1)
        valid = ends > 0
        valid[:, 0] = True
        return pointer.masked_fill(~valid, -1e4), inside

    # Keep frozen layers 0..19 off the repeated training path. Capture
    # their real output and the masks/rotary positions prepared by this
    # local Transformers build. No tensor from a test utterance is cached.
    cached = []
    rng = random.Random(SEED)
    rows = list(rows)
    rng.shuffle(rows)
    loaded = clock()
    tail = base.layers[-2:]

    def resume(entry):
        hidden, kwargs = entry
        for layer, kw in zip(tail, kwargs, strict=True):
            hidden = layer(hidden, **kw)
        return base.final_norm(hidden)

    with torch.no_grad():
        for i in range(0, len(rows), 16):
            block = rows[i:i+16]
            inputs, ends = batch([text for text, _ in block])
            labels = torch.tensor([offset for _, offset in block])[:, None]
            match = ends == labels
            if not match.any(1).all():
                raise ValueError('A training span ends inside an indivisible token')
            gold = match.long().argmax(1)
            member = ((ends > 0) & (ends <= labels)).float()
            captured = []

            def save_args(module, args, kwargs):
                captured.append((args[0], kwargs))

            hooks = [layer.register_forward_pre_hook(save_args, with_kwargs=True) for layer in tail]
            try:
                full = base(**inputs).last_hidden_state
            finally:
                for hook in hooks:
                    hook.remove()
            entry = captured[0][0], [kw for _, kw in captured]
            if not torch.allclose(resume(entry), full, atol=1e-5, rtol=1e-5):
                raise ValueError('Frozen-prefix replay differs from full forward pass')
            cached.append((entry, ends, gold, member))

    precomputed = clock()
    if not frozen:
        tail.requires_grad_(True)
    opt = torch.optim.AdamW([dict(params=head.parameters(), lr=2e-3),
                             dict(params=tail.parameters(), lr=3e-5)], weight_decay=.01)
    losses = []
    for _ in range(6):
        rng.shuffle(cached)
        total = 0.
        for entry, ends, gold, member in cached:
            opt.zero_grad(set_to_none=True)
            pointer, inside = scores(resume(entry), ends)
            loss = F.cross_entropy(pointer, gold)
            valid = ends > 0
            loss = loss + .25*F.binary_cross_entropy_with_logits(inside[valid], member[valid])
            if not torch.isfinite(loss):
                raise ValueError('Non-finite training loss')
            loss.backward()
            nn.utils.clip_grad_norm_([*tail.parameters(), *head.parameters()], 1.)
            opt.step()
            total += loss.item()*len(gold)
        losses.append(round(total/len(rows), 4))

    del cached, opt
    base.eval().requires_grad_(False)
    head.eval().requires_grad_(False)
    print(json.dumps(dict(bytes=size, seed=SEED, frozen=frozen, fit=len(rows), losses=losses,
                          load_s=round(loaded-start, 2), cache_s=round(precomputed-loaded, 2),
                          train_s=round(clock()-precomputed, 2))), flush=True)

    @torch.inference_mode()
    def predict(text):
        inputs, ends = batch([text])
        pointer, _ = scores(base(**inputs).last_hidden_state, ends)
        confidence, index = pointer[0].softmax(-1).max(dim=0)
        if not torch.isfinite(confidence):
            raise ValueError('Non-finite prediction')
        return int(ends[0, index]), float(confidence) if index else 0.

    return predict
