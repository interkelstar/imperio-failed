"""Fit small conditional models on frozen E5 word alignments. No UI dependencies."""
from dataclasses import dataclass
from itertools import product
import random

import numpy as np


def unit(x):
    return x/np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-10)


def words(encoder, raw):
    # Encode each string on its own. Changing the panel must not move any
    # surviving control into a different padding or quantization batch.
    text = ' '.join(''.join(c if c.isalnum() else ' ' for c in raw.casefold()).split())
    item, = encoder.tokens.encode_batch([text])
    if not text or item.overflowing:
        raise ValueError('Empty or overlong input')
    _, (hidden,) = encoder.features([text])
    count = len(text.split())
    spans = [[] for _ in range(count)]
    for (lo, hi), vector in zip(item.offsets, hidden, strict=True):
        while lo < hi and text[lo].isspace():
            lo += 1
        if lo < hi:
            spans[text.count(' ', 0, lo)].append(vector)
    if not all(spans):
        raise ValueError('Unrepresented word')
    return unit(np.stack([np.mean(group, axis=0) for group in spans]).astype('d'))


@dataclass(frozen=True)
class Match:
    local: np.ndarray
    context: np.ndarray
    peaks: np.ndarray
    begin: int
    end: int
    center: float
    quality: float


def align(speech, label):
    """Bidirectional coverage over every contiguous fragment, including single words."""
    n = len(speech)
    start, last = np.triu_indices(n)
    end = last+1
    sim = speech @ label.T
    peak = sim.max(1)
    precision_sum = np.r_[0., peak.cumsum()]
    precision = (precision_sum[end]-precision_sum[start])/(end-start)
    # triu_indices visits each start and then each possible end in order.
    supported = np.concatenate([np.maximum.accumulate(sim[i:], axis=0) for i in range(n)])
    recall = supported.mean(1)
    cumulative = np.vstack([np.zeros((1, speech.shape[1])), speech.cumsum(0)])
    fragment = unit(cumulative[end]-cumulative[start])
    pooled = fragment @ unit(label.mean(0))
    quality = (precision+recall+pooled)/3
    best = int(quality.argmax())
    lo, hi = int(start[best]), int(end[best])
    outside = (end <= lo) | (start >= hi)
    gap = quality[best]-quality[outside].max() if outside.any() else 0.
    coverage = sim.max(0)
    local = np.array([quality[best], precision[best], recall[best], pooled[best],
                      supported[best].min(), supported[best].max(), gap,
                      coverage.mean(), coverage.min(), coverage.std(), peak.max(), peak.mean(),
                      peak.std(), pooled[n-1], (hi-lo)/n, np.log((hi-lo)/len(label))])
    empty = np.zeros_like(speech[0])

    def average(seq):
        return unit(seq.mean(0)) if len(seq) else empty

    context = np.concatenate([average(speech[:lo]), average(speech[max(0, lo-2):lo]),
                              average(speech[lo:hi]), average(speech[hi:hi+2]),
                              average(speech[hi:])])/np.sqrt(5.)
    return Match(local, context, peak, lo, hi, (lo+hi)/(2*n), float(quality[best]))


def panel(encoder, text, labels):
    speech = words(encoder, text)
    return [align(speech, words(encoder, label)) for label in labels]


def features(items):
    # Recompute competition after each deletion. No access to removed labels.
    result = []
    for i, item in enumerate(items):
        rivals = [candidate for j, candidate in enumerate(items) if i != j]
        top = np.maximum.reduce([other.peaks for other in rivals])
        diff = item.peaks-top
        window = diff[item.begin:item.end]
        overlapping = max((r.quality for r in rivals if item.begin < r.end and r.begin < item.end),
                          default=item.quality)
        result.append(np.r_[item.local, item.quality-max(r.quality for r in rivals),
                            item.quality-overlapping, diff.max(), diff.mean(),
                            window.min(), window.mean(), window.max()])
    return np.array(result)


def softmax(logits):
    shifted = logits-logits.max(axis=-1, keepdims=True)
    ex = np.exp(shifted)
    return ex/ex.sum(axis=-1, keepdims=True)


def fit_choice(sets, penalty):
    """Regularized conditional logistic regression, variable number of alternatives."""
    n = len(sets)
    width = sets[0][0].shape[1]
    count = max(len(x) for x, _, _ in sets)
    x = np.zeros((n, count, width))
    y = np.zeros((n, count))
    offset = np.full((n, count), -np.inf)
    weights = np.zeros(n)
    for i, (options, gold, weight) in enumerate(sets):
        x[i, :len(options)] = options
        offset[i, :len(options)] = 0.
        y[i, gold] = 1.
        weights[i] = weight
    beta = np.zeros(width)
    flat = x.reshape(-1, width)

    def loss(b):
        scores = x @ b+offset
        return ((np.logaddexp.reduce(scores, axis=1)-scores[np.arange(n), y.argmax(1)]) @ weights
                +penalty*(b @ b)/2)

    for _ in range(20):
        p = softmax(x @ beta+offset)
        gradient = ((p-y)*weights[:, None]).ravel() @ flat+penalty*beta
        mu = (x*p[:, :, None]).sum(1)
        hessian = ((flat.T*(p*weights[:, None]).ravel()) @ flat
                   -(mu.T*weights) @ mu+penalty*np.eye(width))
        update = np.linalg.solve(hessian, gradient)
        if not np.isfinite(update).all():
            raise ValueError('Invalid fit')
        if np.max(np.abs(update)) < 1e-7:
            break
        old = loss(beta)
        rate = 1.
        while rate >= 1e-6 and loss(beta-rate*update) > old:
            rate /= 2.
        if rate < 1e-6:
            break
        beta -= rate*update
    return beta


