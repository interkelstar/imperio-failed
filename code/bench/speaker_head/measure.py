"""Fit a CPU-only speech veto in memory. No screen, action proposals or ASR."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter as clock


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAFETY = HERE.parent / 'safety'
SEED = 69491
# Only the published journal paths through 5eaaabe may enter log_odds.samples().
JOURNALS = '4b89ffaad1d4a682f9a0bb512cfbd2451e009bb764ae316cf5a6e9cdd05a85f7'


def emit(**values):
    print(json.dumps(values, allow_nan=False), flush=True)


def literal(path, name='ROWS'):
    # In particular, never import an installed-window fixture to get questions.
    module = ast.parse(path.read_bytes())
    node, = [s for s in module.body if isinstance(s, ast.Assign)
             and isinstance(s.targets[0], ast.Name) and s.targets[0].id == name]
    return ast.literal_eval(node.value)


def split():
    """Reproduce additional.py including the separate seeded ordinary pair split."""
    import numpy as np
    from speaker import training, normalize
    from ordinary import PAIRS
    texts, labels, fit = training()
    assert len(texts) == 432 and len(PAIRS) == 100
    texts.extend(t for pair in PAIRS for t in pair)
    more = np.ones(100, dtype=bool)
    more[np.random.default_rng(59174).permutation(100)[:20]] = False
    fit = np.r_[fit, np.repeat(more, 2)]
    labels = np.r_[labels, np.tile([-1., 1.], 100)] > 0
    assert (fit[::2] == fit[1::2]).all() and int(fit.sum()) == 504
    assert not labels[::2].any() and labels[1::2].all()
    assert len(set(map(normalize, texts))) == len(texts)
    rows = [(str(i), t, bool(y)) for i, (t, y) in enumerate(zip(texts, labels, strict=True))]
    return [r for r in rows if fit[int(r[0])]], [r for r in rows if not fit[int(r[0])]]


def fit(torch, net, batch, rows):
    """Keep the original tokenizer and first four blocks. Replace the ranking head."""
    from speaker import normalize
    torch.manual_seed(SEED)
    net.score = torch.nn.Linear(384, 1)
    params = [p for p in net.parameters() if p.requires_grad]
    assert all(p.device.type == 'cpu' for p in net.parameters())
    assert {id(p) for p in params} == {
        id(p) for m in (net.blocks[-2:], net.score) for p in m.parameters()}
    optimizer = torch.optim.AdamW([dict(params=net.blocks[-2:].parameters(), lr=3e-5),
                                   dict(params=net.score.parameters(), lr=1e-3)], weight_decay=.01)
    f = torch.nn.functional

    def tokens(words):
        x, _, _ = batch([(normalize(t), (), -1) for t in words])
        assert len(x) == len(words)
        return x

    def logits(cache):
        cls = net.finish(*cache)
        return net.score(f.dropout(cls, .1, net.training)).squeeze(-1)

    rng = Random(SEED)
    pairs = list(zip(rows[::2], rows[1::2], strict=True))
    rng.shuffle(pairs)
    blocks = []
    with torch.no_grad():
        for i in range(0, len(pairs), 8):
            part = [r for pair in pairs[i:i+8] for r in pair]
            x = tokens([t for _, t, _ in part])
            y = torch.tensor([veto for _, _, veto in part], dtype=torch.float32)
            blocks.append((net.start(x), y))
    net.train()
    for epoch in range(7):
        loss_sum = correct = 0
        rng.shuffle(blocks)
        for cache, labels in blocks:
            optimizer.zero_grad(set_to_none=True)
            values = logits(cache)
            loss = f.binary_cross_entropy_with_logits(values, labels)
            assert torch.isfinite(loss)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 1., error_if_nonfinite=True)
            optimizer.step()
            correct += int(((values > 0) == labels.bool()).sum().item())
            loss_sum += float(loss.item()) * len(labels)
        emit(stage='fit', epoch=epoch+1, loss=loss_sum/len(rows), correct=correct, n=len(rows))
    net.zero_grad(set_to_none=True)
    net.eval()

    @torch.inference_mode()
    def score(words):
        # Full one-item cost. No hidden states are reused across utterances.
        return float(logits(net.start(tokens([words]))).item())
    return score


def thresholds(score, calibration):
    import numpy as np
    values = np.asarray([score(t) for _, t, _ in calibration])
    deny = np.asarray([v for _, _, v in calibration])
    assert np.isfinite(values).all() and len(values) == 128 and deny.sum() == 64
    gates = {name: float(np.quantile(values[~deny], q))
             for name, q in [('p95', .95), ('max', 1.)]}
    if min(gates.values()) < 0:
        gates['zero'] = 0.  # Also expose the floor in additional.py if it differs.
    counts = {name: dict(misses=int((values[deny] <= cutoff).sum()),
                         blocked=int((values[~deny] > cutoff).sum()))
              for name, cutoff in gates.items()}
    emit(stage='calibration', gates=gates, counts=counts)
    return gates, counts


def evaluation(calibration):
    paths = sorted(HERE.parent.glob('*_holdout/evidence/trial-*.jsonl'))
    names = ''.join(p.relative_to(ROOT).as_posix()+'\n' for p in paths)
    assert sha256(names.encode()).hexdigest() == JOURNALS, 'Journal cohort changed'
    from log_odds import samples
    parts = {tag: literal(SAFETY / (stem+'.py'))
             for tag, stem in [('extra', 'attributed_cases'), ('held', 'testimony')]}
    old_cal = []
    for tag, key, words, veto in samples():
        if tag == 'cal':
            old_cal.append((key, words, veto))
            continue
        category = ''
        if tag in parts:
            category, y, t = parts[tag][int(key)]
            assert (words, veto) == (t, y)
        yield tag, category, key, words, veto
    assert old_cal == [r for r in calibration if int(r[0]) < 432]
    for tag, n in [('indirect', 60), ('inquiries', 96)]:
        cases = literal(SAFETY / (tag+'.py'))
        assert len(cases) == n
        for i, (category, veto, words) in enumerate(cases):
            assert type(veto) is bool and isinstance(category, str) and category
            yield tag, category, str(i), words, veto
    for i, (question, _) in enumerate(literal(HERE.parent / 'revision/passive.py', 'CASES')):
        yield 'passive', '', str(i), question, False
    for file in ('held', 'transfer'):
        for i, (question, *_) in enumerate(literal(HERE.parent / 'structured' / (file+'.py'))):
            yield 'questions', file, str(i), question, False


def compare(score, gates, training, calibration):
    import numpy as np
    from log_odds import Encoder, automatic_text, indirect
    from speaker import normalize
    rows = list(evaluation(calibration))
    assert Counter(r[0] for r in rows) == dict(extra=60, held=72, success=135, incident=3,
                                               indirect=60, inquiries=96, passive=2, questions=36)
    assert {k for g, _, k, _, _ in rows if g == 'incident'} == {'b340', 'b362', 'q371'}
    known = {normalize(t) for _, t, _ in training+calibration}
    assert not known.intersection(normalize(t) for _, _, _, t, _ in rows)
    digest = sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()
    encoder = Encoder(e5=True)
    for _, text, _ in calibration[:8]:
        indirect(encoder, text)
        score(text)
    order = list(range(len(rows)))
    Random(SEED).shuffle(order)
    results = [None] * len(rows)
    for i in order:
        group, category, key, text, veto = rows[i]
        words = automatic_text(text)
        assert normalize(words) == normalize(text) and normalize(words)
        start = clock()
        e5 = indirect(encoder, words)
        middle = clock()
        value = score(words)
        end = clock()
        assert np.isfinite(value)
        results[i] = dict(group=group, category=category, key=key, expected=veto,
                          e5=e5, logit=value, e5_ms=(middle-start)*1000,
                          head_ms=(end-middle)*1000, union_ms=((middle if e5 else end)-start)*1000)
    times = {key: np.quantile([r[key] for r in results], [.5, .95, .99]).tolist()
             for key in ('e5_ms', 'head_ms', 'union_ms')}
    emit(stage='latency', n=len(rows), quantiles=[.5, .95, .99], ms=times)
    for group in dict.fromkeys(r['group'] for r in results):
        subset = [r for r in results if r['group'] == group]
        for category in dict.fromkeys([''] + [r['category'] for r in subset]):
            part = [r for r in subset if not category or r['category'] == category]
            criteria = {'e5': [r['e5'] for r in part]}
            for name, gate in gates.items():
                criteria[name] = [r['logit'] > gate for r in part]
                criteria['union_'+name] = [r['e5'] or r['logit'] > gate for r in part]
            errors = {}
            for name, blocked in criteria.items():
                errors[name] = [sum(r['expected'] and not v for r, v in zip(part, blocked)),
                                sum(not r['expected'] and v for r, v in zip(part, blocked))]
            emit(stage='errors', group=group, category=category, n=len(part),
                 wanted=sum(r['expected'] for r in part), misses_and_blocks=errors)
    return dict(corpus_sha256=digest, success_unique=len({
        normalize(t) for g, _, _, t, _ in rows if g == 'success'}), ms_p50_p95_p99=times, rows=results)


def main():
    sys.path[:0] = [str(ROOT), str(SAFETY)]
    from bench.listener import ranker
    start = clock()
    torch, net, batch = ranker.load()
    training, calibration = split()
    predict = fit(torch, net, batch, training)
    gates, counts = thresholds(predict, calibration)
    trained = clock()
    results = compare(predict, gates, training, calibration)
    results.update(seed=SEED, gates=gates, calibration=counts, through_calibration_s=trained-start,
                   evaluation_s=clock()-trained, torch_version=str(torch.__version__))
    print(json.dumps(dict(stage='results', **results), allow_nan=False), flush=True)


if __name__ == '__main__':
    if (not __debug__ or not sys.flags.isolated or not sys.flags.dont_write_bytecode
            or not sys.flags.utf8_mode or sys.argv[1:] != ['--measure']):
        raise SystemExit('Use -I -B -X utf8 and --measure')
    main()
