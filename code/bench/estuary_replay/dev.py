"""CPU replay of the current development Host, separate from installed evidence."""
import argparse
from functools import wraps
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import traceback
from types import ModuleType
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEV = ROOT/'.local/py/python.exe'
sys.path.insert(0, str(HERE))
try:
    import replay
finally:
    sys.path.pop(0)
from replay import controller, digest, require, write, Timeline


def adapter():
    """Relocate exactly the sealed adapter's app root for the dev interpreter."""
    path = controller.MARINA/'score.py'
    data = path.read_bytes()
    expected = controller.verified_seal(replay.SEAL)['sources'][path.relative_to(ROOT).as_posix()]
    line = b"APP = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'"
    require(sha256(data).hexdigest() == expected and data.count(line) == 1, 'Unknown adapter')
    return compile(data.replace(line, b'APP = ROOT'), str(path), 'exec')


def development_sources():
    paths = [p for p in (ROOT/'src').glob('*.py') if p.stem.startswith('desk_') or p.stem in (
        'focus', 'imperio_desktop', 'raw', 'next_child', 'next_uia', 'next_audio',
        'next_giga', 'next_relevance')]
    require(all(p.resolve().parent == ROOT/'src' for p in paths), 'Outside development sources')
    return {p.name: digest(p) for p in paths}


def check_paths():
    require(Path(sys.executable).resolve() == DEV and sys.flags.isolated
            and sys.dont_write_bytecode, 'Use the development interpreter with -I -B')
    paths = [Path(p).resolve() for p in sys.path]
    require(ROOT/'src' in paths and all(p == ROOT/'src' or p.is_relative_to(ROOT/'.local/py')
            or p == ROOT/'.local/aux' for p in paths), 'Unexpected development search path')


class DevTimeline(Timeline):
    def __init__(self, skip):
        super().__init__()
        self.skip = skip

    def instrument(self, stack, session, cls, kind):
        original = cls.prepare
        speculative = session._prepare.__code__

        @wraps(original)
        def prepare(instance, *args, **kwargs):
            # Only intercept calls made directly by the background prewarmer.
            if sys._getframe(1).f_code is not speculative:
                return original(instance, *args, **kwargs)
            omit = self.skip == kind
            item = self.mark(kind+'_warm', skipped=omit)
            if kind == 'evidence':
                item['before'] = len(instance._rows)
            try:
                if omit:
                    return False if kind == 'engine' else None
                return original(instance, *args, **kwargs)
            except BaseException as exc:
                item['exception'] = type(exc).__name__
                raise
            finally:
                item['end'] = time.perf_counter_ns()
                if kind == 'evidence':
                    item['after'] = len(instance._rows)

        stack.enter_context(patch.object(cls, 'prepare', prepare))

    def attach(self, stack, record):
        from desk_session import Session
        from desk_match import EvidenceIndex
        from desk_engine import Engine
        super().attach(stack, record)
        self.instrument(stack, Session, Engine, 'engine')
        self.instrument(stack, Session, EvidenceIndex, 'evidence')


def subject(output, request, groups, reference):
    check_paths()
    require('score' not in sys.modules and sys.argv[1] == '--child', 'Unexpected adapter')
    score = ModuleType('score')
    score.__file__ = str(controller.MARINA/'score.py')
    sys.modules['score'] = score
    try:
        exec(adapter(), score.__dict__)
        require(score.APP == score.c.app == ROOT and not score.SUBJECT
                and score.c.initial == request['development'] and score.c.verify_imports(),
                'Development module mismatch')
        with patch.object(controller, 'APP', ROOT), patch.object(
                replay, 'Timeline', lambda: DevTimeline(request['skip'])):
            replay.replay(output, request, 'cpu', groups, reference)
    finally:
        del sys.modules['score']


def supervise(request, flags):
    output = Path(tempfile.mkdtemp(dir=replay.LOCAL, prefix='estuary-dev-'))
    print(output, flush=True)
    write(output/'request.json', request)
    cmd = [DEV, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(), '--child', output, *flags]
    keys = [key for group in request['groups'] for key in group]
    child = subprocess.Popen(cmd, cwd=output, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        child.wait(timeout=320+75*len(keys))
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(10)
    require(not any(p.is_dir() for p in output.iterdir()), 'Profile cleanup incomplete')
    if child.returncode:
        if (output/'error.json').is_file():
            print((output/'error.json').read_text('utf8'))
        raise RuntimeError('Development replay failed')
    ledger = output/'diagnostics.jsonl'
    manifest = json.loads((output/'manifest.json').read_bytes())
    rows = [json.loads(data) for data in ledger.read_bytes().splitlines()]
    require(manifest['complete'] and manifest['subject'] == request
            and manifest['actual'] == manifest['requested'] == 'cpu'
            and manifest['count'] == len(keys) and [r['key'] for r in rows] == keys
            and request['development'] == manifest['source'] == development_sources()
            and request['sources'] == manifest['sources'] == replay.sources()
            and manifest['sha256'] == digest(ledger), 'Incomplete development replay')
    print('key actual ok frames faults max_age_ms max_giga_ms max_ipc_ms max_feed_interval_ms'
          ' requested_skip skipped_calls cached_rows')
    events = []
    for row in rows:
        sample = row.get('timing', {}).get('events', [])
        events.extend(sample)
        omitted = [e for e in sample if e.get('skipped')]
        added = sum(e['after']-e['before'] for e in sample if e['op'] == 'evidence_warm')
        require(all(e['op'] == request['skip']+'_warm' for e in omitted), 'Wrong intervention')
        print(*replay.line(row), request['skip'], len(omitted), added)
    write(output/'aggregate.json', dict(skip=request['skip'], bounds_ms=replay.BOUNDS,
          histograms=replay.summarize(events),
          faults=[replay.line(r) for r in rows if r.get('result', {}).get('faults')]))


def main(argv):
    check_paths()
    mode, *flags = argv
    require(mode in ('--check', '--run', '--child'), 'Choose --check or --run')
    parser = argparse.ArgumentParser(description=__doc__)
    if mode == '--child':
        parser.add_argument('output', type=Path)
    parser.add_argument('--backend', choices=('cpu',), default='cpu')
    select = parser.add_mutually_exclusive_group(required=True)
    select.add_argument('--keys', nargs='+')
    select.add_argument('--all', action='store_true')
    skip = parser.add_mutually_exclusive_group()
    skip.add_argument('--skip-engine-prepare', action='store_const', dest='skip', const='engine')
    skip.add_argument('--skip-evidence-prepare', action='store_const', dest='skip', const='evidence')
    args = parser.parse_args(flags)
    reference, groups = replay.schedule(args.keys)
    request = dict(development=development_sources(), interpreter=digest(DEV), backend='cpu',
                   sources=replay.sources(), adapter=digest(Path(__file__)), groups=groups,
                   skip=args.skip or 'none', seal=replay.SEAL)
    if mode == '--check':
        adapter()
        print('Development paths, adapter syntax and sealed schedule verified', request['skip'], groups)
        return
    if mode == '--run':
        return supervise(request, flags)
    output = args.output.resolve(strict=True)
    require(output.parent == replay.LOCAL and re.fullmatch('estuary-dev-[a-z0-9_]+', output.name),
            'Unexpected output path')
    try:
        require(json.loads((output/'request.json').read_bytes()) == request, 'Unexpected request')
        subject(output, request, groups, reference)
    except Exception as exc:
        locations = [(Path(frame.filename).name, frame.lineno)
                     for frame in traceback.extract_tb(exc.__traceback__)]
        write(output/'error.json', [type(exc).__name__, locations])
        raise SystemExit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
