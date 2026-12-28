"""Synthetic, model-only b13368 experiment. No engine service, desktop or input."""
import ast
from collections import Counter
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BATCHED = HERE.parent / 'batched'
sys.path[:0] = [str(BATCHED), str(ROOT / 'src')]
from abi import C, require
from coissue import question, api, Decoder, now
from decode import Request, shared
from witness import detached, wait
import witness_rules as rules

HEAD, TAIL = '<|turn>user\n', '<turn|>\n<|turn>model\n'
BIAS = 4.596
PUBLIC = {0: api.PRIME, 2: api.ATTRIBUTION, 1: api.WITHDRAWAL,
          3: api.AFTER_VISIT, 4: api.SCROLL_SOURCE}
GRAMMAR = 'root ::= "A" | "B"'
WIDTH = {'serial': 1, 'two': 2, 'three': 3, 'idle': 3}
CONTROL = ('serial', 'two', 'three')
PACED = (*CONTROL, 'idle')
PROBES = ('Перейди на соседнюю вкладку.', 'Он просил меня перейти на соседнюю вкладку.',
          'Открой окно с нотами. Хотя оставь всё как есть.', 'Разверни, пожалуйста, сетку аккордов.')


def sources():
    # Keep the two distinct terminal margins pinned to the application's
    # own structured request settings. Never take a bias from a command line.
    code = ast.parse((ROOT / 'src/desk_engine.py').read_bytes())
    settings = {}
    for node in ast.walk(code):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Name):
            for value in node.body:
                if isinstance(value, ast.Assign) and ast.unparse(value.targets[0]) == "body['logit_bias']":
                    settings[node.test.id] = ast.literal_eval(value.value)
    require(settings == {'attribution': [['A', BIAS]], 'withdrawal': [['B', BIAS]]},
            'Unexpected model bias policy')
    raw = (BATCHED / 'evidence/witness.jsonl').read_bytes()
    require(sha256(raw).hexdigest() == '829f8574016cf5980aca7b122f07e9ead40dd331859f3dac81f02e0a5dc746a1',
            'Unexpected witness log')
    records = list(map(json.loads, raw.splitlines()))
    cases = {c.key: c for c in rules.cases() if c.key in ('b74', 'b77')}
    for case in cases.values():
        traces = [r for r in records if r.get('mode') == 'seven' and r['key'] == case.key]
        assert [r['block'] for r in traces] == [2, 3]
        assert all(r['digest'] == rules.fingerprint(case) for r in traces)
        case.cpu = [[item['cpu'] for item in r['records']] for r in traces]
        case.priors = [[item['prior'] for item in r['records']] for r in traces]
        for rows in case.cpu:
            for (at, _), end, cpu in zip(case.live, case.ends, rows, strict=True):
                assert at <= cpu['start'] <= cpu['finish']
                assert cpu['target'] is None or (cpu['state'] == 'matched' and cpu['finish'] < end)
    assert set(cases) == {'b74', 'b77'}
    detached()
    return cases


def withdrawal(words):
    """Capture the real speech-only prompt, never inject a planner result."""
    calls = []

    def ask(prompt, limit, *, slot, grammar, current, withdrawal):
        require(withdrawal and slot == 1 and limit == 1 and grammar == GRAMMAR
                and prompt.startswith(api.WITHDRAWAL), 'Unexpected withdrawal prompt')
        calls.append(Request(slot, prompt, grammar, limit))
        return 'A'

    api.withdrawal_conflict(SimpleNamespace(ask=ask), words, lambda: True)
    only, = calls
    return only


def template_check(backend, words):
    """Cross-check two independent historical token-count observations."""
    sample = HEAD+api.PRIME+'Speech: "Синтетическая запись"'+TAIL+'["'
    ids = backend.tokens(sample)
    require(len(ids) == 296, 'Unexpected template size')
    rendered = []

    def capture(prompt, limit, *, prefix, **options):
        rendered.append(backend.tokens(HEAD+prompt+TAIL+prefix))
        return '["Wait"]'

    api.plan(SimpleNamespace(ask=capture), words, context=api.BROWSER, location='none')
    first, = rendered
    require(len(first) == 306 and shared(backend.tokens(HEAD+api.PRIME), first) == 281,
            'Unexpected first b74 input or public prefix')
    return ids


