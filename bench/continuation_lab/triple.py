"""Reproduce the b74 serial, two-lane and three-lane comparison with no actuator."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from width import (BIAS, CONTROL, HEAD, PACED, PROBES, PUBLIC, ROOT, TAIL, Decoder, Margins,
                   detached, measure, now, paced, require, rules, sources, template_check)
from abi import verify
from study import emit


def schedule(modes):
    for block in (0, 1):
        for mode in modes if block == 0 else reversed(modes):
            yield block, mode


def compare(decoder, cases, smoke, output=emit):
    for mode in CONTROL:
        decoder.reset(PUBLIC)
        probes = [measure(decoder, words, mode, now) for words in PROBES]
        output(group='probe', mode=mode, events=probes)
    if smoke:
        return
    c = cases['b74']
    for block, mode in schedule(CONTROL):
        decoder.reset(PUBLIC)
        events = [measure(decoder, words, mode, now) for _, words in c.live]
        events.append(measure(decoder, c.final, mode, now))
        output(group='control', block=block, mode=mode, events=events)
    for block, mode in schedule(PACED):
        for key in ('b74', 'b77'):
            rows = paced(decoder, cases[key], block, mode)
            output(group='paced', key=key, block=block, mode=mode, rows=rows)


def child(smoke):
    import pywin32_bootstrap
    import win32api
    import win32event
    from monitor import observe
    from native import open_native

    owner = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        require(win32api.GetLastError() != 183, 'Another input owner')
        started = now()
        cases = sources()
        emit(group='abi', smoke=smoke, **verify(weights=True))
        with open_native(True) as base:
            require(base.placement.get('layers') == [43, 43] and base.placement.get('sequences') == 5,
                    'Incomplete offload or wrong sequence count')
            with observe(os.getpid(), emit=emit):
                backend = Margins(base)
                ids = template_check(backend, cases['b74'].live[0][1])
                emit(group='direct', tokens=len(ids), bias=BIAS, binary_ids=backend.ids,
                     sample=sha256(json.dumps(ids).encode()).hexdigest(),
                     clocks={k: rules.fingerprint(v) for k, v in cases.items()}, **base.placement)
                compare(Decoder(backend, HEAD, TAIL), cases, smoke)
                detached()
        emit(group='done', elapsed_ms=now()-started, accepted=base.accepted, fallback=base.fallback)
    finally:
        owner.Close()


def launch(smoke):
    from desk_engine import _environment
    from next_child import keep_child_local

    env = _environment('')
    env.pop('LLAMA_API_KEY')
    args = [sys.executable, '-I', '-B', '-X', 'utf8', str(Path(__file__).resolve()),
            '--live', '--child'] + (['--smoke'] if smoke else [])
    job = None
    proc = subprocess.Popen(args, cwd=HERE, env=env, stdin=subprocess.PIPE,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        job = keep_child_local(proc)
        proc.stdin.write(b'GO')
        proc.stdin.close()
        status = proc.wait(timeout=240 if smoke else 900)
        require(status == 0, f'Native worker failed {status:#x}')
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if job:
            job.Close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true')
    group.add_argument('--live', action='store_true')
    group.add_argument('--audit', type=Path)
    parser.add_argument('--smoke', action='store_true')
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    require(__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode,
            'Use -I -B -X utf8 without optimization')
    require(Path(sys.executable).resolve() == (ROOT/'.local/py/python.exe').resolve(),
            'Use the local development Python')
    if args.check:
        from review import check
        print('Pinned binaries', verify(weights=False))
        check()
        detached()
    elif args.audit:
        from review import audit
        raise SystemExit(0 if audit(args.audit, args.smoke) else 2)
    elif args.child:
        require(sys.stdin.buffer.read(2) == b'GO', 'Missing lifetime owner')
        child(args.smoke)
    else:
        launch(args.smoke)


if __name__ == '__main__':
    main()