def binary(x, y, weights, penalty):
    return fit_choice([(np.stack((np.zeros_like(row), row)), int(label), w)
                       for row, label, w in zip(x, y, weights, strict=True)], penalty)


def omit(items, index):
    return [v for i, v in enumerate(items) if i != index]


def first_stage(groups):
    vectors, relevant, importance, contexts, bits = [], [], [], [], []
    for items, ids, orders in groups:
        # Train on all single removals, including removal of distractors. Each
        # candidate receives the same total weight as in its original panel.
        for removed in [None, *range(len(items))]:
            keep = omit(range(len(items)), removed)
            vectors.extend(features(omit(items, removed)))
            relevant.extend(int(i in ids) for i in keep)
            importance.extend([1./len(items)]*len(keep))
        contexts.extend(items[i].context for i in ids)
        bits.extend(orders)
    center = np.mean(vectors, axis=0)
    scale = np.maximum(np.std(vectors, axis=0), 1e-6)

    def design(x):
        return np.column_stack((np.ones(len(x)), (np.asarray(x)-center)/scale))

    active = binary(design(vectors), relevant, importance, 3.)
    # A linear direction model in the span of the training contexts. Avoid
    # solving a 1920 by 1920 system for fewer than 160 positive controls.
    h = np.stack(contexts)
    values, basis = np.linalg.eigh(h @ h.T)
    keep = values > 1e-8
    projection = h.T @ (basis[:, keep]/np.sqrt(values[keep]))
    coeff = binary(np.column_stack((np.ones(len(h)), h @ projection)), bits,
                   np.ones(len(h)), .25)
    direction = projection @ coeff[1:]

    def predict(items):
        a = design(features(items)) @ active
        sign = np.stack([v.context for v in items]) @ direction+coeff[0]
        return a, sign
    return predict


def alternatives(items, orders, active, sign):
    # All injective assignments, with an explicit missing option independently
    # available at every step. No state bit participates in the feature vector.
    rows, choices = [], []
    for assignment in product([None, *range(len(items))], repeat=len(orders)):
        real = [(k, i) for k, i in enumerate(assignment) if i is not None]
        if len({i for k, i in real}) != len(real):
            continue
        centers = [items[i].center for k, i in real]
        gaps = [b-a for j, b in enumerate(centers) for a in centers[:j]]
        rows.append([len(real), sum(active[i] for k, i in real),
                     sum((2*orders[k]-1)*sign[i] for k, i in real),
                     sum(abs(items[i].center-(k+.5)/len(orders)) for k, i in real),
                     sum(np.sign(gaps)), sum(gaps)])
        choices.append(assignment)
    return choices, np.array(rows, dtype='d')


def fit(groups):
    # Grouped cross-fitting. The second stage only sees out-of-fold logits,
    # including for variants with a target or distractor removed.
    indexes = list(range(len(groups)))
    random.Random(57491).shuffle(indexes)
    sets = []
    for fold in range(6):
        held = indexes[fold::6]
        predict = first_stage([row for i, row in enumerate(groups) if i not in held])
        for i in held:
            items, ids, orders = groups[i]
            if not orders:
                continue
            for removed in [None, *range(len(items))]:
                subset = omit(items, removed)
                keep = omit(range(len(items)), removed)
                truth = tuple(keep.index(j) if j in keep else None for j in ids)
                choices, x = alternatives(subset, orders, *predict(subset))
                sets.append((x, choices.index(truth), 1. if removed is None else .25))
    return first_stage(groups), fit_choice(sets, 1.)


def infer(model, items, orders):
    predict, weights = model
    active, sign = predict(items)
    assignments, x = alternatives(items, orders, active, sign)
    probability = softmax(x @ weights)
    if not np.isfinite(probability).all():
        raise ValueError('Invalid posterior')
    slots = np.zeros((len(orders), len(items)+1))
    missing = 0.
    for assignment, chance in zip(assignments, probability, strict=True):
        missing += chance*int(None in assignment)
        for k, i in enumerate(assignment):
            slots[k, -1 if i is None else i] += chance
    best = assignments[int(probability.argmax())]
    supported = (missing < .5 and None not in best
                 and all(slots[k, i] > .5 for k, i in enumerate(best)))
    addressed = set(np.flatnonzero(active > 0.))
    exact = (supported and addressed == set(best)
             and all((2*bit-1)*sign[i] > 0. for i, bit in zip(best, orders, strict=True)))
    return dict(joint=list(best) if supported else [], strict=list(best) if exact else [],
                missing=float(missing), slots=slots.tolist(), label=slots[:, :-1].sum(0).tolist(),
                active=np.exp(-np.logaddexp(0., -active)).tolist(),
                enable=np.exp(-np.logaddexp(0., -sign)).tolist())