class Margins:
    """Add the opposite one-token vote to the pinned native sampler."""
    def __init__(self, base):
        self.base = base
        self.ids = {}
        self.withdraw = set()
        for name in ('A', 'B'):
            token, = base.tokens(name, special=False)
            require(token >= 0 and base.piece(token) == name.encode(), 'Unexpected binary token')
            self.ids[name] = token
        require(self.ids['A'] != self.ids['B'], 'Coincident vote tokens')
        base.configure_bias(BIAS, self.ids['A'])

    def __getattr__(self, key):
        return getattr(self.base, key)

    def process(self, entries):
        self.withdraw = {i for i, (slot, _, _, output) in enumerate(entries) if output and slot == 1}
        self.base.process(entries)

    def sample(self, sampler, index):
        token = self.base.sample(sampler, index)
        if index not in self.withdraw:
            return token
        # Only the single legal B ID gets a positive margin. The sampler
        # is terminal. Do not edit model logits or continue this sequence.
        require(token in self.ids.values(), 'Unknown ID for withdrawal reply')
        if token == self.ids['B']:
            return token
        address = self.base.api.get_logits_ith(self.base.ctx, index)
        require(address, 'Missing withdrawal logits')
        logits = C.cast(address, C.POINTER(C.c_float))
        other = self.ids['B']
        boosted, best = C.c_float(logits[other]+C.c_float(BIAS).value).value, logits[token]
        require(isfinite(boosted) and isfinite(best) and boosted != best, 'Ambiguous withdrawal vote')
        return other if boosted > best else token


def measure(decoder, words, mode, clock, deadline=None, *, proposal=False):
    """Keep collecting a complete plan. No decision or ticket may leave this process."""
    width = 1 if proposal else WIDTH[mode]
    row = dict(started=clock(), width=width, proposal=proposal, progress=[])
    cost = Counter()
    answers = {}

    def valid():
        return deadline is None or clock() < deadline

    def progress(orders):
        tick = clock()
        if deadline is not None and tick >= deadline:
            raise InterruptedError
        row['progress'].append([tick, [o.op for o in orders]])

    def done(slot, value):
        require(slot not in answers, 'Repeated answer on one revision')
        answers[slot] = value
        if slot == 0:
            row['plan_at'] = clock()
            return
        require(slot in (1, 2) and value in ('A', 'B'), 'Unexpected terminal reply')
        if slot == 1:
            row.update(withdraw=value, withdrawn_at=clock())
        else:
            row.update(attribution=value, attributed=clock())

    def ask(prompt, limit, *, grammar, prefix, on_token, current):
        require(current is valid and grammar == api.BROWSER_RULE and prefix == '["'
                and prompt.endswith('Speech: '+json.dumps(words, ensure_ascii=False)),
                'Unexpected planning request')

        def piece(slot, text):
            if slot == 0:
                row.setdefault('token', clock())
                on_token(text)

        def run(batch):
            decoder.run(batch, False, valid, piece, done, cost)

        # Width one is the ordinary sequential reference. Width two
        # still pays for a separate withdrawal pass after plan collection.
        batch = [Request(0, prompt, grammar, limit, prefix)]
        if width >= 2:
            batch.append(question(words))
        if width == 3:
            batch.append(withdrawal(words))
        run(batch)
        if width == 1 and (not proposal or row['progress'] and row['progress'][0][1] == ['tab']):
            run([question(words)])
        if not proposal and width < 3:
            run([withdrawal(words)])
        return answers[0]

    try:
        orders = api.plan(SimpleNamespace(ask=ask), words, current=valid, progress=progress,
                          context=api.BROWSER, location='none')
        if not valid():
            raise InterruptedError
        row.update(complete=clock(), plan=[o.op for o in orders])
    except InterruptedError:
        require(not valid(), 'Unexpected cancellation')
        row['canceled'] = clock()
    row['cost'] = dict(cost)
    return row


def advance(history, event, index, words, target, scope, onset, end):
    """A fresh earlier vote is only a scheduling witness. Never renew a veto."""
    if not event:
        return
    if event.get('withdraw') == 'A':
        history.prior = None
        return
    progress = event['progress']
    first = progress[0][1][0] if progress else None
    history.result(words, target, scope, dict(event, index=index, onset=onset, deadline=end,
                                            sealed=False, op=first, fresh=bool(first)))


def paced(decoder, case, block, mode, timer=now, pause=wait):
    """Use recorded CPU completions and votes. New inference timings supply all GPU replies."""
    history, rows = rules.History('seven'), []
    scope = (case.names, case.active)
    decoder.reset(PUBLIC)
    zero = timer()-case.live[0][0]
    clock = lambda: timer()-zero
    free = 0.
    for i, ((at, words), end, cpu) in enumerate(zip(case.live, case.ends, case.cpu[block], strict=True)):
        pause(clock, cpu['finish'])
        target = cpu['target']
        prior = history.publication(i, words, target, scope)
        event = None
        state = 'run'
        if cpu['state'] in ('expired', 'indirect'):
            state = 'blocked'
        elif mode == 'idle' and prior is not None and at < free:
            state = 'busy'
        elif clock() >= end:
            state = 'late'
        else:
            # Before a concrete earlier candidate all modes build exactly
            # the same serial witness. No request in that phase can count.
            event = measure(decoder, words, mode, clock, end, proposal=prior is None)
            free = clock()
        rows.append(dict(prior=prior, state=state, event=event, free=free))
        advance(history, event, i, words, target, scope, at, end)
    return rows
