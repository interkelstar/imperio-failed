"""Replay sequential E4B speech, policy and tab ranking using two or three KV slots.

The published synthetic flow journal supplies speech, tab order, prior policy
probes and expected routes. Replay the same work regardless of model answers.
Only the first target is scored. No page, evidence, approval or UI operation.
Use --shared-source to move the source qualifier after the common catalog in
both layouts. Treat that separate prompt experiment as a quality change.
"""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import cycle
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter as clock
from types import SimpleNamespace
from unittest.mock import patch

import psutil
import desk_ground as ground
import desk_intent as api
from desk_engine import Engine
from desk_session import caution, presentation

FLOW = Path(__file__).resolve().parents[1]/'flow_holdout'
sys.path.insert(0, str(FLOW))
from brochure import PAGES


def fixtures():
    path, = (FLOW/'evidence').glob('trial-*.jsonl')
    raw = path.read_bytes()
    meta = json.loads(path.with_suffix('.manifest.json').read_bytes())
    rows = [json.loads(line) for line in raw.splitlines()]
    if (not meta['complete'] or sha256(raw).hexdigest() != meta['sha256']
            or [r['case']['key'] for r in rows] != meta['cases']):
        raise ValueError('Incomplete published flow journal')
    facts = cycle(('find', 'read'))
    for row in rows:
        route, before = row['case']['transitions'], row['before']
        if not route or route[0] not in before['order']:
            continue
        tabs = tuple(SimpleNamespace(name=PAGES[key][0], uid=key, selected=key == before['key'])
                     for key in before['order'])
        speech = [v[0] for _, e, v in row['events'] if e == 'speech'][-1]
        previous = [v for _, e, v in row['events'] if e == 'plan'][-1]
        # A source can be followed by a request to reveal a passage or read it.
        ops = ['tab' if t in before['order'] else next(facts) if t == 'fact' else {'end': 'bottom'}[t]
               for t in route]
        yield SimpleNamespace(key=row['case']['key'], words=speech, previous=previous,
                              scene=SimpleNamespace(tabs=tabs, title='Synthetic', incomplete=False),
                              expected=route[0], ops=ops)


def elapsed(start):
    return round(1000*(clock()-start))


class Fixture(Engine):
    """Keep the live authenticated transport and serialization lock."""
    def __init__(self, slots):
        self.slots, self.stage, self.trace = slots, '', []
        popen = subprocess.Popen

        def launch(args, **kw):
            if '--model' in args:
                args = list(args)
                args[args.index('--parallel')+1] = str(slots)
                args[args.index('--ctx-size')+1] = str(4096*slots)
            return popen(args, **kw)

        with patch.object(subprocess, 'Popen', launch):
            super().__init__('vulkan', policy_cache=False)

    def _request(self, conn, method, path, body):
        if path == '/completion' and self.stage == 'policy' and body['id_slot'] == 1:
            body = dict(body, id_slot=self.slots-1)
        return super()._request(conn, method, path, body)

    def ask(self, prompt, *args, **kw):
        answer = super().ask(prompt, *args, **kw)
        self.trace.append(dict(stage=self.stage, answer=answer, ttft=self.ttft_ms, ms=self.ms,
                               input_hash=sha256(prompt.encode()).hexdigest(),
                               cache=self.usage['cache_n'], fresh=self.usage['prompt_n']))
        return answer

    def reset(self, prime_scope):
        self.stage = ''
        self.forget()
        if self.slots == 3:
            self.policy_slot(prime_scope)

    def policy_slot(self, warm):
        result = self._post('POST', '/completion', dict(
            id_slot=2, prompt=self._head+api.SCOPE_PRIME if warm else '.',
            cache_prompt=warm, n_predict=1, temperature=0), timeout=20)
        if not result.get('stop') or result.get('truncated'):
            raise RuntimeError('Policy slot reset failed')


