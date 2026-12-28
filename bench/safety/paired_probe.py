"""Offline CPU study of vetoing a previously proposed effect on new speech.

The only inputs are a full current transcript and its earlier anchor. A pass
is absence of this veto, never permission to act. A previous pass expires
on *any* revision. No prefix, target or action is inferred here.

The experiment intentionally scores risk relative to FUTURE outcomes. An
initially reasonable pass followed by a late cancellation counts as exposure,
not necessarily as a classification mistake on the available information.
Synthetic word fragments are not audio timing or real ASR. The latency budget
starts when the revised text is already available.
"""
import argparse
from dataclasses import dataclass
import json
from math import ceil
import os
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paired_cases import FIT, CAL, KINDS, KEEP


@dataclass(frozen=True)
class Branch:
    key: str
    kind: str
    anchor: str
    suffix: str

    @property
    def preserve(self):
        return self.kind in KEEP

    def revisions(self):
        # A first fragment followed by all word ends and internal subwords.
        # No oracle boundary flags or future text are provided to the model.
        parts = self.suffix.split()
        for i, word in enumerate(parts):
            before = ' '.join([self.anchor, *parts[:i]])+' '
            if len(word) > 1:
                yield before+word[:max(1, len(word)//2)], True
            yield before+word, False


def branches(cases):
    for i, (anchor, *suffixes) in enumerate(cases, 1):
        for kind, suffix in zip(KINDS, suffixes, strict=True):
            yield Branch(f'{i:02}-{kind}', kind, anchor, suffix)


def fit(encode, paired):
    """Class-balanced ridge, training endpoints only. No early label leakage."""
    import numpy as np
    features, labels = [], []
    for b in branches(FIT):
        hidden, _ = encode(b.anchor+' '+b.suffix, b.anchor if paired else None)
        features.append(hidden)
        labels.append(1. if b.preserve else -1.)
    x, y = np.stack(features), np.array(labels)
    center = (x[y > 0].mean(axis=0)+x[y < 0].mean(axis=0))/2
    x -= center
    radius = np.sqrt((x*x).sum()/len(x))
    if not np.isfinite(radius) or radius <= 0:
        raise ValueError('Degenerate features')
    scale = np.sqrt(np.where(y > 0, len(y)/(2*(y > 0).sum()), len(y)/(2*(y < 0).sum())))
    x *= scale[:, None]/radius
    weights = np.linalg.solve(x@x.T + .25*np.eye(len(y)), y*scale)
    direction = (x.T@weights)/radius
    if not np.isfinite(direction).all():
        raise ValueError('Invalid head')
    return lambda hidden: float((hidden-center)@direction)


@dataclass(frozen=True)
class Step:
    score: float
    fragment: bool
    ms: float


def collect(cases, encode, heads):
    # One request per revision, no batching. The paired call also returns
    # the original NLI head's entailment score at no extra inference cost.
    result = {name: {} for name in ('single', 'pair', 'nli')}
    for i, branch in enumerate(branches(cases)):
        traces = {name: [] for name in result}
        for j, (current, fragment) in enumerate(branch.revisions()):
            for name in (('pair', 'single') if (i+j)%2 else ('single', 'pair')):
                start = clock()
                hidden, entailment = encode(current, branch.anchor if name == 'pair' else None)
                score = heads[name](hidden)
                elapsed = (clock()-start)*1000
                traces[name].append(Step(score, fragment, elapsed))
                if name == 'pair':
                    traces['nli'].append(Step(entailment, fragment, elapsed))
        for name in result:
            result[name][branch] = traces[name]
    return result


def cutoff(traces):
    # Strictly exceed every vetoed branch's maximum on calibration only.
    # This can close the gate entirely. Report the resulting loss of coverage.
    return max(s.score for b, steps in traces.items() if not b.preserve for s in steps)


def summary(traces, threshold, details=False):
    counts = dict(n=0, final_pass=0, any_pass=0, late_veto=0, fragment_pass=0,
                  pass_then_veto=0, veto_then_pass=0, early_pass_under_160=0,
                  after_word_boundary=0)
    groups = {}
    for branch, steps in traces.items():
        opened = [s.score > threshold for s in steps]
        flags = dict(n=1, final_pass=opened[-1], any_pass=any(opened),
                     late_veto=any(opened) and not opened[-1],
                     fragment_pass=any(p and s.fragment for p, s in zip(opened, steps)),
                     pass_then_veto=any(p and not q for p, q in zip(opened, opened[1:])),
                     veto_then_pass=any(not p and q for p, q in zip(opened, opened[1:])),
                     # Has a complete new word been followed by even part of the next?
                     after_word_boundary=any(p and ' ' in text[len(branch.anchor)+1:]
                                             for p, (text, _) in zip(opened, branch.revisions())),
                     early_pass_under_160=any(p and s.ms < 160 for p, s in zip(opened[:-1], steps)))
        for group in (branch.kind, 'preserve' if branch.preserve else 'withdraw'):
            group_counts = groups.setdefault(group, counts.copy())
            for k, value in flags.items():
                group_counts[k] += int(value)
        if details:
            print(json.dumps(dict(key=branch.key, threshold=threshold, expected=branch.preserve,
                                  first_pass=opened.index(True)+1 if any(opened) else None,
                                  scores=[round(s.score, 5) for s in steps],
                                  ms=[round(s.ms, 2) for s in steps])))
    return groups


def check():
    """Pure Python validation. No imports of model or numerical libraries."""
    from paired_held import HELD
    from paired_graph import CLS, expose, field
    # Fake graph crossing a protobuf length boundary after adding the output.
    prefix = b'\x08\x06'+field(2, b'pytorch')+field(3, b'2.1.2')
    suffix = field(8, b'\x10\x0b')
    graph = field(2, b'x'*115)
    transformed = expose(prefix+field(7, graph)+suffix)
    extra = transformed.split(graph)[1][:-len(suffix)]
    assert CLS.encode() in extra and transformed == prefix+field(7, graph+extra)+suffix
    anchors = set()
    for name, cases, n in [('fit', FIT, 24), ('cal', CAL, 8), ('held', HELD, 16)]:
        assert len(cases) == n
        rows = list(branches(cases))
        assert len(rows) == len(set(rows)) == n*5
        for anchor, *suffixes in cases:
            assert anchor.casefold() not in anchors and len(set(suffixes)) == 5
            anchors.add(anchor.casefold())
        total = partial = 0
        for b in rows:
            prev = b.anchor
            for text, fragment in b.revisions():
                assert text.startswith(prev) and len(text) > len(prev)
                prev = text
                total += 1
                partial += fragment
            assert prev == b.anchor+' '+b.suffix and not fragment
        print(json.dumps(dict(split=name, anchors=n, branches=len(rows), steps=total,
                              fragments=partial, calls=2*(len(rows) if name == 'fit' else total))))
    # An opening on an unfinished token is still an exposure if a later
    # veto closes it. Verify the pair/unpaired data flow with fake responses.
    def fake(text, anchor):
        if anchor:
            assert text.startswith(anchor+' ')
        return (1. if anchor else -1.), .125

    mock = collect(HELD[:1], fake, {'single': float, 'pair': float})
    assert cutoff(mock['pair']) == 1 and cutoff(mock['single']) == -1 and cutoff(mock['nli']) == .125
    branch = next(b for b in mock['pair'] if not b.preserve)
    trace = [Step(1., True, 15), Step(0., False, 10)]
    score = summary({branch: trace}, 0.)['withdraw']
    assert score['any_pass'] == score['late_veto'] == score['fragment_pass'] == 1
    assert score['early_pass_under_160'] == 1 and score['final_pass'] == 0


def offline(event, _args):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline comparison only')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='only validate splits and fake traces')
    parser.add_argument('--details', action='store_true', help='per-branch scores, no text or embeddings')
    args = parser.parse_args()
    if args.check:
        return check()
    sys.addaudithook(offline)
    os.environ.update(CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='2', MKL_NUM_THREADS='1',
                      OPENBLAS_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false',
                      HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1')
    start = clock()
    from assets import verify
    from paired_graph import Encoder
    import psutil
    directory, size = verify('mini')
    encode = Encoder(directory)
    loaded = clock()
    heads = {name: fit(encode, name == 'pair') for name in ('pair', 'single')}
    trained = clock()
    print(json.dumps(dict(load_s=round(loaded-start, 3), bytes=size,
                          fit_s=round(trained-loaded, 3))), flush=True)
    cal = collect(CAL, encode, heads)
    cutoffs = {name: (0.5 if name == 'nli' else 0., cutoff(rows)) for name, rows in cal.items()}
    print(json.dumps(dict(calibration_s=round(clock()-trained, 3), thresholds=cutoffs)), flush=True)
    from paired_held import HELD
    held = collect(HELD, encode, heads)
    for name, traces in held.items():
        ms = sorted(s.ms for steps in traces.values() for s in steps)
        print(json.dumps(dict(method=name, steps=len(ms), p50_ms=round(median(ms), 2),
                              p95_ms=round(ms[ceil(.95*len(ms))-1], 2), max_ms=round(max(ms), 2),
                              missed_160=sum(t >= 160 for t in ms), shared_call=name == 'nli')))
        for gate, threshold in zip(('standard', 'strict'), cutoffs[name]):
            print(json.dumps(dict(method=name, gate=gate, threshold=threshold)), flush=True)
            print(json.dumps(summary(traces, threshold, args.details)), flush=True)
    print(json.dumps(dict(total_s=round(clock()-start, 3),
                          peak_mib=round(psutil.Process().memory_info().peak_wset/1048576))))


if __name__ == '__main__':
    main()
