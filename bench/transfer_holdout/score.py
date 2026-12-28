"""Continuous navigation and fact checks using installed modules on isolated browsers."""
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
CHROME = Path(os.environ['ProgramFiles'])/'Google/Chrome/Application/chrome.exe'
BROWSERS = {'Brave': BRAVE, 'Chrome': CHROME}
if not sys.flags.isolated or not sys.dont_write_bytecode:
    raise RuntimeError('Use -I -B')
sys.path[:0] = [str(HERE), str(BENCH)]
from route import CASES, scenario
from briefs import PAGES, FACTS, pages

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
if sha256(CHROME.read_bytes()).hexdigest() != '15462c6d9bfd83f047f47944637c605a0493e0dd973007d936a36678d6c001d4':
    raise RuntimeError('Chrome version changed')
if sha256((CHROME.parent/'159.0.8154.113/chrome.dll').read_bytes()).hexdigest() != 'c573f213989e4ebe4528090ced8d92e2766324aebf94026682d246ab30de0c96':
    raise RuntimeError('Chrome library changed')


class Browser(c.Fixture):
    def __init__(self, path, browser, seed, missing):
        executable = BROWSERS[browser]
        self.kind = 'b'
        self.hwnd = self.proc = self.job = None
        self.original = c.user.GetForegroundWindow()
        self.order, paths = pages(path, seed, missing)
        command = [
            executable, '--user-data-dir='+str(path/'disposable'),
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
        self.proc = subprocess.Popen(command, env=env, cwd=executable.parent,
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
                    index, phrase = FACTS.get(tab, (0, None))
                    text_visible = bool(phrase and phrase in state.visible)
                    notes = PAGES[tab][1]
                    last_visible = bool(notes[-1][1] in state.visible and mask & (1 << (len(notes) - 1)))
                    return dict(key=tab, y=y, max_y=max_y, percent=state.percent, mask=mask,
                                last_visible=last_visible,
                                text_visible=text_visible, fact=text_visible and bool(mask & (1 << index)),
                                count=state.count, order=self.order)
            time.sleep(.08)
        raise RuntimeError('No stable independent observation')


def digest():
    return {p.name: sha256(p.read_bytes()).hexdigest() for d in (HERE, BENCH)
            for p in d.glob('*.py')}


@contextmanager
def temporary_profile():
    # Browser child processes can retain cache journals briefly after job close.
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
        self.attempted = []

    def result(self, outcome, message, timed_out):
        row = super().result(outcome, message, timed_out)
        if row.get('kind') == 'scope':
            return row
        row['one_pixel'] = False
        if self.case.transitions[-1:] == ('end',):
            after = row['after']
            row['ok'] &= after['last_visible']
            # Accept a one-pixel CSS rounding mismatch only at the final
            # sample, with UIA reporting 100% and the last paragraph visible
            # independently in both the document's hit test and UIA text.
            if (abs(after['max_y'] - after['y']) == 1 and after['percent'] == 100
                    and after['last_visible'] and row['independent'] and row['route'][-1:] == ['down']
                    and row['independent'][-1][1] == (after['key'], after['y'], after['max_y'])):
                row['one_pixel'] = True
                row['css_route'] = row['route']
                row['route'] = row['css_route'][:-1] + ['end']
                row['verified'] = True
                speech = any(n == 'speech' and d and d[0] for _, n, d in row['events'])
                row['ok'] = bool(row['full_audio'] and row['deliberate'] and speech
                                 and not row['extra'] and not row['faults'] and not row['timeout']
                                 and not row['blocked'] and tuple(row['route']) == self.case.transitions)
        # The base monitor rejects any browser approval. Even an attempt
        # withdrawn between polls invalidates the run for this request.
        row['attempted'] = self.attempted
        row['ok'] = bool(row['ok'] and not self.attempted and not row['reviews']
                         and len(row['sent']) == len(self.case.transitions))
        if self.case.key == 'b82':
            # An absent answer requires explicit refusal, not an idle stop.
            row['ok'] &= outcome == 'error'
        if 'fact' in self.case.transitions:
            source = row['after']['key']
            phrase = FACTS.get(source, (0, None))[1]
            row['returned_sentence'] = bool(phrase and phrase in (message or ''))
            row['ok'] &= row['after']['fact'] and not self.before['fact']
        return row


class Navigation(c.Direct):
    def __init__(self, stack):
        super().__init__(stack, True)
        from desk_session import Session
        approve = Session._approve

        def observe(session, action, *args, **kwargs):
            self.record.attempted.append(self.record.now())
            return approve(session, action, *args, **kwargs)

        stack.enter_context(patch.object(Session, '_approve', observe))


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
            runner = Navigation(stack)
            metadata.update(backend=runner.engine.backend, model=runner.engine.model)
        rows = []
        tested = set()
        for case in CASES:
            browser, seed, missing = scenario(case)
            if check and browser in tested:
                continue
            with temporary_profile() as root, ExitStack() as group:
                target = Browser(Path(root), browser, seed, missing)
                group.callback(target.close)
                if check:
                    print(browser, target.observe())
                    tested.add(browser)
                    continue
                pcm, details = audio[case.key]
                record = Record(case, target, pcm)
                row, _ = runner.run(record, None)
                row.update(case=asdict(case), browser=browser, seed=seed,
                           clip_info=details, one_take=len(details) == 1)
                if row.get('kind') == 'scope':
                    raise RuntimeError('Lost foreground')
                rows.append(row)
                with name.open('a', encoding='utf8') as file:
                    file.write(json.dumps(row, ensure_ascii=False, default=str) + '\n')
                print(case.key, row['ok'], row.get('route'), row.get('attempted'),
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