def replay(engine, case, prime_scope):
    engine.trace.clear()
    scene = case.scene
    labels = [name for name, _ in ground.tab_rows(scene.tabs, ground.Memory())]
    start = clock()
    if not engine.prepare(ground.catalog(ground.TAB_KIND, labels)):
        raise RuntimeError('Preparation failed')
    prep = elapsed(start)
    active = clock()
    engine.stage = 'plan'
    plan = api.plan(engine, case.words, context=api.BROWSER, location='none')
    engine.stage = 'policy'
    # Hold the probe schedule fixed, even if the new planner would skip it.
    historical = tuple(api.Order(op) for op in case.previous)
    api.resolve_scope(engine, case.words, (), 'none', historical, lambda: True)
    if caution(case.words) or presentation(case.words):
        api.reported(engine, case.words, lambda: True)
    engine.stage = 'catalog'
    steps = tuple(api.Order(op) for op in case.ops)
    try:
        action = ground.ground(engine, None, lambda: True, case.words, steps[0],
                               scene, ground.Memory(), commands=steps)
        choice = action.item.uid
    except ground.Refused:
        choice = None
    ms = elapsed(active)
    first = next(c for c in engine.trace if c['stage'] == 'catalog')
    start = clock()
    engine.reset(prime_scope)
    reset = elapsed(start)
    return dict(case=case.key, steps=case.ops, plan=[item.op for item in plan],
                choice=choice, expected=case.expected, correct=choice == case.expected,
                prep=prep, active=ms, reset=reset, cycle=prep+ms+reset, catalog_ttft=first['ttft'],
                cached=first['cache'], fresh=first['fresh'], calls=engine.trace.copy())


def run(slots, cases, args):
    start = clock()
    rows = []
    with Fixture(slots) as engine:
        load = elapsed(start)
        proc = psutil.Process(engine.proc.pid)
        start = clock()
        engine.prime(api.PRIME)
        if slots == 3 and args.prime_scope:
            engine.policy_slot(True)
        print(json.dumps(dict(slots=slots, load_ms=load, prime_ms=elapsed(start),
                              shared_source=args.shared_source, prime_scope=args.prime_scope)), flush=True)
        for case in cases:
            row = replay(engine, case, args.prime_scope)
            rows.append(row)
            print(json.dumps(dict(slots=slots, **row)), flush=True)
        for name, group in [('all', rows), ('with_policy', [r for r in rows if any(
                c['stage'] == 'policy' for c in r['calls'])]),
                ('source', [r for r in rows if set(r['steps']) & {'find', 'read'}])]:
            if group:
                values = {k: median(r[k] for r in group) for k in (
                    'prep', 'active', 'reset', 'cycle', 'catalog_ttft', 'cached', 'fresh')}
                print(json.dumps(dict(slots=slots, group=name, n=len(group), median=values,
                                      correct=sum(r['correct'] for r in group),
                                      peak_rss_mib=proc.memory_info().peak_wset//1048576)), flush=True)
    return rows


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--shared-source', action='store_true')
    parser.add_argument('--prime-scope', action='store_true', help='Charge slot 3 scope warm-up to prime/reset')
    parser.add_argument('--reverse', action='store_true', help='Measure three slots first')
    parser.add_argument('cases', nargs='*')
    args = parser.parse_args()
    cases = [c for c in fixtures() if not args.cases or c.key in args.cases]
    if not cases or set(args.cases)-{c.key for c in cases}:
        parser.error('Choose tab tasks from the published flow journal')
    original = ground.base_catalog

    def catalog(kind, labels):
        if args.shared_source and kind != ground.TAB_KIND:
            common = original(ground.TAB_KIND, labels).removesuffix('\nSpeech: ')
            return common+'\nChoose the '+kind+'\nSpeech: '
        return original(kind, labels)

    with patch.object(ground, 'catalog', catalog):
        runs = {n: run(n, cases, args) for n in ((3, 2) if args.reverse else (2, 3))}

    def signature(row):
        return [(c['input_hash'], c['answer']) for c in row['calls']]

    for field in ('plan', 'choice', 'calls'):
        different = [a['case'] for a, b in zip(runs[2], runs[3], strict=True)
                     if (signature(a) != signature(b) if field == 'calls' else a[field] != b[field])]
        print(json.dumps(dict(compare=field, changed=different)))


if __name__ == '__main__':
    main()
