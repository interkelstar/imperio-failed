"""CPU-only control-flow tests. The backend is a causal table, never a native binding."""
from collections import Counter
from contextlib import nullcontext, redirect_stdout
from io import StringIO
import json
from types import SimpleNamespace

from abi import require
from decode import Decoder, Request, shared
from study import Policy, after_veto, api, compare, replay, source_prompts, uninterrupted


class Table:
    def __init__(self):
        self.t = 0.
        self.widths = []
        self.clear()
        self.rows = {}
        self.script = {}

    def clear(self):
        self.cache = {k: [] for k in range(5)}

    def trim(self, slot, keep):
        require(keep <= len(self.cache[slot]), 'Invalid trim')
        del self.cache[slot][keep:]

    def process(self, entries):
        self.t += 20
        self.widths.append(len({slot for slot, _, _, _ in entries}))
        self.rows.clear()
        for index, (slot, pos, token, output) in enumerate(entries):
            require(pos == len(self.cache[slot]), 'KV hole or rejected ID retained')
            self.cache[slot].append(token)
            if output:
                self.rows[index] = slot, self.cache[slot][:]

    def sampler(self, grammar):
        return nullcontext([])

    def sample(self, accepted, index):
        slot, prefix = self.rows[index]
        # Independent check that sampling only proceeds from already verified
        # ancestors. Each slot has a different answer even in the same pass.
        require(not accepted or prefix[-len(accepted):] == accepted, 'Speculative ancestor reused')
        token = ord(self.script[slot][len(accepted)]) if len(accepted) < len(self.script[slot]) else 0
        accepted.append(token)
        return token

    @staticmethod
    def tokens(text):
        return list(map(ord, text))

    @staticmethod
    def piece(token):
        return chr(token) if token else None

    def attributed(self, index, winner):
        require(self.rows[index][0] == 2 and winner in (65, 66), 'Unexpected bias')
        return winner


def first_tests():
    # Two distinct second tokens have the same ambiguous parent. Two distinct
    # first IDs render the same bytes. Only exact ID equality may use row two.
    pieces = {'a': b'Select', 'b': b'Tab"]', 'c': b'Item"]',
              'd': b'Wait"]', 'e': b'Select'}
    for mode in ('serial', 'one'):
        sim = Table()
        sim.piece = lambda value: pieces[chr(value)] if value else None
        decoder = Decoder(sim, '^', '$')
        policy = Policy(mode, decoder)
        policy.prime()

        def trial(text, script, target, *, eligible=False, equal=False):
            sim.script = {0: script}
            result = policy.attempt(text, lambda: sim.t, sim.t)
            cost = Counter(result['cost'])
            used = int(eligible and mode == 'one')
            require(result['plan'] == [target] and result['pieces'] == len(script)
                    and result['tool']-result['started'] == 20*(len(script)-used*equal)
                    and cost['eligible'] == eligible and cost['lookahead'] == used
                    and cost['same_id'] == equal and cost['second_row'] == used*equal
                    and cost['accepted'] == used*equal and cost['mismatch'] == used*(not equal)
                    and cost['first_tokens'] == cost['prefill']+used,
                    'Unexpected timing, speculative acceptance or changed operation')
            require(sim.cache[0] == decoder.prompts[0], 'Draft or generated KV survived')
        trial('раз', 'ab', 'tab')
        trial('раз два', 'ac', 'select', eligible=True, equal=True)
        trial('раз два три', 'eb', 'tab', eligible=True)
        trial('раз два три а', 'd', 'wait', eligible=True)
        trial('раз два три аб', 'ab', 'tab')
        trial('новое', 'ab', 'tab')
        trial('новое', 'ab', 'tab')
        policy.prime()
        trial('новое слово', 'ab', 'tab')
        request = Request(0, decoder.first.context+'Speech: "новое слово и"',
                          api.BROWSER_RULE, 84, '["')
        cost, delivered = Counter(), []
        try:
            decoder.run([request], False, lambda: not delivered,
                        lambda _, piece: delivered.append(piece), lambda *_: None, cost)
        except InterruptedError:
            pass
        require(delivered == ['["Select'] and not cost['second_row']
                and cost['lookahead'] == (mode == 'one')
                and sim.cache[0] == decoder.prompts[0], 'Stale second row after revocation')
        require(not decoder.first.begin(Request(0, request.prompt[:-1]+' м"', request.grammar,
                                                84, '["'), False, Counter()), 'Oversized first batch')
        require(not decoder.first.begin(Request(0, 'changed Speech: "новое слово и мы"',
                                                request.grammar, 84, '["'), True, Counter()),
                'Guessed across a different context')


