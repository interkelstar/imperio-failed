"""Synthetic, serial E4B slot cost study. No desktop, input or action executor."""
from argparse import ArgumentParser
import ast
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter as clock
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
PAGES = ROOT/'bench/postconditions/pages.py'
PIN = '816bc121ba2089f24e86bb508ba115d8c33e2a7d1e2cb8bc39520dd1b677c48e'
# Zero-based rows in the published text set. None denotes a scroll-source probe.
SCHEDULE = ((16, 'pageup'), (0, None), (17, 'bottom'), (32, None),
            (18, 'up'), (1, None), (19, 'pagedown'), (33, None))
LAYOUT = {'A': (), 'B': ('visit',), 'D': ('visit', 'source')}


def emit(**values):
    print(json.dumps(values), flush=True)


def ms(start):
    return round((clock()-start)*1000, 2)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def cases():
    text = PAGES.read_text(encoding='utf-8')
    if sha256(text.encode()).hexdigest() != PIN:
        raise ValueError('Unexpected page fixtures')
    node, = [s for s in ast.parse(text).body if isinstance(s, ast.Assign)]
    data = ast.literal_eval(node.value)
    if len(data) != 48 or node.targets[0].id != 'CASES':
        raise ValueError('Unexpected fixture layout')
    for key, move in SCHEDULE:
        words, titles, active, target = data[key]
        tabs = tuple(SimpleNamespace(name=t, uid=(i+1,), complete_name=True, selected=i == active)
                     for i, t in enumerate(titles))
        if not (0 <= active < len(tabs) and 0 <= target < len(tabs) and words):
            raise ValueError('Incomplete example')
        scene = SimpleNamespace(title=titles[active], tabs=tabs, selected=tabs[active],
                                window=SimpleNamespace(browser=True), incomplete=False)
        yield SimpleNamespace(key=key, words=words, scene=scene, move=move, target=target,
                              path='visit' if move else 'source', here=target == active)


def checked_args(args, arm):
    args = list(args)
    slots = 3 + len(LAYOUT[arm])
    if (Path(args[0]).name != 'llama-server.exe' or '--swa-full' not in args or
            '--offline' not in args or '--no-cache-idle-slots' not in args or
            args[args.index('--cache-ram')+1] != '0'):
        raise RuntimeError('Unexpected worker configuration')
    for flag, scale in (('--parallel', 1), ('--ctx-size', 4096)):
        i = args.index(flag)+1
        if args[i] != str(3*scale):
            raise RuntimeError('Expected the three-slot Vulkan baseline')
        args[i] = str(slots*scale)
    return args


def check(rows):
    """Source and fixture checks only. Do not import the desktop stack."""
    for module, required in (
            ('desk_engine', ('_request', '_post', 'prepare', 'ask', 'prime', 'forget')),
            ('desk_intent', ('plan', 'visit_goal', 'scroll_here')),
            ('desk_match', ('rival_source',)), ('desk_ground', ('ground', 'tab_rows', 'catalog'))):
        source = (ROOT/'src'/(module+'.py')).read_text(encoding='utf-8')
        found = {f.name for f in ast.walk(ast.parse(source)) if isinstance(f, ast.FunctionDef)}
        if not found.issuperset(required):
            raise ValueError('Changed API in '+module)
    if (len(rows) != len({c.key for c in rows}) or len(rows) != 8
            or sum(bool(c.move) for c in rows) != 4 or sum(c.here for c in rows) != 2
            or any(c.move and c.here for c in rows)):
        raise ValueError('Invalid schedule')
    args = ('llama-server.exe --offline --swa-full --no-cache-idle-slots --cache-ram 0 '
            '--parallel 3 --ctx-size 12288').split()
    for arm, n in zip('ABD', (3, 4, 5), strict=True):
        if checked_args(args, arm)[-3:] != [str(n), '--ctx-size', str(4096*n)]:
            raise ValueError('Wrong context size')
    emit(check='static', pages=PIN, keys=[c.key for c in rows])


