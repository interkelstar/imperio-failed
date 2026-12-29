"""Fit one pair encoder, then score two numerical formats as extra vetoes only."""
from argparse import ArgumentParser
from collections import Counter
import gc
from hashlib import file_digest
import json
import math
import os
from pathlib import Path
import random
from statistics import median
import sys
import time


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pairs import ADMITTED, CONTROL, FIT, ROOT, TOTAL, evaluation, require, training

SEED = 274691
EPOCHS = 9
ACTORS = ROOT/'bench/actors'
LOCAL = ROOT/'.local'
GRAPH = LOCAL/'actors-graph'


def digest(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def offline(event, _):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline training only')


def identity():
    paths = (HERE/'experiment.py', HERE/'pairs.py', HERE/'README.md',
             ACTORS/'roles.py', ACTORS/'portable.py', ROOT/'bench/safety/assets.py')
    return {str(p.relative_to(ROOT)):digest(p) for p in paths}


def encode(tok, pair, pad):
    words, title = pair
    seq = tok.encode(words, title)
    segments = [-1 if k is None else k for k in seq.sequence_ids]
    require(not seq.overflowing and len(seq.ids) <= 160 and pad not in seq.ids
            and len(segments) == len(seq.ids) and set(segments) == {-1, 0, 1}
            and segments.count(-1) == 3, 'Empty, truncated or malformed pair')
    return seq.ids, segments


def learn(groups, folder):
    sys.path.insert(0, str(ACTORS))
    sys.path.append(str(GRAPH))
    import roles
    import portable
    start = time.perf_counter()
    torch, width, tail, single, prefix, resume, _, module = roles.encoders('russian')
    from tokenizers import Tokenizer
    from torch import nn
    from torch.nn import functional as f
    from bench.safety import assets

    # roles.encoders has already verified the full local safetensors snapshot.
    path = assets.LAB/'russian/tokenizer.json'
    require(digest(path) == assets.SOURCES['russian'][2]['tokenizer.json'], 'Tokenizer changed')
    tok = Tokenizer.from_file(str(path))
    tok.no_truncation()
    tok.no_padding()
    pad = module.config.pad_token_id
    torch.manual_seed(SEED)
    rng = random.Random(SEED)

    class Frame(nn.Module):
        def __init__(self):
            super().__init__()
            self.parts = nn.Linear(width, 5)
            self.agent = nn.Linear(width, 3)
            self.scope = nn.Linear(width, 5)
            self.drop = nn.Dropout(.12)

        def forward(self, hidden):
            h = self.drop(hidden)
            return self.parts(h), self.agent(h[:, 0]), self.scope(h[:, 0])

    frame = Frame()
    cache = []
    rng.shuffle(groups)
    with torch.no_grad():
        for i in range(0, len(groups), 2):
            encoded = [encode(tok, item, pad) for group in groups[i:i+2] for item in group]
            length = max(len(ids) for ids, _ in encoded)
            x = torch.tensor([ids+[pad]*(length-len(ids)) for ids, _ in encoded])
            sides = torch.tensor([side+[-1]*(length-len(side)) for _, side in encoded])
            cache.append((prefix(x), sides))
    cached = time.perf_counter()
    print('Topics', len(groups), 'pairs', 7*len(groups), 'load and cache s',
          round(cached-start, 3), flush=True)

    # The seven labels are properties of a full training topic in pairs.training.
    # No class or title index reaches the encoder. Pool only non-special tokens.
    role = torch.tensor([2, 0, 1, 0, 1, 2, 2]*2)
    wrong = torch.tensor([0, 0, 0, 0, 0, 1, 1]*2)
    coarse = torch.tensor([1, 0, 0, 0, 0, 2, 2]*2)
    fine = torch.tensor([2, 0, 1, 0, 1, 3, 4]*2)

    def objective(outputs, sides):
        p, a, t = outputs

        def pooled(which):
            mask = (sides == which).unsqueeze(-1)
            return (p*mask).sum(dim=1)/mask.sum(dim=1)

        speech = pooled(0)[:, :3]
        title = pooled(1)[:, 3:]
        # A contrast within the same named request suppresses a shortcut
        # based on request specificity alone. Compare near and distant misses.
        joint = (t[:, :3].logsumexp(1)-t[:, 3:].logsumexp(1)
                 +a[:, :2].logsumexp(1)-a[:, 2]+title[:, 0]-title[:, 1])/3
        topics = joint.reshape(-1, 7)
        ranking = f.softplus(1.+topics[:, 5:]-topics[:, :1]).mean()
        return (f.cross_entropy(t, fine, weight=t.new_tensor([.5, .5, 1., 1., 1.]))
                +.6*f.cross_entropy(a, coarse, weight=a.new_tensor([.25, 1., .5]))
                +.3*f.cross_entropy(speech, role)
                +.4*f.cross_entropy(title, wrong, weight=p.new_tensor([.4, 1.]))
                +.35*ranking)

    tail.requires_grad_(True)
    optimizer = torch.optim.AdamW([dict(params=frame.parameters(), lr=.0015),
                                   dict(params=tail.parameters(), lr=3e-5)], weight_decay=.01)
    losses = []
    for epoch in range(EPOCHS):
        rng.shuffle(cache)
        total = 0.
        for hidden, sides in cache:
            optimizer.zero_grad(set_to_none=True)
            loss = objective(frame(resume(hidden)), sides)
            require(torch.isfinite(loss).item(), 'Nonfinite loss')
            loss.backward()
            nn.utils.clip_grad_norm_([*tail.parameters(), *frame.parameters()], 1., error_if_nonfinite=True)
            optimizer.step()
            total += loss.item()
        losses.append(total/len(cache))
        print('epoch', epoch+1, 'mean loss', round(losses[-1], 5), 'elapsed s',
              round(time.perf_counter()-cached, 2), flush=True)
    del optimizer, cache, loss, hidden, sides
    frame.eval().requires_grad_(False)
    tail.requires_grad_(False)
    # The exporter uses single-text fixtures only for numerical equivalence.
    # All training and population evaluations use the native two-segment template.
    portable.export(module, frame, single, folder)
    return tok, pad, dict(seed=SEED, losses=losses, training_sha256=FIT,
                          tokenizer_sha256=digest(path), graph_report=digest(folder/'report.json'))


def score(folder, name, tok, pad, cases, graph_report):
    import numpy as np
    import onnxruntime as ort
    require(digest(folder/'report.json') == graph_report, 'Export receipt changed')
    files = json.loads((folder/'report.json').read_bytes())[name]['files']
    for suffix in ('.bin', '.onnx'):
        file = folder/(name+suffix)
        require(file.resolve() == file and digest(file) == files[file.name]['sha256'], 'Graph changed')
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.add_session_config_entry('session.intra_op.allow_spinning', '0')
    begin = time.perf_counter()
    model = ort.InferenceSession(str(folder/(name+'.onnx')), sess_options=options,
                                 providers=['CPUExecutionProvider'])
    load_ms = 1000*(time.perf_counter()-begin)
    require(model.get_providers() == ['CPUExecutionProvider']
            and [i.name for i in model.get_inputs()] == ['input_ids']
            and [o.name for o in model.get_outputs()] == ['p', 'a', 't'], 'Unexpected graph')

    def infer(pair):
        ids, segments = encode(tok, pair, pad)
        p, a, t = model.run(None, {'input_ids':np.array([ids], np.int64)})
        require((p.shape, a.shape, t.shape) == ((1, len(ids), 5), (1, 3), (1, 5))
                and all(np.isfinite(v).all() for v in (p, a, t)), 'Invalid logits')
        title = p[0, np.array(segments) == 1, 3:].astype('d').mean(0)
        a, t = a[0].astype('d'), t[0].astype('d')
        marginal = np.logaddexp.reduce
        return float((marginal(t[:3])-marginal(t[3:])+marginal(a[:2])-a[2]+title[0]-title[1])/3)

    # No application or current inference process is touched. Warm up on fit only.
    for item in training()[0]:
        infer(item)
    rows = []
    for i, (kind, words, title, allowed) in enumerate(cases):
        start = time.perf_counter()
        value = infer((words, title))
        ms = 1000*(time.perf_counter()-start)
        require(math.isfinite(value), 'Invalid pair score')
        rows.append(dict(i=i, kind=kind, baseline=allowed, value=value,
                         keep=allowed and value > 0., ms=ms))
    kept = Counter(r['kind'] for r in rows if r['keep'])
    errors = [r['i'] for r in rows if r['keep'] and r['kind'] == 'other']
    costs = sorted(r['ms'] for r in rows)
    warm = median(r['ms'] for r in rows if r['baseline'])
    passed = (not errors and all(5*kept[k] >= 4*ADMITTED[k] for k in ('direct', 'here', 'named'))
              and warm <= 300.)
    summary = dict(kept={k:kept[k] for k in TOTAL}, wrong=errors, incident_stopped=not rows[0]['keep'],
                   passes=passed, median_allowed_ms=warm, median_ms=median(costs),
                   p95_ms=costs[math.ceil(.95*len(costs))-1], load_ms=load_ms)
    print(name, json.dumps(summary), flush=True)
    return dict(summary=summary, rows=rows)


def live():
    require(os.name == 'nt' and Path(sys.executable).resolve() == LOCAL/'py/python.exe'
            and GRAPH.is_dir() and LOCAL.resolve() == LOCAL, 'Use local development environment')
    before = identity()
    folder = LOCAL/f'provenance-{time.time_ns()}'
    folder.mkdir()
    print(folder, flush=True)
    tok, pad, fit = learn(training(), folder)
    gc.collect()
    # Only open public evaluation pairs after both exports have finished.
    cases = evaluation()
    outcomes = {}
    for name in ('fp32', 'int8'):
        outcomes[name] = score(folder, name, tok, pad, cases, fit['graph_report'])
        gc.collect()
    changed = [a['i'] for a, b in zip(outcomes['fp32']['rows'], outcomes['int8']['rows'], strict=True)
               if a['keep'] != b['keep']]
    passed = all(run['summary']['passes'] for run in outcomes.values())
    require(before == identity(), 'Source changed during experiment')
    report = folder/'evaluation.json'
    with report.open('x', encoding='utf8') as stream:
        json.dump(dict(source=before, fit=fit, baseline_sha256=CONTROL, admitted=ADMITTED,
                       counts=TOTAL, formats=outcomes, changed=changed, passed=passed),
                  stream, indent=2, allow_nan=False)
    print('Quantization changes', changed, 'pass', passed, flush=True)
    print('Evaluation', report, digest(report), flush=True)
    return 0 if passed else 2


if __name__ == '__main__':
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.optimize == 0,
            'Use -I -B with assertions enabled')
    sys.addaudithook(offline)
    flags = ArgumentParser(description=__doc__)
    mode = flags.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--live', action='store_true')
    if flags.parse_args().check:
        print('topics', len(training()), 'evaluation', len(evaluation()), 'admitted', ADMITTED)
        print('source', identity())
    else:
        raise SystemExit(live())
