"""Development-only A/B/C comparison on the immutable continuous PCM exercise."""
import argparse
import ast
from contextlib import contextmanager, ExitStack
from difflib import unified_diff
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import textwrap
from time import time_ns
from types import MethodType, SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / '.local/independent'
SESSION = ROOT / 'src/desk_session.py'
BASE = '097078f04394a1da6f26ed20a9e2b2c58e4a4f9e'
PIN = 'e58b04eb1fe4d5395d38fe55264c364dcf31223f7d2858ec79fcb3effa00158a'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def method(text):
    cls, = (n for n in ast.parse(text).body if isinstance(n, ast.ClassDef) and n.name == 'Session')
    node, = (n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == '_infer')
    check(not node.decorator_list and not node.args.defaults, 'Unexpected scheduler definition')
    return ''.join(text.splitlines(True)[node.lineno-1:node.end_lineno])


def sources():
    raw = subprocess.check_output(
        ['git', '--no-replace-objects', 'cat-file', 'blob', BASE+':src/desk_session.py'],
        cwd=ROOT, timeout=10)
    check(sha256(raw).hexdigest() == PIN, 'Original session source changed')
    baseline = method(raw.decode('utf8'))
    # B drops a newly admitted live request, but never changes the current()
    # callback of a plan already underway. Check again after the CPU veto.
    gate = '            if (self.done.is_set() or self._behind() or not self.scene or not speech.words'
    seen = '            seen = key'
    call = '                    commands = plan(engine, speech.words, history, useful, publish,'
    check(baseline.count(gate) == baseline.count(seen) == baseline.count(call) == 1,
          'Unexpected admission points')
    blocked = baseline.replace(gate, '''            if not speech.sealed and self.released.is_set():
                previous = None
                if not (self.draft and self.draft.complete and self.draft.source.key == key):
                    seen = None
                continue
'''+gate).replace(seen, '''            elif (speech.sealed and self.released.is_set() and previous
                    and speech.revision != previous.source.revision+1):
                previous = None
'''+seen).replace(call, '''                    if not speech.sealed and self.released.is_set():
                        previous = seen = None
                        continue
'''+call)
    current = method(SESSION.read_text(encoding='utf8'))
    variants = dict(A=baseline, B=blocked, C=current)
    for arm, text in variants.items():
        compile(textwrap.dedent(text), f'<retire-{arm}>', 'exec')
    return variants


def identity(variants):
    return dict(base=BASE, blob_sha256=PIN, session=digest(SESSION), driver=digest(Path(__file__)),
                tab_pcm=digest(ROOT/'bench/revision/tab_pcm.py'),
                methods={name: sha256(text.encode()).hexdigest() for name, text in variants.items()})


def scheduler(text, module):
    # Compile ONLY the verified function body. Keep production Speech, Order,
    # agreement, plan, exceptions and helper identities. No imports from Git.
    namespace = vars(module).copy()
    code = compile(textwrap.dedent(text), '<retire-pinned-infer>', 'exec')
    exec(code, namespace)
    return namespace['_infer']


def observe_edges(stack, session, record, row):
    """Bracket Event.set on the same monotonic clock as independent observations."""
    for name in ('released', 'flushed'):
        event = getattr(session, name)
        original = event.set

        def edge(name=name, event=event, original=original):
            if event.is_set():
                return original()
            normal = name != 'released' or session._stop_time is not None
            start = record.now()
            original()
            row.setdefault(name, [start, record.now(), normal])

        stack.enter_context(patch.object(event, 'set', edge))


def observe_reader(stack, engine, record, row):
    """Distinguish queued planner calls from entry into the one native reader."""
    original = engine._receive

    def trace(body, epoch, replies, abandon):
        if body.get('id_slot') != 0 or not body.get('n_predict'):
            return original(body, epoch, replies, abandon)
        call = dict(start=record.now())
        row['readers'].append(call)

        def send(value):
            if type(value) is dict:
                # Never store a prompt, token, body or completion.
                call['usage'] = {k: value[k] for k in ('cache_n', 'prompt_n', 'predicted_n')
                                 if type(value.get(k)) is int}
            replies.put(value)
        try:
            return original(body, epoch, SimpleNamespace(put=send), abandon)
        finally:
            call['end'] = record.now()

    stack.enter_context(patch.object(engine, '_receive', trace))


