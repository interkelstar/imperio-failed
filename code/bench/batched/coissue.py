"""Co-decode two independent speech prompts in one native first batch. No UI or input."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'src')]

from abi import require, verify
from decode import Decoder, Request
from study import (LIVE, Policy, after_veto, api, compare, emit, handoff, now,
                   probes, replay, stats, uninterrupted)

CASES = ('b74', 'b77', 'b97')
MODES = ('http', 'serial', 'coissue')


def question(words):
    """Capture exactly the request that the normal attribution check would submit."""
    requests = []

    def capture(prompt, limit, *, slot, grammar, attribution, current):
        require(attribution and slot == 2 and prompt.startswith(api.ATTRIBUTION),
                'Unexpected attribution policy')
        requests.append(Request(slot, prompt, grammar, limit, attribution=True))
        return 'B'  # Only constructing a prompt. No model decision here.

    api.attribution_conflict(SimpleNamespace(ask=capture), words, lambda: True)
    only, = requests
    return only


class SameAttempt:
    """Lives for just one Policy.attempt, including any interrupted native batch."""
    def __init__(self, decoder, words, clock):
        self.decoder, self.words, self.clock = decoder, words, clock
        self.question = self.current = None
        self.times = {}

    def run(self, requests, draft, current, piece, done, cost):
        q, = requests
        require(not draft, 'No lookahead or drafted tokens in this comparison')
        if q.slot == 0:
            require(self.current is None and q.grammar == api.BROWSER_RULE and
                    q.prompt.endswith('Speech: '+json.dumps(self.words, ensure_ascii=False)),
                    'Unrelated planning request')
            self.times['joint_start'] = self.clock()
            self.question, self.current = question(self.words), current

            def receive(slot, value):
                if slot == 0:
                    done(slot, value)
                    return
                require(slot == 2 and value in ('A', 'B') and 'joint_label' not in self.times,
                        'Unexpected speaker lane result')
                self.times.update(joint_label=value, joint_ready=self.clock())

            return self.decoder.run([q, self.question], False, current,
                                    lambda s, v: piece(s, v) if s == 0 else None, receive, cost)
        require(current is self.current, 'Cannot transfer a judgment to another revision')
        if q.slot == 2:
            require(q == self.question and 'joint_label' in self.times and
                    'collected' not in self.times, 'Stale or repeated attribution request')
            if not current():
                raise InterruptedError
            self.times['collected'] = self.clock()
            done(2, self.times['joint_label'])
            return {2: self.times['joint_label']}
        require(q.slot in (1, 4), 'Unexpected source lane')
        return self.decoder.run(requests, False, current, piece, done, cost)


class Coissue(Policy):
    """A previous timely tool can schedule work. It cannot grant an operation."""
    def __init__(self, backend):
        super().__init__('coissue', backend, attribution=True)
        self.witness = None

    def prime(self):
        self.witness = None
        super().prime()

    def attempt(self, text, clock, onset, deadline=None, *, fixed=False):
        # Always exercise both lanes in fixed and cost-only controls. Scheduled
        # seals keep the serial policy. Never consult a future phrase or label.
        joint = fixed or (deadline is None and onset == 0) or (
            deadline is not None and self.witness is not None and
            self.witness[1] == onset and handoff.windows.extends(self.witness[0], text))
        self.witness = None
        base = self.backend
        if joint:
            self.backend = SameAttempt(base, text, clock)
        try:
            row = super().attempt(text, clock, onset, deadline, fixed=fixed)
            row['coissued'] = joint
            if joint:
                row.update(self.backend.times)
        finally:
            self.backend = base
        if (deadline is not None and row['fresh'] and row['op'] in LIVE
                and row.get('joint_label', row.get('attribution')) != 'B'):
            self.witness = text, deadline
        return row


def measure(policy, episodes, baseline=None):
    tests = probes(policy, 8 if episodes else 2)
    runs = [(case, replay(policy, case)) for case in episodes]
    compare(policy.mode, tests, runs, baseline or (tests, runs), True)
    for case in episodes:
        uninterrupted(policy, case)
    return tests, runs


def live(smoke):
    from bridge import ATTRIBUTION_PROBES, attribution_setup
    from compare import check_policy
    from desk_engine import Engine
    from monitor import observe
    from native import open_native

    start = now()
    emit(group='abi', **verify(weights=True))
    episodes = [] if smoke else list(handoff.episodes(CASES))
    with Engine('vulkan', 'e4') as server:
        head, tail = server._head, server._tail
        sample = head + api.PRIME + 'Speech: "Синтетическая запись"' + tail + '["'
        ids = server._post('POST', '/tokenize', dict(content=sample, add_special=True,
                                                     parse_special=True))['tokens']
        emit(group='server', tokens=len(ids))
        with observe(server.proc.pid, server.port, emit=emit):
            bias, expected = attribution_setup(server, api)
            require(expected == [False, True], 'Unexpected server attribution preflight')
            baseline = measure(Policy('http', server, attribution=True), episodes)
    require(server.proc is None or server.proc.poll() is not None, 'Server did not exit')
    with open_native(True) as native:
        require(native.tokens(sample) == ids and native.placement.get('layers') == [43, 43]
                and native.placement.get('sequences') == 5, 'Native runtime mismatch')
        with observe(os.getpid(), emit=emit):
            native.configure_bias(*bias)
            direct = check_policy(native, head, tail, ATTRIBUTION_PROBES, expected)
            trial = Coissue(Decoder(native, head, tail))
            trial.prime()
            both = [trial.attempt(words, now, 0)['joint_label'] == 'B' for words in ATTRIBUTION_PROBES]
            require(both == expected, 'Joint attribution preflight disagrees')
            emit(group='direct', singleton=True, attribution_bias=bias[0], preflight_server=expected,
                 preflight_direct=direct, preflight_joint=both, **native.placement)
            control = Policy('serial', Decoder(native, head, tail), attribution=True)
            control.backend.first = None  # Neither direct mode tracks speculative tokens.
            measure(control, episodes, baseline)
            measure(trial, episodes, baseline)
    emit(group='done', elapsed_ms=round(now()-start),
         singleton_accepted=native.accepted, singleton_fallback=native.fallback)


def launch(smoke):
    from desk_engine import _environment
    from next_child import keep_child_local

    env = _environment('')
    env.pop('LLAMA_API_KEY')
    command = [sys.executable, '-I', '-B', '-X', 'utf8', str(Path(__file__).resolve()),
               '--live', '--child'] + (['--smoke'] if smoke else [])
    job = None
    proc = subprocess.Popen(command, cwd=HERE, env=env, stdin=subprocess.PIPE,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        job = keep_child_local(proc)
        proc.stdin.write(b'GO')
        proc.stdin.close()
        status = proc.wait(timeout=180 if smoke else 900)
        require(status == 0, f'Benchmark worker failed, status {status:#x}')
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if job:
            job.Close()


def opportunity(row):
    """Optimistic first-tool clock, independent of actual post-plan collection."""
    if ('joint_ready' in row and row.get('op') in LIVE and 'checked' in row
            and row['joint_label'] == 'A'):
        return max(row['checked'], row['joint_ready'])
    return row.get('after_veto')


def verify_event(mode, row, expected):
    from audit import check_event
    check_event(row)
    assert row.get('coissued', False) == expected
    cost = Counter(row['cost'])
    assert not cost['proposed'] and not cost['accepted']
    if mode != 'http' and cost['batches']:
        assert cost['first_width'] == 1 + int(expected)
        assert 0 < cost['first_batch_us'] <= cost['process_us']
    if expected:
        assert row['started'] <= row['joint_start']
        if 'joint_ready' in row:
            assert row['joint_label'] in ('A', 'B')
            assert row['joint_start'] <= row['joint_ready']
            if 'plan_done' in row:
                assert row['joint_ready'] <= row['plan_done']
        if 'attribution' in row:
            assert row['attribution'] == row['joint_label']
            assert row['checking'] <= row['collected'] <= row['attributed']
    else:
        assert not any(k in row for k in ('joint_start', 'joint_label', 'joint_ready', 'collected'))
    if 'attribution' in row:
        assert row['plan_done'] <= row['checking'] <= row['attributed']
    if row['sealed'] and (row['op'] in LIVE or 'catalog' in row):
        assert row['attribution'] in ('A', 'B')
    if row.get('op') in LIVE and row.get('attribution') == 'A' and 'checked' in row:
        assert row['after_veto'] == max(row['checked'], row['attributed'])
    else:
        assert 'after_veto' not in row


def audit_log(path, smoke):
    from audit import audit
    raw = path.read_bytes()
    print(path, sha256(raw).hexdigest())
    lines = raw.splitlines()
    rows = [json.loads(line) for line in lines]
    audit(b'\n'.join(line for line, r in zip(lines, rows) if r['group'] != 'uninterrupted'),
          smoke, modes=MODES)
    direct, = [r for r in rows if r['group'] == 'direct']
    assert direct['singleton'] and direct['sequences'] == 5 and direct['attribution_bias'] == 4.596
    assert direct['preflight_direct'] == direct['preflight_server'] == direct['preflight_joint'] == [False, True]
    episodes = [] if smoke else list(handoff.episodes(CASES))
    matched, live = {}, {}
    for mode in MODES:
        selected = [r for r in rows if r.get('mode') == mode]
        matched[mode], live[mode] = {}, {}
        for r in selected:
            if r['group'] == 'probe':
                verify_event(mode, r, mode == 'coissue')
                matched[mode]['probe', r['id']] = r
        timed = [r for r in selected if r['group'] == 'episode']
        paired = [r for r in selected if r['group'] == 'uninterrupted']
        for case, summary, full in zip(episodes, timed, paired, strict=True):
            assert full['case'] == case.key and len(full['events']) == len(case.live)+1
            for i, r in enumerate(full['events']):
                assert r['index'] == i and r['onset'] == 0 and r['sealed']
                verify_event(mode, r, mode == 'coissue')
                matched[mode][case.key, i] = r
            events = summary['events']
            last = None
            for r in events:
                joint = (mode == 'coissue' and not r['sealed'] and last is not None and
                         last['deadline'] == r['onset'] and last['fresh'] and last['op'] in LIVE
                         and last.get('joint_label', last.get('attribution')) != 'B'
                         and handoff.windows.extends(case.live[last['index']][1], case.live[r['index']][1]))
                verify_event(mode, r, joint)
                last = r
                if not r['sealed']:
                    live[mode][case.key, r['index']] = r
            matched[mode][case.key, 'seal'] = events[-1]
            actual = after_veto(case, events)
            assert (actual['paired'], actual['spare_100']) == (
                summary['after_veto_pairs'], summary['after_veto_spare_100'])
            upper = after_veto(case, [dict(r, after_veto=opportunity(r) or float('inf'))
                                      for r in events])
            print(mode, case.key, 'withdrawn', case.revoked, 'joint requested / submitted / scored',
                  sum(r.get('coissued', False) for r in events),
                  sum(r['cost'].get('first_width') == 2 for r in events),
                  sum('joint_ready' in r for r in events), 'raw', summary['paired'],
                  'collected / spare 100', actual['paired'], actual['spare_100'],
                  'earliest / spare 100', upper['paired'], upper['spare_100'])
    ok = True
    for a, b in zip(MODES, MODES[1:]):
        assert matched[a].keys() == matched[b].keys()
        for field in ('plan', 'here', 'catalog', 'attribution'):
            changed = [k for k, r in matched[a].items() if r.get(field) != matched[b][k].get(field)]
            ok &= not changed
            print(a, b, field, 'differences on probes, seals and untimed controls', changed)
        overlap = live[a].keys() & live[b].keys()
        for field in ('op', 'here', 'attribution'):
            def observed(r):
                if field == 'op' and not r['fresh']:
                    return None
                return r.get('joint_label', r.get(field)) if field == 'attribution' else r.get(field)
            comparable = [k for k in overlap if observed(live[a][k]) and observed(live[b][k])]
            differences = [k for k in comparable if observed(live[a][k]) != observed(live[b][k])]
            ok &= not differences
            print(a, b, field, 'jointly observed live', len(comparable), 'differences', sorted(differences))
        controls = [(r, matched[b][k]) for k, r in matched[a].items()
                    if k[0] != 'probe' and k[1] != 'seal']
        print(b, 'minus', a, 'paired elapsed deltas, ms',
              {f: stats(y[f]-x[f] for x, y in controls)
               for f in ('tool', 'plan_done', 'complete')},
              'earliest opportunity for common veto-cleared types',
              stats(opportunity(y)-opportunity(x) for x, y in controls
                    if x['op'] == y['op'] and opportunity(x) and opportunity(y)))
    return ok


def checks():
    from checks import Table
    sim = Table()
    decoder = Decoder(sim, '^', '$')
    policy = Coissue(decoder)
    policy.prime()
    sim.script = {0: 'SelectTab"]', 2: 'A'}

    def attempt(text, span=1000):
        return policy.attempt(text, lambda: sim.t, sim.t, sim.t+span)

    def advance(r):
        sim.t = r['deadline']

    first = attempt('один')
    verify_event('coissue', first, False)
    advance(first)
    # The first batch finishes before expiry, the plan tail does not.
    second = attempt('один два', 170)
    verify_event('coissue', second, True)
    assert second['fresh'] and 'canceled' in second and 'collected' not in second
    assert opportunity(second) < second['deadline']
    assert all(sim.cache[s] == decoder.prompts[s] for s in (0, 2))
    sim.script[2] = 'B'
    third = attempt('другая речь')
    verify_event('coissue', third, False)
    assert third['attribution'] == 'B' and opportunity(third) is None
    advance(third)
    sim.script[2] = 'A'
    fourth = attempt('другая речь растёт')
    verify_event('coissue', fourth, False)
    advance(fourth)
    fifth = attempt('другая речь растёт снова')
    verify_event('coissue', fifth, True)
    assert fifth['joint_ready'] < fifth['plan_done'] <= fifth['collected']
    assert fifth['cost']['batches'] == fourth['cost']['batches']-1
    advance(fifth)
    sixth = attempt('другая речь растёт снова здесь', 5)
    verify_event('coissue', sixth, True)
    assert 'joint_ready' not in sixth and opportunity(sixth) is None
    policy.prime()
    sim.script = {0: 'ScrollDown"]', 2: 'A', 4: 'OTHER'}
    row = policy.attempt('два', lambda: sim.t, 0)
    verify_event('coissue', row, True)
    assert row['here'] == 'OTHER' and opportunity(row) is None
    print('Inert scheduling and cancellation checks passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check', action='store_true')
    action.add_argument('--live', action='store_true')
    action.add_argument('--audit', type=Path)
    parser.add_argument('--smoke', action='store_true')
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    require(__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode,
            'Use -I -B -X utf8 without optimization')
    if args.check:
        checks()
    elif args.audit:
        raise SystemExit(0 if audit_log(args.audit, args.smoke) else 2)
    elif args.child:
        require(sys.stdin.buffer.read(2) == b'GO', 'Missing owner')
        live(args.smoke)
    else:
        launch(args.smoke)
