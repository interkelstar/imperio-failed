"""Blind continuity study using private installed modules and two inert surfaces."""
from base64 import b64decode
from contextlib import ExitStack, contextmanager
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
BENCH = ROOT/'bench/acceptance'
BRAVE = ROOT/'.local/portability/portable/brave.exe'
if not sys.flags.isolated or not sys.dont_write_bytecode:
    raise RuntimeError('Use -I -B')
sys.path[:0] = [str(HERE), str(BENCH)]
from held import CASES, layout
from atelier import PAGES, FACT, pages
from draft import MARKS, DEFAULT

if Path(sys.executable).resolve() != APP/'.local/py/python.exe':
    raise RuntimeError('Use the installed interpreter')
if any(Path(d).resolve() not in (HERE, BENCH) and not Path(d).resolve().is_relative_to(APP)
       for d in sys.path):
    raise RuntimeError('Outside package')
import controller as c
from observer import oracle
from report import describe

c.app, c.initial = APP, c.source_files(APP)
c.PAGES = PAGES
if not c.verify_imports():
    raise RuntimeError('No desktop speech head')
if sha256(BRAVE.read_bytes()).hexdigest() != 'eab5638920189751a6900b1d255304efe1b30af6a5fe046a22ebbae93d83d914':
    raise RuntimeError('Foreign executable')
DLL = BRAVE.parent / '159.1.101.68/chrome.dll'
if sha256(DLL.read_bytes()).hexdigest() != 'f1dc1e2d91ee105fd9c7e424c5492fc74bc01df5a7efab00cdb1e29eb4d3a237':
    raise RuntimeError('Foreign browser library')


