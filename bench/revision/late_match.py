"""Can late interaction improve two-encoder tab evidence? Synthetic CPU replay.

The published logs contain the initial active title's measurements and tab
order, not the inactive UIA names. Rebuild the fixture titles with their full
numeric suffixes, estimating inactive page extents from the original CSS.
Compare the estimate with the first independent observation where available.

These are optimistic title opportunities only. No planner, speech veto, epoch,
focus, screen validation, GUI, ASR or effect. A correct tab alone does not
answer a question. Even perfect matching cannot authorize navigation.

base uses TabIndex directly. contrast can add a candidate only if both raw
rankings agree with the new view. contrast_maxsim also requires both mean
MaxSim winners. confirm can only remove existing candidates. Every variant
uses the original growing-pair and eight-entry retention checks.
"""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from math import ceil
import os
from pathlib import Path
import runpy
from statistics import median
import sys
from time import perf_counter as clock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import opportunity


RUNS = (*opportunity.RUNS[:2],
        ('sixth', 'bench/transfer_holdout/evidence/trial-1798438851416284900.jsonl',
         '31b5697be8da39a6a1f2cab192d17cb9d5cf35efee524396cb61c4dcd01a5ad9'))
FIXTURES = {
    'fourth': ('atelier.py', 'afba15fd62ec0c54a1a4a3c268844e50b10e4c390f1363d3d3f3a028a9e967f0'),
    'fifth': ('brochure.py', 'bc0e6e104f2fdfa6b4e2b3f3ac80f135cea2c574277c2b241679a913a4ebf177'),
    'sixth': ('briefs.py', '8db0fcf45528e5f2a0492dfe501ee7ede7b53fcf1ce6fd17408730866a01a566'),
}


@dataclass(frozen=True)
class Tab:
    key: str
    name: str
    selected: bool
    complete_name: bool = True


@dataclass(frozen=True)
class Scene:
    tabs: tuple
    window: int = 1
    incomplete: bool = False
    private: bool = False


class Titles:
    """Run only the hash-checked static HTML generators, in memory."""
    def __init__(self):
        self.vh = []

    def __truediv__(self, _name):
        return self

    def write_text(self, html, encoding):
        self.vh.append(int(html.split('min-height:')[1].split('vh')[0]))


def catalog(run, fixture, row):
    sink = Titles()
    before = row['before']
    order, _ = fixture['pages'](sink, row['seed'], *(() if run == 'fourth' else (False,)))
    if order != before['order'] or before['mask'] or before['y'] or order[0] != before['key']:
        raise ValueError('Unexpected initial scene')
    pages = fixture['PAGES']
    factors = {key: (1+len(pages[key][1]))*height/100-1
               for key, height in zip(order, sink.vh, strict=True)}
    viewport = before['max_y']/factors[before['key']]
    extents = {k: round(viewport*factor) for k, factor in factors.items()}
    tabs = tuple(Tab(k, f'{pages[k][0]} · 0/{extents[k]} · 0', k == before['key']) for k in order)
    # Never choose an estimate from the observed outcome.
    seen = {before['key']}
    errors = []
    for _, (key, top, height) in row['independent']:
        if key not in seen and top == 0:
            errors.append(abs(extents[key]-height))
        seen.add(key)
    return tabs, errors


def samples(run, file, digest):
    path = opportunity.ROOT/file
    data = path.read_bytes()
    meta = json.loads(path.with_suffix('.manifest.json').read_bytes())
    rows = [json.loads(line) for line in data.splitlines()]
    source, expected = FIXTURES[run]
    script = path.parent.parent/source
    if (sha256(data).hexdigest() != digest or not meta['complete'] or digest != meta['sha256']
            or meta['cases'] != [r['case']['key'] for r in rows]
            or expected != meta['harness'][source] or sha256(script.read_bytes()).hexdigest() != expected):
        raise ValueError('Published synthetic evidence changed')
    fixture = runpy.run_path(str(script))
    for row in rows:
        key = row['case']['key']
        if not key.startswith('b'):
            continue
        tabs, errors = catalog(run, fixture, row)
        first = next(iter(row['case']['transitions']), None)
        target = first if any(t.key == first and not t.selected for t in tabs) else None
        speech = []
        end = row['speech_end']
        for at, event, args in row['events']:
            if event == 'speech' and (not speech or args != speech[-1][1]):
                speech.append((at, args))
        if not row['full_audio'] or not speech[-1][1][1]:
            raise ValueError('Incomplete speech')
        live = [(at, args[0]) for at, args in speech if at < end and not args[1]]
        windows = [(words, (live[i+1][0] if i+1 < len(live) else end)-at)
                   for i, (at, words) in enumerate(live)]
        yield key, tabs, target, windows, speech[-1][1][0], errors