def engine_type(api):
    from desk_engine import Engine

    class Probe(Engine):
        @staticmethod
        def _check_prefixes():
            # Route the two checks below, including in the three-slot arm.
            return {}

        def __init__(self, arm):
            instructions = dict(visit=api.AFTER_VISIT, source=api.SCROLL_SOURCE)
            self.extra = {i: instructions[k] for i, k in enumerate(LAYOUT[arm], 3)}
            self.dirty = set(self.extra)  # Cold prime each additional context.
            self.calls, self.restored = [], []
            popen = subprocess.Popen

            def launch(args, **kw):
                return popen(checked_args(args, arm), **kw)

            with patch.object(subprocess, 'Popen', launch):
                super().__init__('vulkan', policy_cache=True)

        def _request(self, conn, method, path, body):
            if path == '/completion' and body.get('stream'):
                logical = body['id_slot']
                for slot, instruction in self.extra.items():
                    if body['prompt'].startswith(self._head+instruction):
                        if logical != (1 if slot == 3 else 2) or self.stage != LAYOUT['D'][slot-3]:
                            raise RuntimeError('Unexpected slot owner')
                        self.dirty.add(slot)  # Include a request interrupted in transport.
                        body = dict(body, id_slot=slot)
                self.calls.append(dict(stage=self.stage, slot=body['id_slot'],
                                       request=digest(dict(body, id_slot=logical))))
            return super()._request(conn, method, path, body)

        def _post(self, method, path, body=None, timeout=5):
            result = super()._post(method, path, body, timeout)
            if path == '/completion':
                self.restored.append(body['id_slot'])
                # The last ordinary prime runs under Engine's exclusive lease,
                # after the reader has drained. Failures close this worker.
                if body['id_slot'] == 2 and body['prompt'] == self._head+api.SCOPE_PRIME:
                    for slot in sorted(self.dirty):
                        clear = dict(body, id_slot=slot, prompt=self._head+self.extra[slot])
                        answer = super()._post(method, path, clear, timeout)
                        if not answer.get('stop') or answer.get('truncated'):
                            raise RuntimeError('Private context reset failed')
                        self.restored.append(slot)
                        self.dirty.remove(slot)
            return result

        def ask(self, prompt, *args, **kw):
            answer = super().ask(prompt, *args, **kw)
            self.calls[-1].update(reply=digest(answer), ttft=self.ttft_ms, ms=self.ms,
                                  **self.usage)
            return answer

        def reset(self):
            expected = [1, 0, 2, *sorted(self.dirty)]
            self.restored.clear()
            start = clock()
            self.forget()
            elapsed = ms(start)
            if self.dirty or self.restored != expected:
                raise RuntimeError('Incomplete reset')
            return elapsed

    return Probe


def replay(engine, arm, c, models):
    api, ground, retrieval, rival_source = models
    valid = lambda: True  # Frozen text and synthetic scene for the entire chain.
    engine.calls = []
    tabs = c.scene.tabs
    labels = [title for title, _ in ground.tab_rows(tabs, ground.Memory())]
    engine.stage = 'prepare'
    start = clock()
    if not engine.prepare(ground.catalog(ground.TAB_KIND, labels)):
        raise RuntimeError('Catalog prefill failed')
    prep = ms(start)
    engine.stage = 'plan'
    active = clock()
    plan = api.plan(engine, c.words, current=valid, context=api.BROWSER, location='none')
    planned = ms(active)
    first = engine.ttft_ms
    detail = {}
    if c.move:
        # A fixed proposed route, not a way to amend or execute the model plan.
        commands = (api.Order('tab'), api.Order(c.move))
        engine.stage = 'catalog'
        try:
            proposal = ground.ground(engine, retrieval, valid, c.words, commands[0], c.scene,
                                     ground.Memory(), commands=commands)
            chosen = tabs.index(proposal.item)
        except ground.Refused:
            chosen = None
        detail.update(target=chosen, expected=c.target, plan_match=plan == commands)
    engine.stage = c.path
    probe = clock()
    if c.move:
        value = api.visit_goal(engine, c.words, valid)
        detail.update(goal=value, expected_goal=api.TRAVEL[c.move])
    else:
        here = api.scroll_here(engine, c.words, valid)
        detail.update(here=here, expected_here=c.here)
    query = ms(probe)
    probe_call = engine.calls[-1]
    if not c.move:
        engine.stage = 'rival'
        veto = rival_source(engine, retrieval, c.words, tabs, valid) if here else None
        detail.update(rival_veto=veto, combined_here=here and not veto)
    elapsed = ms(active)
    expected_slot = (3+LAYOUT[arm].index(c.path) if c.path in LAYOUT[arm]
                     else 1 if c.move else 2)
    if probe_call['slot'] != expected_slot or probe_call['stage'] != c.path:
        raise RuntimeError('Probe missed its assigned slot')
    reset = engine.reset()
    return dict(key=c.key, path=c.path, plan=[o.op for o in plan], **detail,
                prep=prep, plan_ms=planned, plan_ttft=first, active=elapsed, query=query,
                prompt_ms=probe_call['prompt_ms'], fresh=probe_call['prompt_n'],
                cached=probe_call['cache_n'], reset=reset, restored=engine.restored.copy(),
                cycle=round(prep+elapsed+reset, 2), calls=engine.calls)


