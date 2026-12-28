"""Historical clocks and synthetic labels only. No UI, audio, input or permission path."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from time import sleep
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'src')]
from abi import require, verify
from coissue import Coissue, Decoder, LIVE, api, emit, now, verify_event
from witness_rules import (BUDGETS, History, MODES, ORDER, cases, eligible, exposure,
                           fingerprint, judge, optimistic, titles, windows)


def detached():
    forbidden = {'desk_actions', 'desk_access', 'desk_session', 'desk_keys', 'desk_windows',
                 'next_audio', 'next_uia', 'sounddevice', 'win32gui'}
    require(not forbidden.intersection(sys.modules), 'Desktop dependency in model-only replay')


def ranker():
    """CPU judgment on each update, independent of the planner and scoring labels."""
    from next_relevance import Encoder, Retrieval
    from desk_speaker import indirect
    # TabIndex and Agreement use no executor. Keep the unrelated prompt
    # dependencies out of this process, even on the live model path.
    stub = SimpleNamespace(comparable=titles.comparable, tab_rows=None, catalog=None, TAB_KIND=None)
    with patch.dict(sys.modules, desk_ground=stub):
        from desk_match import Agreement, TabIndex
    encoder = Retrieval()
    encoder.comparison = Encoder()
    detached()

    def prepare(names, active):
        tabs = tuple(SimpleNamespace(uid=(i,), name=name, selected=i == active, complete_name=True)
                     for i, name in enumerate(names))
        frame = SimpleNamespace(tabs=tabs, private=False, incomplete=False)
        index = TabIndex.create(frame, encoder, lambda: True)
        require(index is not None, 'Invalid tab catalog')
        chain = Agreement()

        def rank(words, current, reset):
            nonlocal chain
            if reset:
                chain = Agreement()
            if indirect(encoder, words):
                return 'indirect', None
            if not current() or not eligible(words):
                return 'blocked', None
            tab = index.rank([words], current, chain).get(words)
            if not tab or titles.competing_title(words, tabs, tab):
                return 'unmatched', None
            return 'matched', tab.uid[0]
        return rank
    return prepare


def wait(clock, onset):
    while (delay := onset-clock()) > 0:
        sleep(delay/1000)


def observation(rank, words, onset, expiry, clock, reset):
    wait(clock, onset)
    t = clock()
    if t >= expiry:
        return dict(start=t, finish=t, state='expired', target=None)
    state, target = rank(words, lambda: clock() < expiry, reset)
    finish = clock()
    if finish >= expiry:
        state, target = 'expired', None
    return dict(start=t, finish=finish, state=state, target=target)


def attempt(policy, index, text, clock, onset, deadline):
    # Capture the other tools arriving on the same live revision too.
    progress = []
    original = api.plan

    def trace(*args, **kwargs):
        receive = kwargs['progress']

        def record(orders):
            receive(orders)
            progress.append([clock(), [o.op for o in orders]])
        return original(*args, **dict(kwargs, progress=record))

    with patch.object(api, 'plan', trace):
        event = policy.attempt(text, clock, onset, deadline)
    return dict(event, progress=progress, index=index)


def replay(policy, mode, prepare, names, active, live, ends, seal, final):
    """No case ID, wanted tool, answer, annotation or correction boundary enters here."""
    policy.prime()
    rank = prepare(names, active)
    history, records = History(mode), []
    # The archive does not log HWND/turn/epoch. This fixed scope is an explicit
    # optimistic assumption, never a substitute for real validation in a dry run.
    scope = (0, 0, 'synthetic', names, active)
    with ThreadPoolExecutor(max_workers=1) as cpu:
        cpu.submit(lambda: None).result()
        start = now()-live[0][0]
        clock = lambda: now()-start

        def observe(i):
            onset, words = live[i]
            reset = (not i or work[i-1].result()['target'] is None
                     or not words.startswith(live[i-1][1]))
            return observation(rank, words, onset, ends[i], clock, reset)

        work = []
        for i in range(len(live)):
            work.append(cpu.submit(observe, i))
        for i, (onset, words) in enumerate(live):
            cpu_result = work[i].result()
            target = cpu_result['target']
            prior = history.publication(i, words, target, scope)
            event = None
            if mode != 'coissue':
                # Only change the trigger. Keep the existing decoder, bias,
                # request identity, cancellation, serial checks and seals.
                policy.witness = None if prior is None else (live[prior][1], onset)
            if cpu_result['state'] not in ('expired', 'indirect') and clock() < ends[i]:
                event = attempt(policy, i, words, clock, onset, ends[i])
            else:
                policy.witness = None
            records.append(dict(cpu=cpu_result, prior=prior, event=event))
            history.result(words, target, scope, event)
    policy.witness = None
    wait(clock, seal)
    closed = attempt(policy, len(live), final, clock, seal, None)
    return dict(records=records, seal=closed)


def live_run(smoke):
    from bridge import ATTRIBUTION_PROBES, attribution_setup
    from compare import check_policy
    from desk_engine import Engine
    from monitor import observe
    from native import open_native

    start = now()
    detached()
    emit(group='abi', **verify(weights=True))
    episodes = list(cases())
    with Engine('vulkan', 'e4') as server:
        head, tail = server._head, server._tail
        sample = head + api.PRIME + 'Speech: "Синтетическая запись"' + tail + '["'
        ids = server._post('POST', '/tokenize', dict(content=sample, add_special=True,
                                                     parse_special=True))['tokens']
        with observe(server.proc.pid, server.port, emit=emit):
            bias, expected = attribution_setup(server, api)
            require(expected == [False, True] and bias[0] == 4.596, 'Unexpected HTTP preflight')
            # Also compare a fixed browser plan in both transports.
            proposal = api.plan(server, ATTRIBUTION_PROBES[0], context=api.BROWSER, location='none')
            reference = [op.op for op in proposal]
    require(server.proc is None or server.proc.poll() is not None, 'Template server did not exit')
    prepare = ranker()
    with open_native(True) as native:
        require(native.tokens(sample) == ids and native.placement.get('layers') == [43, 43]
                and native.placement.get('sequences') == 5, 'Native runtime mismatch')
        with observe(os.getpid(), emit=emit):
            native.configure_bias(*bias)
            direct = check_policy(native, head, tail, ATTRIBUTION_PROBES, expected)
            policy = Coissue(Decoder(native, head, tail))
            policy.prime()
            joint = [policy.attempt(text, now, 0) for text in ATTRIBUTION_PROBES]
            require([r['joint_label'] == 'B' for r in joint] == expected
                    and joint[0]['plan'] == reference, 'Joint preflight mismatch')
            emit(group='direct', tokens=len(ids), bias=bias[0], server=expected,
                 serial=direct, joint=[r['joint_label'] for r in joint],
                 plan=reference, **native.placement)
            for block, mode in enumerate(MODES if smoke else ORDER):
                for case in episodes[:1] if smoke else episodes:
                    record = replay(policy, mode, prepare, case.names, case.active, case.live,
                                    case.ends, case.seal, case.final)
                    detached()
                    emit(group='replay', block=block, mode=mode, key=case.key,
                         digest=fingerprint(case), **record)
    detached()
    emit(group='done', elapsed_ms=now()-start)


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
        require(proc.wait(timeout=240 if smoke else 900) == 0, 'Worker failed')
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if job:
            job.Close()


def audit_episode(row, case):
    mode = row['mode']
    history = History(mode)
    assert row['digest'] == fingerprint(case)
    prev, opportunities, differences = None, [], []
    cpu_end = gpu_end = 0.
    for i, ((onset, words), r) in enumerate(zip(case.live, row['records'], strict=True)):
        end = case.ends[i]
        cpu, event = r['cpu'], r['event']
        target = cpu['target']
        assert onset <= cpu['start'] <= cpu['finish'] and cpu['start'] >= cpu_end
        cpu_end = cpu['finish']
        assert (cpu_end >= end) == (cpu['state'] == 'expired')
        assert (target is not None) == (cpu['state'] == 'matched')
        assert target is None or (0 <= target < len(case.names) and target != case.active and eligible(words))
        prior = history.publication(i, words, target, (case.key,))
        assert prior == r['prior']
        if event is not None:
            assert cpu['state'] not in ('expired', 'indirect') and not event['sealed']
            expected = prior is not None
            if mode == 'coissue':
                expected = bool(prev and prev['fresh'] and prev['op'] in LIVE
                                and prev.get('joint_label', prev.get('attribution')) != 'B'
                                and windows.extends(case.live[i-1][1], words))
            verify_event('coissue', event, expected)
            assert event['index'] == i and (event['onset'], event['deadline']) == (onset, end)
            assert event['started'] >= max(cpu_end, gpu_end)
            gpu_end = event.get('complete', event.get('canceled'))
            for key in ('op', 'plan', 'here', 'attribution', 'joint_label'):
                if key in event and event[key] != case.both[i].get(key):
                    differences.append((i, key))
            if 'tool' in event:
                assert event['progress'][0][1][0] == event['op']
                assert event['tool'] <= event['progress'][0][0] <= gpu_end
            current = exposure(prior, target, event, api.TRAVEL)
            if current:
                current['class'] = judge(case, current)
                if case.correction is not None:
                    current['from_correction'] = current['at']-case.correction
                opportunities.append(current)
        history.result(words, target, (case.key,), event)
        prev = event
    sealed = row['seal']
    verify_event('coissue', sealed, False)
    assert sealed['sealed'] and sealed['index'] == len(case.live)
    assert sealed['onset'] == case.seal and sealed['started'] >= max(cpu_end, gpu_end)
    if sealed['plan'] != case.both[-1]['plan']:
        differences.append(('seal', 'plan'))
    return opportunities, differences


def audit(path, smoke):
    raw = path.read_bytes()
    print('SHA256', sha256(raw).hexdigest())
    records = [json.loads(v) for v in raw.splitlines()]
    meta = [r for r in records if r['group'] != 'replay']
    assert [r['group'] for r in meta] == ['abi', 'placement', 'direct', 'placement', 'done']
    assert meta[0]['weights'] and meta[-1]['elapsed_ms'] > 0
    for r, backend in zip(meta[1::2], ('http', 'dll'), strict=True):
        assert r['runtime'] == backend and r['samples'] and r['peak_engine_pct'] > 0
        assert not r['errors'] and not r['unexpected_tcp'] and not r['pdh_errors']
    native = meta[2]
    assert native['tokens'] == 296 and native['bias'] == 4.596 and native['layers'] == [43, 43]
    assert native['sequences'] == 5 and native['vulkan_model_mib'] > 0
    assert native['server'] == native['serial'] == [False, True] and native['joint'] == ['A', 'B']
    order = MODES if smoke else ORDER
    episodes = list(cases())
    expected = [(i, mode, c) for i, mode in enumerate(order) for c in (episodes[:1] if smoke else episodes)]
    totals = {m: [] for m in MODES}
    for (i, mode, case), r in zip(expected, (v for v in records if v['group'] == 'replay'), strict=True):
        assert (r['block'], r['mode'], r['key']) == (i, mode, case.key)
        chances, diff = audit_episode(r, case)
        totals[mode].extend(chances)
        events = [v['event'] for v in r['records'] if v['event']]
        print(i, mode, case.key, 'ranked/total', sum(v['cpu']['target'] is not None
              for v in r['records']), len(r['records']), 'admitted', len(events),
              'joint', [v['index'] for v in events if v['coissued']],
              'witness', [(v['prior'], k) for k, v in enumerate(r['records']) if v['prior'] is not None],
              'differences against historical controls', diff, 'opportunities', chances)
    for mode, chances in totals.items():
        print(mode, 'correct by budget', [sum(r['class'] == 'correct' and r['remaining'] > b
              for r in chances) for b in BUDGETS], 'other', sum(r['class'] != 'correct' for r in chances))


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
        from witness_checks import check
        check()
        detached()
        print('Optimistic fixed-cost budgets', BUDGETS)
        for case in cases():
            print(case.key, optimistic(case))
    elif args.audit:
        audit(args.audit, args.smoke)
    elif args.child:
        require(sys.stdin.buffer.read(2) == b'GO', 'Missing owner')
        live_run(args.smoke)
    else:
        launch(args.smoke)