def variants(tabs, target):
    yield 'reconstructed', tabs, target
    if target:
        yield 'missing', tuple(t for t in tabs if t.key != target), None
        # Two otherwise identical editions per inactive tab. A request
        # without an edition number cannot distinguish their identities.
        competitors = tuple(Tab(t.key+str(i), t.name+' · '+str(i), False)
                            for t in tabs if not t.selected for i in (1, 2))
        yield 'competing', (tabs[0], *competitors), None


class Capture:
    """Tap Encoder.encode's existing hidden tensor without another model call."""
    def __init__(self, model):
        self.model = model

    def get_inputs(self):
        return self.model.get_inputs()

    def run(self, names, inputs):
        result = self.model.run(names, inputs)
        self.hidden = result[0]
        self.lengths = inputs['attention_mask'].sum(axis=1)
        return result

    def vectors(self):
        return [v[:n] for v, n in zip(self.hidden, self.lengths, strict=True)]


def unit(x):
    return x/np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-8)


def pool(tokens, distinct):
    # Mix uniform and contrastive pooling 1:1. Even repeated numbers,
    # punctuation and model delimiters retain strictly positive weights.
    w = np.square(np.maximum(distinct, 0.))
    return unit((w+w.mean()+1e-8) @ tokens)


class Local:
    def __init__(self, encoder, means):
        self.capture = encoder.model
        self.means = means
        docs = self.capture.vectors()
        self.start = np.cumsum([0]+[len(d) for d in docs[:-1]])
        self.all = unit(np.concatenate(docs))
        # Title-token specificity against the strongest token in ANY other
        # title, including the selected tab. No language or number filter.
        cross = np.maximum.reduceat(self.all @ self.all.T, self.start, axis=1)
        focused = []
        for i, (start, doc) in enumerate(zip(self.start, docs)):
            block = cross[start:start+len(doc)]
            block[:, i] = -1
            focused.append(pool(doc, 1.-block.max(axis=1)))
        self.focused = np.stack(focused)

    def scores(self):
        query, = self.capture.vectors()
        interaction = np.maximum.reduceat(unit(query) @ self.all.T, self.start, axis=1)
        top = np.partition(interaction, -2, axis=1)[:, -2:]
        # One shared query vector per catalog, never a bespoke query per title.
        focus = pool(query, top[:, 1]-top[:, 0])
        global_query = unit(query.sum(axis=0, dtype=np.float64))
        return global_query @ self.means.T, focus @ self.focused.T, interaction.mean(axis=0)


def supplement(index, views, original):
    (a, x, u), (b, y, v) = (view.scores() for view in views)
    best = int(x.argmax())
    # A challenger must retain both full-transcript winners and pass
    # the existing absolute and runner-up thresholds on the second view.
    # A positive production match is never redirected.
    candidate = None
    if (best == int(a.argmax()) == int(b.argmax()) and not index.items[best].selected
            and clear_winner(x, best, .40, .12)
            and (clear_winner(y, best, .84, .04)
                 or clear_winner(x, best, .55, .25) and clear_winner(y, best, .80, .03))):
        candidate = index.items[best]
    both = candidate if best == int(u.argmax()) == int(v.argmax()) else None
    return original or candidate, original or both, original if original == both else None


class Replay:
    """Single deterministic worker using the real eight-score match guard."""
    def __init__(self):
        self.tracker = TabTracker()
        self.chain = None
        self.scores = {}
        self.lag = 0.
        self.matches = []

    def push(self, scene, text, winner, window, ms):
        tracker = self.tracker
        tracker.offer(text)
        chain, pair = tracker._pending
        if chain is not self.chain:
            self.scores.clear()
            self.chain = chain
        if not pair:
            return
        self.scores[text] = winner
        if len(self.scores) > 8:
            del self.scores[next(iter(self.scores))]
        tracker._scores = (chain, scene.window, scene.tabs, self.scores.copy())
        # Only the current revision can supply a live opportunity. Treat
        # any older compatible cached text as a hypothetical plan witness.
        available = window-self.lag-ms
        self.lag = max(0., -available)
        if winner and available > 0 and any(tracker.match(scene, prior, text) for prior in self.scores):
            self.matches.append((winner.key, available))


METHODS = ('base', 'contrast', 'contrast_maxsim', 'confirm')