def signature(row):
    return (row['plan'], row.get('target'), row.get('goal'), row.get('here'), row.get('rival_veto'),
            [(c['stage'], c['request'], c.get('reply')) for c in row['calls']])


def exclusive(psutil, pid=None):
    ids = {p.pid for p in psutil.process_iter(['name'])
           if (p.info['name'] or '').lower() in ('llama-server.exe', 'flm.exe')}
    if ids != ({pid} if pid is not None else set()):
        raise RuntimeError('Unexpected model worker. Discard this run.')


def run(arm, batch, rows, models, probe, psutil):
    exclusive(psutil)
    start = clock()
    out = []
    with probe(arm) as engine:
        load = ms(start)
        proc = psutil.Process(engine.proc.pid)
        exclusive(psutil, proc.pid)
        api = models[0]
        start = clock()
        engine.prime(api.PRIME)
        prime = ms(start)
        if engine.dirty or engine.restored != [0, 2, *engine.extra]:
            raise RuntimeError('Incomplete cold prime')
        start = clock()
        engine.stage = 'warm'
        if not engine.prepare('Synthetic warm-up'):
            raise RuntimeError('Warm-up failed')
        api.plan(engine, 'Прогрев.', context=api.BROWSER, location='none')
        engine.reset()
        warm = ms(start)
        for case in rows:
            out.append(replay(engine, arm, case, models))
            exclusive(psutil, proc.pid)
        peak = proc.memory_info().peak_wset // 1048576
    exclusive(psutil)
    for prev, nxt in zip(out, out[1:]):
        prev['next_ttft'] = round(prev['reset']+nxt['prep']+nxt['plan_ttft'], 2)
    for row in out:
        emit(batch=batch, arm=arm, **row)
    cycle = round(sum(r['cycle'] for r in out), 2)
    emit(batch=batch, arm=arm, load=load, prime=prime, warm=warm, peak_worker_rss_mib=peak,
         total_cycles=cycle, total_reset=round(sum(r['reset'] for r in out), 2),
         cycles_plus_prime=round(cycle+prime, 2), max_cycle=max(r['cycle'] for r in out))
    return out


def compare(batch, base, test, left, right):
    for path in ('visit', 'source'):
        pairs = [(a, b) for a, b in zip(left, right, strict=True) if a['path'] == path]
        changed = [a['key'] for a, b in pairs if a['key'] != b['key'] or signature(a) != signature(b)]
        delta = {key: round(median(b[key]-a[key] for a, b in pairs if key in a), 2)
                 for key in ('query', 'prompt_ms', 'fresh', 'cached', 'active', 'prep',
                             'plan_ttft', 'reset', 'cycle', 'next_ttft')}
        emit(batch=batch, test_minus_base=test+'-'+base, path=path, n=len(pairs),
             changed=changed, median_delta=delta,
             total_cycle_delta=round(sum(b['cycle']-a['cycle'] for a, b in pairs), 2))


def measure(rows, orders):
    sys.path.insert(0, str(ROOT/'src'))
    import pywin32_bootstrap
    import win32api
    import win32event
    import psutil

    owner = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        if win32api.GetLastError() == 183:
            raise RuntimeError('Imperio already active')
        exclusive(psutil)
        import desk_ground as ground
        import desk_intent as api
        from desk_match import rival_source
        from next_relevance import Encoder, Retrieval

        probe = engine_type(api)
        retrieval = Retrieval()
        retrieval.comparison = Encoder()
        retrieval.comparison.encode(['Прогрев'])
        retrieval.scores('Прогрев', ['Проверка'])
        models = api, ground, retrieval, rival_source
        first = None
        for order in orders:
            runs = {a: run(a, order, rows, models, probe, psutil) for a in order}
            for base, test in ('AB', 'BD', 'AD'):
                compare(order, base, test, runs[base], runs[test])
            if first:
                for arm in order:
                    compare('repeat', arm+'1', arm+'2', first[arm], runs[arm])
            first = runs
    finally:
        owner.Close()


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true', help='Static checks only')
    mode.add_argument('--measure', action='store_true', help='Start the local Vulkan workers serially')
    parser.add_argument('--order', choices=('both', 'ABD', 'DBA'), default='both')
    args = parser.parse_args()
    rows = tuple(cases())
    check(rows)
    if args.measure:
        measure(rows, ('ABD', 'DBA') if args.order == 'both' else (args.order,))