def live(arm, variants):
    check(os.name == 'nt' and Path(sys.executable).resolve() == ROOT/'.local/py/python.exe'
          and all(Path(p).resolve().is_relative_to(ROOT) for p in sys.path),
          'Use only the private development interpreter')
    check(len(set(variants.values())) == 3, 'Need three distinct schedulers')
    sys.path.insert(0, str(ROOT/'bench/revision'))
    import tab_pcm as bench
    check(Path(bench.__file__).resolve() == ROOT/'bench/revision/tab_pcm.py'
          and Path(bench.speech.__file__).resolve() == ROOT/'bench/continuous/check.py'
          and Path(bench.controller.__file__).resolve() == ROOT/'bench/acceptance/controller.py'
          and Path(bench.desk_session.__file__).resolve() == SESSION, 'Unexpected module origin')
    before = identity(variants)
    controller = bench.controller
    fixture, run = controller.fixture, controller.Direct.run
    begin = bench.Session.begin
    infer = scheduler(variants[arm], bench.desk_session) if arm != 'C' else None
    records = []
    owned = None

    @contextmanager
    def browser(kind, seed):
        nonlocal owned
        check(owned is None and kind == 'b' and seed == 260158+len(records), 'Wrong fixture')
        with fixture(kind, seed) as fresh:
            owned = fresh
            try:
                yield fresh
            finally:
                owned = None

    def measure(subject, record, memory):
        target = record.target
        check(type(record) is controller.Record and target is owned and target.kind == 'b'
              and target.job and target.focused() and memory is None
              and record.case.key == bench.speech.TASKS[len(records)].key,
              'No isolated PCM fixture')
        row = dict(key=record.case.key, pcm=sha256(record.audio[0]).hexdigest(),
                   backend=subject.engine.backend, readers=[])
        records.append(row)
        started = False

        def instrument(session):
            nonlocal started
            check(not started and not session.mic and session.worker is subject.worker
                  and session.report == record.report and subject.record is record
                  and (session.window.hwnd, session.window.pid) == (target.hwnd, target.pid)
                  and target.focused(), 'Not the synthetic session')
            started = True
            observe_edges(scoped, session, record, row)
            if infer is not None:
                scoped.enter_context(patch.object(session, '_infer', MethodType(infer, session)))
            return begin(session)

        # Direct.run binds the foreground, starts PCM, joins the session and
        # erases the worker. All existing execution guards remain in force.
        with ExitStack() as scoped:
            scoped.enter_context(patch.object(bench.Session, 'begin', instrument))
            observe_reader(scoped, subject.engine, record, row)
            outcome = run(subject, record, memory)
            check(started, 'No synthetic session')
            return outcome

    # Reserve both standard journal names in advance; no directory scans or
    # guessing which receipt belongs to this invocation.
    DATA.mkdir(parents=True, exist_ok=True)
    stamp = time_ns()
    files = [DATA/f'{name}-{stamp}.jsonl' for name in ('continuous', 'overlap')]
    result = DATA/f'retire-{stamp}.json'
    for path in files:
        path.touch(exist_ok=False)
    with (patch.object(bench, 'time_ns', lambda: stamp),
          patch.object(bench.speech, 'time', SimpleNamespace(time_ns=lambda: stamp)),
          patch.object(controller, 'fixture', browser),
          patch.object(controller.Direct, 'run', measure)):
        ok = bench.replay(ROOT)
    check(before == identity(sources()), 'Code changed during replay')
    check(len(records) == len(bench.speech.TASKS) == 10 and all(p.stat().st_size for p in files),
          'Unexpected trial size')
    with result.open('x', encoding='utf8') as out:
        json.dump(dict(arm=arm, source=before, files={p.name:digest(p) for p in files},
                       rows=records, passed=ok), out, indent=2)
    print('Receipt', result, digest(result), flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    check(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.optimize == 0,
          'Run with -I -B and assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--live', choices='ABC')
    mode.add_argument('--sources', action='store_true')
    args = parser.parse_args()
    variants = sources()
    if args.sources:
        print(json.dumps(identity(variants), indent=2))
        for arm in 'BC':
            print(''.join(unified_diff(variants['A'].splitlines(True), variants[arm].splitlines(True),
                                       fromfile='A', tofile=arm)))
    else:
        raise SystemExit(live(args.live, variants))
