r"""Independent offline E4B scheduling experiment. Run -I -B -X utf8. See README.md."""
import argparse
from collections import Counter
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'src')]

from abi import verify, require
from decode import Decoder, Request
from monitor import observe
from study import api, handoff, Policy, compare, emit, now, probes, replay, uninterrupted


def measure(mode, backend, args, episodes, baseline=None):
    policy = Policy(mode, backend, attribution='one' in args.modes and hasattr(api, 'attribution_conflict'))
    fixed = probes(policy, 2 if args.smoke else 8)
    timelines = [(e, replay(policy, e)) for e in episodes]
    results = fixed, timelines
    compare(mode, fixed, timelines, baseline or results, args.details)
    if args.paired:
        for episode in episodes:
            uninterrupted(policy, episode)
    return results


def check_policy(native, head, tail, probes, expected):
    decoder = Decoder(native, head, tail)
    decoder.reset({})

    def ask(prompt, limit, *, slot, grammar, current, attribution):
        q = Request(slot, prompt, grammar, limit, attribution=attribution)
        return decoder.run([q], False, current, lambda *_: None, lambda *_: None, Counter())[slot]

    proxy = SimpleNamespace(ask=ask)
    results = [api.attribution_conflict(proxy, words, lambda: True) for words in probes]
    require(results == expected, 'Native attribution preflight disagrees with HTTP')
    return results


def live(args):
    # All runtime validation and loading happens inside the lifetime job.
    from desk_engine import Engine
    from native import open_native
    from bridge import attribution_setup, ATTRIBUTION_PROBES

    started = now()
    emit(group='abi', **verify(weights=True))
    examples = [] if args.smoke else list(handoff.episodes(args.cases))
    load = now()
    with Engine('vulkan', 'e4') as server:
        head, tail = server._head, server._tail
        sample = head + api.PRIME + 'Speech: "Синтетическая запись"' + tail + '["'
        ids = server._post('POST', '/tokenize', dict(content=sample, add_special=True,
                                                    parse_special=True))['tokens']
        emit(group='server', load_ms=round(now()-load), tokens=len(ids))
        with observe(server.proc.pid, server.port, emit=emit):
            bias, expected = attribution_setup(server, api) if 'one' in args.modes else (None, [])
            baseline = measure('http', server, args, examples)
    require(server.proc is None or server.proc.poll() is not None, 'Server did not exit')
    load = now()
    with open_native(args.singleton) as native:
        load_ms = round(now()-load)
        require(native.tokens(sample) == ids, 'Tokenizer mismatch')
        layers, total = native.placement.get('layers', (0, 0))
        require(layers == total and layers > 0, 'Cannot attest complete layer offload')
        with observe(os.getpid(), emit=emit):
            direct = []
            if bias:
                native.configure_bias(*bias)
                direct = check_policy(native, head, tail, ATTRIBUTION_PROBES, expected)
            emit(group='direct', load_ms=load_ms, singleton=args.singleton,
                 attribution_bias=bias and bias[0], preflight_server=expected,
                 preflight_direct=direct, **native.placement)
            for mode in args.modes:
                measure(mode, Decoder(native, head, tail), args, examples, baseline)
    emit(group='done', elapsed_ms=round(now()-started),
         singleton_accepted=native.accepted, singleton_fallback=native.fallback)


def launch(args):
    from desk_engine import _environment
    from next_child import keep_child_local

    # No unrelated environment settings, plugin paths, network listeners or GPU overrides.
    env = _environment('')
    env.pop('LLAMA_API_KEY')
    command = [sys.executable, '-I', '-B', '-X', 'utf8', str(Path(__file__).resolve()),
               *sys.argv[1:], '--child']
    job = None
    proc = subprocess.Popen(command, cwd=HERE, env=env, stdin=subprocess.PIPE,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        job = keep_child_local(proc)
        proc.stdin.write(b'GO')
        proc.stdin.close()
        status = proc.wait(timeout=180 if args.smoke else 900)
        require(status == 0, f'Benchmark worker failed, status {status:#x}')
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if job:
            job.Close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--live', action='store_true')
    action.add_argument('--check', action='store_true')
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--smoke', action='store_true', help='Only two fixed requests, no replay')
    parser.add_argument('--details', action='store_true')
    parser.add_argument('--singleton', action='store_true', help='Check argmax before full grammar')
    parser.add_argument('--paired', action='store_true',
                        help='Also measure every fixed revision without cancellation')
    parser.add_argument('--modes', nargs='+', choices=('serial', 'one', 'draft', 'fused'),
                        default=('serial', 'draft', 'fused'))
    parser.add_argument('--cases', nargs='+', choices=(*handoff.DEFAULT, 'b97'),
                        default=('b74', 'b77', 'b97'))
    args = parser.parse_args()
    if 'one' in args.modes or args.paired:
        require(sorted(args.modes) == ['one', 'serial'] and args.singleton and args.details,
                'Use --modes serial one --singleton --details for this comparison')
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode,
            'Use -I -B -X utf8')
    if args.check:
        from checks import run_tests
        emit(group='static_abi', **verify())
        run_tests()
    elif args.child:
        require(sys.stdin.buffer.read(2) == b'GO', 'Missing owner')
        live(args)
    else:
        launch(args)


if __name__ == '__main__':
    main()
