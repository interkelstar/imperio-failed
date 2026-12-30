"""Blind installed-session acceptance on a separate local Qt window."""
from base64 import b64decode, b64encode
from contextlib import ExitStack
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = Path(os.environ['LOCALAPPDATA']) / 'Programs/Imperio'
BENCH = ROOT / 'bench/acceptance'
if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
    raise RuntimeError('Run the embedded interpreter with -I -B')
sys.path[:0] = [str(HERE), str(BENCH)]
from hidden import CASES, layout

if sys.argv[1:] == ['--stimulus']:
    if Path(sys.executable).resolve() != ROOT / '.local/py/python.exe':
        raise RuntimeError('Use the separate development Piper')
    import stimulus
    stimulus.CASES = CASES
    sounds = stimulus.build_audio()
    sounds['q24'] = sounds['q25'] = sounds['q22']
    packed = {key: (b64encode(audio).decode(), first, end)
              for key, (audio, first, end) in sounds.items()}
    sys.stdout.buffer.write(json.dumps(packed).encode())
    raise SystemExit

if Path(sys.executable).resolve() != APP / '.local/py/python.exe':
    raise RuntimeError('Use the installed interpreter')
if any(Path(d).resolve() not in (HERE, BENCH) and not Path(d).resolve().is_relative_to(APP)
       for d in sys.path):
    raise RuntimeError('Outside package')
import controller as c
from repertoire import FILTERS, MOVIES
from report import describe

c.app, c.initial = APP, c.source_files(APP)
if not c.verify_imports():
    raise RuntimeError('No desktop speech head')


def digest():
    return {p.name: sha256(p.read_bytes()).hexdigest() for d in (HERE, BENCH)
            for p in d.glob('*.py')}


def stimuli():
    data = subprocess.check_output([ROOT / '.local/py/python.exe', '-I', '-B', '-X', 'utf8',
                                    Path(__file__).resolve(), '--stimulus'], timeout=100)
    return {key: (b64decode(b, validate=True), a, end) for key, (b, a, end) in json.loads(data).items()}


class Fixture(c.Fixture):
    def __init__(self, path, seed, selected):
        self.kind = 'q'
        self.hwnd = self.proc = self.job = None
        self.original = c.user.GetForegroundWindow()
        self.log = path / 'changes.jsonl'
        command = [sys.executable, '-I', '-B', '-X', 'utf8', HERE / 'repertoire.py',
                   self.log, str(seed), ','.join(selected)]
        self.proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        self.pid = self.proc.pid
        try:
            self.job = c.keep_child_local(self.proc)
            self.setup()
            state = self.observe()
            if (not state['painted'] or state['checked'] != sorted(selected)
                    or state['route'] != 'winter' or state['event'] != 'ready'):
                raise RuntimeError('Unexpected start state')
        except BaseException:
            self.close()
            raise


class Record(c.Record):
    def _monitor(self, session):
        # Approve any inert control independent of the expected answer.
        names = {*(f'{verb} «{value}»' for verb in ('Включить', 'Выключить', 'Переключить', 'Нажать')
                   for value in FILTERS.values()),
                 *(f'Выбрать «{value}»' for value in MOVIES.values())}
        last = None
        while not self.stop.is_set():
            if not self.target.focused():
                self.lost = True
                session.cancel()
                return
            prompt = session.prompt
            if prompt and prompt is not last:
                last = prompt
                app, description, send = prompt
                accept = (app == session.window.app and description in names and self.target.focused())
                self.reviews.append((self.now(), description if accept else 'refused', accept))
                if not accept:
                    self.blocked.append('Unrecognized approval request')
                send(accept)
            self.stop.wait(.014)

    def result(self, outcome, message, timed_out):
        row = super().result(outcome, message, timed_out)
        if row.get('kind') == 'scope':
            return row
        # Keep the original route, timing, audio and deliberate refusal checks.
        # Also demand an independent settled paint for every dispatched step.
        after = row['after']
        settled = [event for event in row['independent'] if event['event'] == 'settle']
        audited = bool(self.before['painted'] and after['painted'] and after['visible']
                       and after['active'] and len(row['sent']) == len(self.case.transitions)
                       and len(settled) == len(self.case.transitions)
                       and all(event['painted'] for event in settled)
                       and len(row['reviews']) <= len(self.case.transitions))
        row['paint_audit'] = audited
        row['ok'] = row['ok'] and audited
        return row


class Restricted(c.Direct):
    def guarded(self, access, before, action, valid, active, **kwargs):
        if action.op not in ('check', 'toggle', 'choose', 'invoke'):
            from desk_access import Refused
            self.record.blocked.append(action.op)
            raise Refused('Out of test scope')
        return super().guarded(access, before, action, valid, active, **kwargs)


def run(check=False):
    name = HERE / f'trial-{time.time_ns()}.jsonl'
    metadata = dict(source=c.initial, harness=digest(), packaged=True, decoder='desktop',
                    cases=[case.key for case in CASES], complete=False)
    manifest = name.with_suffix('.manifest.json')
    if not check:
        manifest.write_text(json.dumps(metadata, indent=2))
        print(name, flush=True)
    with c.trial_owner(), ExitStack() as stack:
        if not check:
            audio = stimuli()
            runner = Restricted(stack, True)
            metadata.update(backend=runner.engine.backend, model=runner.engine.model)
        group = stack.enter_context(ExitStack())
        passed, rows = set(), []
        for case in CASES:
            if case.follows and case.follows not in passed:
                row = dict(case=asdict(case), ok=False, kind='dependency', failure=case.follows)
            else:
                if not case.follows:
                    group.close()
                    seed, selected = layout(case)
                    root = group.enter_context(tempfile.TemporaryDirectory(dir=HERE, prefix='window-'))
                    target = Fixture(Path(root), seed, selected)
                    group.callback(target.close)
                    memory = None
                if check:
                    print(target.observe())
                    return
                record = Record(case, target, audio[case.key])
                previous = memory is not None
                row, memory = runner.run(record, memory)
                row.update(case=asdict(case), seed=seed, previous=previous)
                if row.get('kind') == 'scope':
                    raise RuntimeError('Lost foreground')
                if row['ok']:
                    passed.add(case.key)
            rows.append(row)
            with name.open('a', encoding='utf8') as file:
                file.write(json.dumps(row, ensure_ascii=False, default=str) + '\n')
            print(case.key, row['ok'], row.get('route'), row.get('blocked'), row.get('peak_age_ms'), flush=True)
    c.verify_imports()
    if metadata['harness'] != digest():
        raise RuntimeError('Unfrozen harness')
    metadata.update(complete=True, passed=len(passed) == len(rows), sha256=sha256(name.read_bytes()).hexdigest())
    manifest.write_text(json.dumps(metadata, indent=2))
    describe('Qt', rows)


if __name__ == '__main__':
    if sys.argv[1:] == ['--preflight']:
        print('Installed interpreter and module origins verified')
    elif sys.argv[1:] == ['--window-only']:
        run(check=True)
    elif sys.argv[1:] == ['--trial']:
        run()
    else:
        raise SystemExit('Specify an explicit test mode')