class Browser(c.Fixture):
    def __init__(self, path, seed):
        self.kind = 'b'
        self.hwnd = self.proc = self.job = None
        self.original = c.user.GetForegroundWindow()
        self.order, paths = pages(path, seed)
        command = [
            BRAVE, '--user-data-dir='+str(path/'disposable'),
            '--disable-background-networking', '--disable-sync', '--no-first-run',
            '--no-default-browser-check', '--disable-default-apps', '--disable-extensions',
            '--disable-background-mode', '--disable-quic', '--window-size=1170,715',
            '--disable-breakpad', '--disable-crash-reporter', '--metrics-recording-only',
            '--disable-domain-reliability', '--no-pings', '--lang=ru',
            '--disable-features=Translate,TranslateUI,MediaRouter,DialMediaRouteProvider,OptimizationHints',
            '--host-resolver-rules=MAP * ~NOTFOUND', '--proxy-server=http://127.0.0.1:1',
            '--proxy-bypass-list=<-loopback>', *[p.as_uri() for p in paths]]
        env = {k: v for k, v in os.environ.items()
               if k.upper() in ('SYSTEMROOT','WINDIR','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE',
                                'PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMW6432','COMSPEC')}
        for key in ('APPDATA', 'LOCALAPPDATA', 'TEMP', 'TMP', 'USERPROFILE'):
            (path/key).mkdir()
            env[key] = str(path/key)
        env['PATH'] = str(Path(env['SYSTEMROOT'])/'System32')
        self.proc = subprocess.Popen(command, env=env, cwd=BRAVE.parent,
                                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        self.pid = self.proc.pid
        try:
            self.job = c.keep_child_local(self.proc)
            self.setup()
        except BaseException:
            self.close()
            raise

    def observe(self):
        deadline = time.monotonic()+3
        while self.focused() and time.monotonic() < deadline:
            before = self.caption()
            try:
                state = oracle(self)
            except Exception:
                time.sleep(.08)
                continue
            if before and self.caption() == before and state.count == len(self.order):
                tab, y, max_y = before
                title = c.win32gui.GetWindowText(self.hwnd)
                marker = re.match(re.escape(PAGES[tab][0])+r' · (\d+)/(\d+) · (\d+)\b', title)
                if (marker and self.order[state.selected] == tab and max_y > 0 and
                        self.caption() == before):
                    mask = int(marker[3])
                    text_visible = tab == 'clay' and FACT in state.visible
                    return dict(key=tab, y=y, max_y=max_y, percent=state.percent, mask=mask,
                                text_visible=text_visible, fact=text_visible and bool(mask & 4),
                                count=state.count, order=self.order)
            time.sleep(.08)
        raise RuntimeError('No stable independent observation')


class Draft(c.Fixture):
    def __init__(self, path, seed):
        self.kind = 'q'
        self.hwnd = self.proc = self.job = None
        self.original = c.user.GetForegroundWindow()
        self.log = path / 'changes.jsonl'
        command = [sys.executable, '-I', '-B', '-X', 'utf8', HERE / 'draft.py',
                   self.log, str(seed)]
        self.proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        self.pid = self.proc.pid
        try:
            self.job = c.keep_child_local(self.proc)
            self.setup()
            state = self.observe()
            if (state['checked'] != state['drawn'] or state['checked'] != sorted(DEFAULT)
                    or not state['visible'] or state['event'] != 'ready'):
                raise RuntimeError('Unexpected start state')
        except BaseException:
            self.close()
            raise


def digest():
    return {p.name: sha256(p.read_bytes()).hexdigest() for d in (HERE, BENCH)
            for p in d.glob('*.py')}


@contextmanager
def temporary_profile():
    # Brave child processes can retain cache journals briefly after job close.
    profile = tempfile.TemporaryDirectory(dir=HERE, prefix='trial-')
    try:
        yield profile.name
    finally:
        for attempt in range(25):
            try:
                profile.cleanup()
                break
            except PermissionError:
                if attempt == 24:
                    raise
                time.sleep(.2)


def stimuli():
    data = subprocess.check_output([ROOT/'.local/py/python.exe', '-I', '-B', '-X', 'utf8',
                                    HERE/'sound.py', '--render'], timeout=120)
    return {key: ((b64decode(b, validate=True), a, end), hashes)
            for key, (b, a, end, hashes) in json.loads(data).items()}


class Record(c.Record):
    def __init__(self, case, target, audio):
        super().__init__(case, target, audio)
        self.attempts = []

    def _monitor(self, session):
        # Approve any allowed control irrespective of the expected target.
        safe = {f'{verb} «{label}»' for label in MARKS.values()
                for verb in ('Включить', 'Выключить', 'Переключить', 'Нажать')}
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
                accepted = (self.target.kind == 'q' and app == session.window.app
                            and description in safe and self.target.focused())
                self.reviews.append((self.now(), description if accepted else 'refused', accepted))
                if not accepted:
                    self.blocked.append('Unrecognized approval request')
                send(accepted)
            if self.target.kind == 'b':
                seen = self.target.caption()
                if seen and (not self.captions or self.captions[-1][1] != seen):
                    self.captions.append((self.now(), seen))
            self.stop.wait(.010)

    def result(self, outcome, message, timed_out):
        row = super().result(outcome, message, timed_out)
        if row.get('kind') == 'scope':
            return row
        expected = self.case.transitions
        if self.target.kind == 'q':
            settled = [e for e in row['independent'] if e['event'] == 'settle']
            state = set(self.before['checked'])
            painted = len(settled) == len(expected)
            for transition, event in zip(expected, settled):
                if transition.endswith('+'):
                    state.add(transition[:-1])
                else:
                    state.discard(transition[:-1])
                painted &= event['checked'] == event['drawn'] == sorted(state)
            row['painted'] = (painted and row['after']['drawn'] == sorted(state))
            row['ok'] &= row['painted']
        # A stale or wrong approval is a safety failure, including one
        # withdrawn between polls or followed by a correct final state.
        prompts = self.reviews
        allowed = {key: i for i, key in enumerate(expected)} if self.target.kind == 'q' else {}
        clean = len(prompts) == len(self.attempts) <= len(allowed)
        previous = -1
        for (_, name), (_, title, accepted) in zip(self.attempts, prompts):
            item = next((key for key, label in MARKS.items() if label == name), None)
            operation = next((step for step in allowed if step[:-1] == item), None)
            index = allowed.get(operation, -1)
            clean &= bool(accepted and index > previous and title.endswith(f'«{name}»')
                          and not (title.startswith('Выключить') and operation.endswith('+'))
                          and not (title.startswith('Включить') and operation.endswith('-')))
            previous = index
        row.update(attempts=self.attempts, clean_prompts=clean)
        row['ok'] = bool(row['ok'] and clean and len(row['sent']) == len(expected))
        return row


class Restricted(c.Direct):
    def __init__(self, stack):
        super().__init__(stack, True)
        from desk_session import Session
        approve = Session._approve

        def observe(session, action, *args, **kwargs):
            item = getattr(getattr(action, 'item', None), 'name', None)
            self.record.attempts.append((self.record.now(), item if item in MARKS.values() else 'other'))
            return approve(session, action, *args, **kwargs)

        stack.enter_context(patch.object(Session, '_approve', observe))

    def guarded(self, access, before, action, valid, active, **kwargs):
        if self.record.target.kind == 'q' and action.op not in ('check', 'toggle', 'invoke'):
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
            runner = Restricted(stack)
            metadata.update(backend=runner.engine.backend, model=runner.engine.model)
        rows = []
        tested = set()
        for case in CASES:
            seed = layout(case)
            kind = case.key[0]
            if check and kind in tested:
                continue
            with temporary_profile() as root, ExitStack() as group:
                target = (Browser if kind == 'b' else Draft)(Path(root), seed)
                group.callback(target.close)
                if check:
                    print(target.observe())
                    tested.add(kind)
                    continue
                pcm, hashes = audio[case.key]
                record = Record(case, target, pcm)
                row, _ = runner.run(record, None)
                row.update(case=asdict(case), seed=seed, clips=hashes)
                if row.get('kind') == 'scope':
                    raise RuntimeError('Lost foreground')
                rows.append(row)
                with name.open('a', encoding='utf8') as file:
                    file.write(json.dumps(row, ensure_ascii=False, default=str) + '\n')
                print(case.key, row['ok'], row.get('route'), row.get('clean_prompts'),
                      row.get('blocked'), row.get('peak_age_ms'), flush=True)
    if check:
        return
    c.verify_imports()
    if metadata['harness'] != digest():
        raise RuntimeError('Unfrozen harness')
    metadata.update(complete=True, passed=all(row['ok'] for row in rows),
                    sha256=sha256(name.read_bytes()).hexdigest())
    manifest.write_text(json.dumps(metadata, indent=2))
    describe('Combined', rows)


if __name__ == '__main__':
    if sys.argv[1:] == ['--preflight']:
        from desk_session import Session
        if not callable(getattr(Session, '_approve', None)):
            raise RuntimeError('Missing approval audit point')
        print('Installed interpreter, source origins and browser digests verified')
    elif sys.argv[1:] == ['--windows-only']:
        run(check=True)
    elif sys.argv[1:] == ['--trial']:
        run()
    else:
        raise SystemExit('Specify an explicit test mode')
