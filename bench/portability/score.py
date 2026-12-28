"""Use the installed application modules and a fresh, isolated browser."""
from base64 import b64decode, b64encode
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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
BENCH = ROOT/'bench/acceptance'
BRAVE = HERE/'portable/brave.exe'
SEED = 667481
if not sys.flags.isolated or not sys.dont_write_bytecode:
    raise RuntimeError('Use -I -B')
sys.path[:0] = [str(HERE), str(BENCH)]
from requests_blind import CASES
from pages import PAGES, HOME, VIOLIN, pages

if sys.argv[1:] == ['--stimulus']:
    if Path(sys.executable).resolve() != ROOT/'.local/py/python.exe':
        raise RuntimeError('Use development Piper only')
    import stimulus
    stimulus.CASES = CASES
    pcm = stimulus.build_audio()
    pcm['b17'] = pcm['b16']
    packed = {key: (b64encode(audio).decode(), first, end)
              for key, (audio, first, end) in pcm.items()}
    sys.stdout.buffer.write(json.dumps(packed).encode())
    raise SystemExit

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


class Fixture(c.Fixture):
    def __init__(self, path, seed, missing):
        self.kind = 'b'
        self.hwnd = self.proc = self.job = None
        self.original = c.user.GetForegroundWindow()
        self.order, paths = pages(path, seed, missing)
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
                    phrase = {'home': HOME, 'violin': VIOLIN}.get(tab)
                    text_visible = bool(phrase and phrase in state.visible)
                    return dict(key=tab, y=y, max_y=max_y, percent=state.percent, mask=mask,
                                text_visible=text_visible, fact=text_visible and bool(mask & 4),
                                count=state.count, order=self.order)
            time.sleep(.08)
        raise RuntimeError('No stable independent observation')


def stimuli():
    data = subprocess.check_output([ROOT/'.local/py/python.exe', '-I', '-B', '-X', 'utf8',
                                    Path(__file__).resolve(), '--stimulus'], timeout=90)
    return {key: (b64decode(b), a, end) for key, (b, a, end) in json.loads(data).items()}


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


def run(check=False):
    path = HERE/f'trial-{time.time_ns()}.jsonl'
    metadata = dict(source=c.initial, harness=digest(), packaged=True, seed=SEED, decoder='desktop',
                    cases=[case.key for case in CASES], browser='Brave 1.101.68', complete=False)
    manifest = path.with_suffix('.manifest.json')
    if not check:
        manifest.write_text(json.dumps(metadata, indent=2))
        print(path, flush=True)
    with c.trial_owner(), ExitStack() as stack:
        if not check:
            audio = stimuli()
            runner = c.Direct(stack, True)
            metadata.update(backend=runner.engine.backend, model=runner.engine.model)
        group = stack.enter_context(ExitStack())
        passed, rows = set(), []
        for i, case in enumerate(CASES):
            if case.follows and case.follows not in passed:
                row = dict(case=asdict(case), ok=False, kind='dependency', failure=case.follows)
            else:
                if not case.follows:
                    group.close()
                    seed = SEED + (i-1 if case.key=='b17' else i)
                    root = group.enter_context(temporary_profile())
                    target = Fixture(Path(root), seed, case.key=='b17')
                    group.callback(target.close)
                    memory = None
                if check:
                    print(target.observe())
                    return
                record = c.Record(case, target, audio[case.key])
                row, memory = runner.run(record, memory)
                row.update(case=asdict(case), seed=seed)
                if row.get('kind') == 'scope':
                    raise RuntimeError('Lost foreground')
                if not case.transitions and case.key != 'b13' and row['outcome'] != 'error':
                    row['ok'] = False
                if row['ok']:
                    passed.add(case.key)
            rows.append(row)
            with path.open('a', encoding='utf8') as file:
                file.write(json.dumps(row, ensure_ascii=False, default=str)+'\n')
            print(case.key, row['ok'], row.get('route'), row.get('blocked'), row.get('peak_age_ms'), flush=True)
    c.verify_imports()
    if metadata['harness'] != digest():
        raise RuntimeError('Unfrozen harness')
    metadata.update(complete=True, passed=len(passed)==len(rows), sha256=sha256(path.read_bytes()).hexdigest())
    manifest.write_text(json.dumps(metadata, indent=2))
    describe('Brave', rows)


if __name__ == '__main__':
    if sys.argv[1:] == ['--preflight']:
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            for idx, case in enumerate(CASES):
                order, docs = pages(Path(tmp), SEED+idx, case.key=='b17')
                assert len(docs) == 6 and order[0] == 'home'
                assert (HOME in docs[0].read_text(encoding='utf8')) == (case.key != 'b17')
                assert VIOLIN in docs[order.index('violin')].read_text(encoding='utf8')
        print('Package, fixtures and browser digest verified without opening any window or model')
    elif sys.argv[1:] == ['--browser-only']:
        run(check=True)
    elif sys.argv[1:] == ['--trial']:
        run()
    else:
        raise SystemExit('Specify an explicit test mode')