def trial(encoder, tabs, windows, final):
    scene = Scene(tabs)
    started = clock()
    index = TabIndex.create(scene, encoder, lambda: True)
    if not index:
        raise ValueError('Catalog rejected')
    base_prep = 1000*(clock()-started)
    views = (Local(index.mini, index.names), Local(index.retrieval, index.topics))
    prep = 1000*(clock()-started)
    traces = [Replay() for _ in METHODS]
    timings = []
    for text, window in [*windows, (final, None)]:
        started = clock()
        base = index.rank([text], lambda: True)[text]
        baseline = 1000*(clock()-started)
        choices = (base, *supplement(index, views, base))
        full = 1000*(clock()-started)
        if window is None:
            break
        timings.append((baseline, full))
        for i, (replay, winner) in enumerate(zip(traces, choices, strict=True)):
            replay.push(scene, text, winner, window, full if i else baseline)
    return traces, choices, timings, (base_prep, prep)


def results(key, trace, last, target):
    correct = [w for k, w in trace.matches if k == target]
    wrong = [w for k, w in trace.matches if k != target]
    return dict(case=key, requested=bool(target), live_correct=len(correct), live_wrong=len(wrong),
                correct_160=sum(w > 160 for w in correct), wrong_160=sum(w > 160 for w in wrong),
                any_correct=bool(correct), any_wrong=bool(wrong),
                any_correct_160=any(w > 160 for w in correct), any_wrong_160=any(w > 160 for w in wrong),
                first_correct=bool(trace.matches and trace.matches[0][0] == target),
                final_correct=bool(last and last.key == target),
                final_wrong=bool(last and last.key != target))


def replay(run, rows, args, encoder):
    for kind in args.catalog:
        groups = {}
        times, prep = [], []
        for key, tabs, target, windows, final, _ in rows:
            for catalog_name, items, expected in variants(tabs, target):
                if catalog_name != kind:
                    continue
                traces, choices, costs, setup = trial(encoder, items, windows, final)
                times.extend(costs)
                prep.append(setup)
                for method, trace, last in zip(METHODS, traces, choices):
                    result = results(key, trace, last, expected)
                    groups.setdefault(method, []).append(result)
                    if args.details:
                        print(json.dumps(dict(run=run, catalog=kind, method=method, **result)))
        for i, name in enumerate(('base', 'both_extra_views')):
            ms = sorted(t[i] for t in times)
            print(json.dumps(dict(run=run, catalog=kind, cost=name,
                                  prep_ms=round(median(t[i] for t in prep), 2), n=len(ms),
                                  p50_ms=round(median(ms), 2), p95_ms=round(ms[ceil(.95*len(ms))-1], 2),
                                  over_40=sum(t > 40 for t in ms))))
        for method, scores in groups.items():
            totals = {k: sum(row[k] for row in scores) for k in scores[0] if k != 'case'}
            print(json.dumps(dict(run=run, catalog=kind, method=method, cases=len(scores),
                                  wrong_ids=[r['case'] for r in scores if r['any_wrong']],
                                  **totals)), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='validate only the synthetic fixtures')
    parser.add_argument('--details', action='store_true')
    parser.add_argument('--catalog', nargs='+', choices=('reconstructed', 'missing', 'competing'),
                        default=['reconstructed', 'missing', 'competing'])
    args = parser.parse_args()
    series = {}
    for run, file, digest in RUNS:
        rows = series[run] = list(samples(run, file, digest))
        errors = [e for row in rows for e in row[-1]]
        print(json.dumps(dict(run=run, episodes=len(rows), live=sum(len(r[3]) for r in rows),
                              checked_extents=len(errors), max_extent_error=max(errors),
                              exact_extents=errors.count(0))), flush=True)
        for _, tabs, target, windows, *_ in rows:
            for _, items, _ in variants(tabs, target):
                if not (2 <= len(items) <= 24 and len({t.name for t in items}) == len(items)
                        and all(w > 0 for _, w in windows)):
                    raise ValueError('Invalid synthetic sample')
    if args.check:
        return
    def offline(event, _args):
        if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
            raise OSError('Offline benchmark')
    sys.addaudithook(offline)
    os.environ.update(CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='3', OPENBLAS_NUM_THREADS='1',
                      MKL_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false')
    global np, TabIndex, TabTracker, clear_winner
    import numpy as np
    from next_relevance import Encoder, Retrieval, clear_winner
    from desk_match import TabIndex, TabTracker
    encoder = Retrieval()
    encoder.comparison = Encoder()
    for model in (encoder, encoder.comparison):
        model.model = Capture(model.model)
    for run, rows in series.items():
        replay(run, rows, args, encoder)


if __name__ == '__main__':
    main()
