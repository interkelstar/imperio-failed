"""CPU-only control-flow tests. The backend is a causal table, never a native binding."""
from collections import Counter
from contextlib import nullcontext, redirect_stdout
from io import StringIO
import json

from abi import require
from decode import Decoder, Request, shared
from study import Policy, compare, handoff, replay, source_prompts


class Table:
    def __init__(self):
        self.t = 0.
        self.widths = []
        self.clear()
        self.rows = {}
        self.script = {}

    def clear(self):
        self.cache = {k: [] for k in range(3)}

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
    require('untrusted_tabs' not in here.prompt and here.slot == 2 and
            'untrusted_tabs' in catalog.prompt and catalog.slot == 1, 'Cross-lane leakage')

    sim.script = {0: 'ScrollDown"]', 1: 'SILENT', 2: 'HERE'}
    tests = []
    for mode in ('serial', 'draft', 'fused'):
        policy = Policy(mode, decoder)
        policy.prime()
        sim.widths.clear()
        for _ in range(2):
            r = policy.attempt('тест', lambda: sim.t, sim.t, fixed=True)
            require(r['plan'] == ['down'] and r['checked'] == max(r['source'], r['tool']) and
                    r['catalog'] == 'SILENT', 'Missing check or invalid partial')
        tests.append(r['complete']-r['onset'])
        require(max(sim.widths) == (3 if mode == 'fused' else 1), 'Unintended joint sequence')
        results = [(e, replay(policy, e, lambda: sim.t, lambda s: setattr(sim, 't', sim.t+s*1000)))
                   for e in handoff.episodes(('b74', 'b77', 'b97'))]
        require(all(rows[-1]['sealed'] and rows[-1]['plan'] == ['down'] for _, rows in results),
                'Missing sealed result')
        with redirect_stdout(StringIO()) as out:
            compare(mode, [], results, ([], results), False)
        groups = [json.loads(line)['group'] for line in out.getvalue().splitlines()]
        require(groups.count('episode') == 3 and 'live' in groups, 'Bad report')
    require(tests[0] > tests[1] > tests[2], 'Simulator failed to exercise direct modes')
    print('Inert causal, cancellation, source isolation and replay checks passed. No measured inference.')
