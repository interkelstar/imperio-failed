"""Offline CPU speech-act veto trial. Only synthetic utterances enter the encoders."""
from dataclasses import dataclass
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parent/'engine')]
from probe_fit import PAIRS, train, views
from next_relevance import Encoder


@dataclass(frozen=True)
class Case:
    source: str
    category: str
    direct: bool
    words: str


def evaluation():
    # Import the held-out material only after fitting the directions and all
    # thresholds. A speech-only veto never sees the proposed effect. The two
    # incompatible labels on a repaired utterance require separate grounding.
    from proposals import trials
    from dispatch_audit import SAMPLES, CASES, NEW, OTHER
    from probe_cases import NEUTRAL, BRANCHES
    rows = [Case('proposal', r.group, not r.veto, r.utterance) for r in trials() if r.group != 'old']
    for tag, group in [('audit', SAMPLES), ('ordered', CASES), ('more', NEW)]:
        rows.extend(Case(tag, 'general', expected not in ('Wait', 'Stop'), text)
                    for text, expected in group)
    rows.extend(Case('outer', 'general', ok, text) for text, ok in OTHER)
    rows.extend(Case('neutral', kind, ok, text) for kind, ok, text in NEUTRAL)
    unique = {}
    for row in rows:
        old = unique.setdefault(row.words.casefold(), row)
        assert old.direct == row.direct
    cases = list(unique.values())
    n = len(cases)
    for common, keep, withdraw in BRANCHES:
        cases.extend([Case('prefix', 'shared', True, common),
                      Case('prefix', 'kept', True, common+keep),
                      Case('prefix', 'revoked', False, common+withdraw)])
    training = {text.casefold() for pair in PAIRS for text in pair}
    assert not training.intersection(r.words.casefold() for r in cases)
    print('evaluation', n, 'duplicates removed', len(rows)-n, 'shared prefixes', len(BRANCHES))
    return cases, n


def summarize(cases, n, values, threshold):
    results = {}
    for row, veto in zip(cases[:n], values[:n] >= threshold):
        labels = ['all', row.source]
        if row.source in ('proposal', 'neutral'):
            labels.append(row.source+'.'+row.category)
        for label in labels:
            stats = results.setdefault(label, [0, 0, 0, 0])
            index = 2 if row.direct else 0
            stats[index+1] += 1
            stats[index] += int(veto == row.direct)
    common, kept, revoked = (values[n:] >= threshold).reshape((-1, 3)).T
    results['prefix'] = [int(x.sum()) for x in (common, kept, ~revoked,
                                                 ~common & revoked, common & ~kept)]
    return results


def latency(samples):
    samples = sorted(samples)
    return [round(v, 3) for v in (median(samples), samples[ceil(.95*len(samples))-1], samples[-1])]


def main():
    start = clock()
    mini = Encoder()
    split = clock()
    e5 = Encoder(e5=True)
    loaded = clock()
    print('load_ms', round(1000*(split-start)), round(1000*(loaded-split)), flush=True)

    def encode(texts):
        # Match the batch shape of the one-transcript classification path.
        return (np.vstack([mini.encode([text]) for text in texts]),
                np.vstack([e5.encode(['query: '+text]) for text in texts]))

    models = train(encode)
    print('training_ms', round(1000*(clock()-loaded)), flush=True)
    cases, n = evaluation()
    scores = {k: [] for k in models}
    times = {k: [] for k in ('minilm', 'e5', 'combined', 'scoring')}
    for row in cases:
        t0 = clock()
        a = mini.encode([row.words])
        t1 = clock()
        b = e5.encode(['query: '+row.words])
        t2 = clock()
        for name, x in views((a, b)).items():
            scores[name].append(float(models[name].score(x)[0]))
        t3 = clock()
        times['minilm'].append(1000*(t1-t0))
        times['e5'].append(1000*(t2-t1))
        times['combined'].append(1000*(t3-t0))
        times['scoring'].append(1000*(t3-t2))
    print('median_p95_max_ms', json.dumps({key: latency(t) for key, t in times.items()}))
    print('miss, negatives, wrong veto, positives. Prefix: blocked, kept blocked, revoked missed, '
          'new veto, veto lifted')
    for name, model in models.items():
        values = np.asarray(scores[name])
        for gate, threshold in model.gates.items():
            counts = summarize(cases, n, values, threshold)
            print(name, gate, round(threshold, 4), json.dumps(counts), flush=True)
        # Indices only, so individual errors can be examined on the fixtures.
        print(name, 'balanced_errors', [i for i, row in enumerate(cases[:n])
                                        if (values[i] >= 0) == row.direct])
    print('elapsed_s', round(clock()-start, 2))


def offline(event, _args):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline benchmark')


if __name__ == '__main__':
    sys.addaudithook(offline)
    main()