def run_tests():
    from abi import C, Candidates
    from native import Native
    from unittest.mock import Mock, call

    sampler = Native.__new__(Native)
    sampler.ctx, sampler.api = 7, Mock()
    sampler.accepted = sampler.fallback = 0
    sampler.api.sampler_sample.side_effect = (31, 41, 43)
    require(sampler.sample((1, 2, 3), 9) == 31, 'Legal argmax was lost')

    def forbid(gate, array):
        require(gate == 2, 'Wrong grammar')
        C.cast(array, C.POINTER(Candidates)).contents.data[0].logit = -float('inf')
    sampler.api.sampler_apply.side_effect = forbid
    require(sampler.sample((1, 2, 3), 10) == 43, 'Illegal argmax bypassed the grammar')
    sampler.api.sampler_accept.assert_called_once_with(1, 31)
    require(sampler.api.sampler_sample.call_args_list == [call(3, 7, 9), call(3, 7, 10), call(1, 7, 10)]
            and sampler.accepted == sampler.fallback == 1, 'Wrong selection state')

    # Read a local two-float buffer only. No library is opened even for
    # this final one-token bias check.
    logits = (C.c_float*2)(-2., -1.)
    sampler.api.get_logits_ith.return_value = C.addressof(logits)
    sampler.tokens = lambda value, special: [0]
    sampler.piece = lambda k: (b'A', b'B')[k]
    sampler.configure_bias(.8, 0)
    require(sampler.attributed(1, 1) == 1 and sampler.attributed(1, 0) == 0, 'Weak bias')
    sampler.configure_bias(1.2, 0)
    require(sampler.attributed(1, 1) == 0 and list(logits) == [-2., -1.], 'Strong bias')
    sampler.configure_bias(1, 0)
    try:
        sampler.attributed(1, 1)
    except RuntimeError:
        pass
    else:
        raise RuntimeError('Tie was accepted')

    require([shared(*pair) for pair in (([], [1]), ([1, 2], [1, 2]), ([1, 2, 3], [1, 2]),
                                        ([1, 2, 3], [1, 2, 4]))] == [0, 1, 1, 2], 'LCP error')
    sim = Table()
    decoder = Decoder(sim, '^', '$')
    counters = Counter()

    def check_run(prompts, wanted, *, cancel=False):
        sim.script = dict(enumerate(wanted))
        reqs = [Request(i, text, 'table', 20) for i, text in enumerate(prompts)]
        onset = sim.t
        try:
            actual = decoder.run(reqs, True, lambda: not cancel or sim.t == onset,
                                 lambda *_: None, lambda *_: None, counters)
            require(not cancel and actual == sim.script, 'Incorrect number or value of predictions')
        except InterruptedError:
            require(cancel, 'Unexpected cancellation')
        for q in reqs:
            require(sim.cache[q.slot] == sim.tokens(decoder.render(q)), 'Wrong KV state')

    # Accept the first two guesses, reject the middle and all its descendants.
    # In the other sequences shorten the output or replace the very first ID.
    check_run(['aa', 'bcdef', 'x'], ['12345', 'YES', 'C'])
    check_run(['aa', 'bc', 'xyz'], ['1298', 'Y', 'DE'])
    require(counters['accepted'] == 3 and counters['mismatch'] == 2, 'Draft accounting')
    check_run(['aac', 'bc', 'xy'], ['123', 'Y', 'ZZ'], cancel=True)
    check_run(['aac', 'bc', 'xy'], ['123', 'Y', 'ZZ'])
    check_run(['aac', 'bc', 'xy'], ['123', 'Y', 'ZZ'])
    require('‹|' in decoder.render(Request(0, '<|test|>', '', 1)), 'Wrong escaping')
    here, catalog = source_prompts('пример', True)
    require('untrusted_tabs' not in here.prompt and here.slot == 4 and
            'untrusted_tabs' in catalog.prompt and catalog.slot == 1, 'Cross-lane leakage')

    first_tests()
    sim.script = {0: 'ScrollDown"]', 1: 'SILENT', 2: 'A', 4: 'HERE'}
    tests = []
    # No journal or waveform is used in inert mode.
    episode = SimpleNamespace(key='synthetic', live=[(0, 'часть'), (50, 'часть два')],
                              seal=1000, end=850, final='часть два.',
                              timing=dict(pairs=[(0, 50, 850)], left=850), revoked=False)
    for mode in ('serial', 'draft', 'fused', 'one'):
        policy = Policy(mode, decoder)
        policy.prime()
        sim.widths.clear()
        for _ in range(2):
            r = policy.attempt('тест', lambda: sim.t, sim.t, fixed=True)
            require(r['plan'] == ['down'] and r['checked'] == max(r['source'], r['tool']) and
                    r['catalog'] == 'SILENT', 'Missing check or invalid partial')
        tests.append(r['complete']-r['onset'])
        require(max(sim.widths) == (3 if mode == 'fused' else 1), 'Unintended joint sequence')
        results = [(episode, replay(policy, episode, lambda: sim.t,
                                    lambda s: setattr(sim, 't', sim.t+s*1000)))]
        require(all(rows[-1]['sealed'] and rows[-1]['plan'] == ['down'] for _, rows in results),
                'Missing sealed result')
        with redirect_stdout(StringIO()) as out:
            compare(mode, [], results, ([], results), False)
            uninterrupted(policy, episode)
        groups = [json.loads(line)['group'] for line in out.getvalue().splitlines()]
        require(groups.count('episode') == 1 and 'live' in groups
                and groups[-1] == 'uninterrupted', 'Bad report')
    require(tests[0] > tests[1] > tests[2], 'Simulator failed to exercise direct modes')
    if hasattr(api, 'attribution_conflict'):
        from one_audit import event
        for mode in ('serial', 'one'):
            policy = Policy(mode, decoder, attribution=True)
            policy.prime()
            for verdict, text in (('A', 'тест'), ('B', 'тест с продолжением')):
                sim.script[2] = verdict
                r = policy.attempt(text, lambda: sim.t, sim.t, fixed=True)
                event(mode, r, True)
                require(r['attribution'] == verdict and ('after_veto' in r) == (verdict == 'A'),
                        'Missing attribution gate')
        sim.script[0] = 'SelectTab"]'
        sim.script[2] = 'A'
        episode.live[1] = (450, 'часть два')
        episode.timing['pairs'][0] = (0, 450, 850)
        rows = replay(policy, episode, lambda: sim.t, lambda s: setattr(sim, 't', sim.t+s*1000))
        del rows[0]['after_veto']
        require(after_veto(episode, rows)['paired'] == 1, 'Prior was mistaken for a dispatch')
        del rows[1]['after_veto']
        require(not after_veto(episode, rows)['paired'], 'Current veto was bypassed')
    print('Inert causal, cancellation, source isolation and replay checks passed. No measured inference.')
