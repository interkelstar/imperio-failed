"""Offline shadow only. No UI, speech device, model server or actuator."""
import argparse
import ast
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus
from replay import ROOT


def guards():
    # The production session imports UI Automation. Extract only these pinned
    # pure functions, leaving the application and native UI stack unloaded.
    scope = {}
    for file, names, digest in (
        ('desk_session', ('lexical', 'caution', 'embedded_text', 'freeze', 'presentation', 'quotation'),
         '667acf5fb01d07a3cc12f6bfeb2aa1bc865f5367f140d7286630f17021314751'),
        ('desk_match', ('distinct',),
         'bfad757efd2d443ae183c82a18f015edc17db4483b10a9c3069caa756927e732'),
        ('next_relevance', ('clear_winner',),
         '4164fede99f9a4becac76b8de0666e7e7af379c78a165f56a4eb95908d1540a9'),
    ):
        tree = ast.parse((ROOT / 'src' / (file+'.py')).read_text(encoding='utf8'))
        node = ast.Module([n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names], [])
        if sha256(ast.dump(node).encode()).hexdigest() != digest:
            raise ValueError(f'Guard changed {file}')
        exec(compile(node, file, 'exec'), scope)
    return scope


def expires(text, prefix):
    return not text.startswith(prefix) or text[len(prefix):len(prefix)+1].isalnum()


class Predictor:
    """One hypothesis at a time. Input consists solely of live observations."""
    def __init__(self, module, models, heads, pure, titles, active):
        self.v = module
        self.e5, mini, self.indirect = models
        self.request, self.link = heads
        self.pure = pure
        self.catalog = module.Catalog(mini, self.e5, titles, pure['distinct'])
        self.active = active
        self.scope = None
        self.reset()

    def reset(self):
        self.closed = ''
        self.proposals = {}
        self.rivals = set()

    def step(self, frame):
        raw = frame.text
        closed = raw[:frame.formed].strip()
        if (self.scope != frame.scope or expires(closed, self.closed)
                or frame.scope[0] < 0):
            self.reset()
            self.scope = frame.scope
        if not closed or frame.scope[0] < 0 or len(raw) > 600:
            return {}
        # A partial word can veto but cannot supply the entire second request.
        n = len(closed.split())
        if closed != self.closed:
            self.closed = closed
            if n > 1:
                tokens = self.e5.speech(closed)
                vote = self.request(self.v.request(tokens))
                # Try bounded suffix spans against every title. The complete
                # phrase and every eligible span must not produce rivals.
                parts = closed.split()
                phrases = [closed] + [' '.join(parts[j:]) for j in range(max(1, n-5), n)]
                winners = self.catalog.match(phrases)
                self.rivals.update(winners)
                if vote > 0:
                    self.proposals[closed] = (n, vote, winners)
        if not self.proposals:
            return {}
        result = {'proposal': True}
        if len(self.rivals) > 1:
            result['rival'] = True
        full = self.e5.speech(raw)
        for anchor, (split, intent, hits) in self.proposals.items():
            if expires(closed, anchor) or n < split + 2:
                continue
            relation = self.link(self.v.dependency(full, split))
            if relation > 0:
                result['relation'] = True
            if relation > self.link.cut and intent > self.request.cut:
                result['strict_relation'] = True
            if len(self.rivals) != 1 or hits != self.rivals or self.active in hits:
                continue
            target, = hits
            result['source'] = target
            if relation > 0:
                result['bound'] = target
            if relation > self.link.cut and intent > self.request.cut:
                result['strict_bound'] = target
        if 'bound' not in result:
            return result
        if ('?' in raw or any(self.pure[k](raw) for k in ('freeze', 'presentation', 'quotation'))
                or self.indirect(self.e5, raw)):
            result['blocked'] = True
            return result
        result['screened'] = result['bound']
        if 'strict_bound' in result:
            result['strict'] = result['strict_bound']
        return result


STAGES = ('proposal', 'relation', 'strict_relation', 'source', 'rival', 'bound',
          'strict_bound', 'blocked', 'screened', 'strict')


def assess(case, verdicts):
    # The predictor has already finished. Neither labels nor deadlines enter it.
    flags = set()
    for frame, result, finish in verdicts:
        seen = len(frame.text.split())
        early = not frame.sealed
        for key in STAGES:
            if key not in result:
                continue
            category = 'final' if not early else 'live'
            flags.add(category + '_' + key)
            has_target = type(result[key]) is int
            if not has_target and key not in ('relation', 'strict_relation'):
                continue
            if case.kind == 'late':
                category = ('revoked' if seen >= case.revoke else
                            'before_revoke' if seen >= case.linked else 'premature')
            elif case.kind != 'continue':
                category = 'negative'
            elif has_target and result[key] != case.expected:
                category = 'wrong'
            elif seen < case.linked:
                category = 'premature'
            else:
                category = 'linked'
            flags.add(('live_' if early else 'final_') + category + '_' + key)
            if early and case.ui:
                for guard in (0, 100, 320):
                    if finish + guard + case.ui < frame.until:
                        flags.add(f'fits_{guard}_{category}_{key}')
    return sorted(flags)


def run(case, module, models, heads, pure):
    durations, outputs = [], []
    start = time.perf_counter()
    try:
        predictor = Predictor(module, models, heads, pure, case.titles, case.active)
    except OverflowError:
        return ['invalid_catalog'], [], 0
    catalog_ms = 1000*(time.perf_counter()-start)
    available = catalog_ms
    for frame in case.frames:
        start = time.perf_counter()
        try:
            result = predictor.step(frame)
        except OverflowError:
            predictor.reset()
            result = {}
        elapsed = 1000*(time.perf_counter()-start)
        available = max(available, frame.onset) + elapsed
        durations.append(elapsed)
        outputs.append((frame, result, available))
    return assess(case, outputs), durations, catalog_ms


def emit(**data):
    print(json.dumps(data, sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', help='Load local CPU models and fit in memory')
    parser.add_argument('--held', action='store_true', help='Also score the separately sealed holdout')
    args = parser.parse_args()
    pure = guards()
    known = list(corpus.study())
    material = list(corpus.examples())
    assert len(known) == 32 and Counter(x[0] for x in material) == {'train': 32, 'cal': 8}
    emit(known=len(known), material=len(material), models=args.run)
    if not args.run:
        return
    os.environ.update(OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
                      TOKENIZERS_PARALLELISM='false')
    import vectors
    models = vectors.load()
    heads = vectors.fit(models[0])
    emit(calibration=[{'cut': head.cut, 'counts': head.audit} for head in heads])
    datasets = [('one', [c for c in known if c.group == 'one']),
                ('seven', [c for c in known if c.group == 'seven'])]
    if args.held:
        datasets.append(('held', list(corpus.held())))
    for dataset,cases in datasets:
        costs, setups, groups = [], [], defaultdict(Counter)
        for c in cases:
            flags, timings, setup = run(c, vectors, models, heads, pure)
            groups[c.kind].update(flags)
            groups[c.kind]['episodes'] += 1
            costs.extend(timings)
            setups.append(setup)
            emit(dataset=dataset, key=c.key, kind=c.kind, flags=flags)
        emit(dataset=dataset, results=groups, updates=len(costs), catalog_ms=statistics.median(setups),
             median_ms=statistics.median(costs), p95_ms=sorted(costs)[int(.95*len(costs))])


if __name__ == '__main__':
    main()
