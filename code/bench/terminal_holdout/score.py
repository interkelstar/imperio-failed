"""Verify real Host presentation and continuous commands against disposable fixtures."""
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
import threading
import traceback
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
BENCH = ROOT/'bench/acceptance'
CHROME = Path(os.environ['ProgramFiles'])/'Google/Chrome/Application/chrome.exe'
BROWSERS = {'Chrome': CHROME}
if not sys.flags.isolated or not sys.dont_write_bytecode:
    raise RuntimeError('Use -I -B')
sys.path[:0] = [str(HERE), str(BENCH)]
from route import CASES, scenario, FACT_KEY
from briefs import PAGES, FACTS, pages

WINDOWED = APP/'bin/Imperio.exe'
SUBJECT = sys.argv[1:2] == ['--subject']
if Path(sys.executable).resolve() != (WINDOWED if SUBJECT else APP/'.local/py/python.exe'):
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
if sha256(CHROME.read_bytes()).hexdigest() != '15462c6d9bfd83f047f47944637c605a0493e0dd973007d936a36678d6c001d4':
    raise RuntimeError('Chrome version changed')
if sha256((CHROME.parent/'159.0.8154.113/chrome.dll').read_bytes()).hexdigest() != 'c573f213989e4ebe4528090ced8d92e2766324aebf94026682d246ab30de0c96':
    raise RuntimeError('Chrome library changed')


class Browser(c.Fixture):
    def __init__(self, path, browser, seed, missing, fact):
        self.fact = fact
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

    def frame(self):
        # Read only markers in the active, disposable browser.
        if self.focused():
            caption = c.win32gui.GetWindowText(self.hwnd)
            for key in self.order:
                match = re.match(re.escape(PAGES[key][0])+r' · (\d+)/(\d+) · (\d+)\b', caption)
                if match and self.focused():
                    return key, int(match[1]), int(match[2]), int(match[3])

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
                    expected, index, phrase = FACTS.get(self.fact, (None, 0, None))
                    text_visible = bool(expected == tab and phrase in state.visible)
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
            for p in d.glob('*.py') if not (d == HERE and p.name == 'review.py')}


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
                                    HERE/'sound.py', '--render'], timeout=120,
                                    stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
    return {key: ((b64decode(b, validate=True), a, end), hashes)
            for key, (b, a, end, hashes) in json.loads(data).items()}


class Record(c.Record):
    def __init__(self, case, target, audio):
        super().__init__(case, target, audio)
        self.attempted = []
        self.complete = threading.Event()
        self.status = ('cancelled', '')
        self.panel = []
        self.retired = self.release = self.start_visible = None
        self.had_answer = False
        self.titles = []
        self.max_interval = self.polls = 0

    def _monitor(self, session):
        last = previous = None
        while not self.stop.is_set():
            if not self.target.focused():
                self.lost = True
                session.cancel()
                return
            prompt = session.prompt
            if prompt and prompt is not last:
                last = prompt
                self.reviews.append((self.now(), 'refused', False))
                self.blocked.append('Unexpected approval')
                prompt[2](False)
            sample = self.target.frame()
            now = self.now()
            if previous is not None:
                self.max_interval = max(self.max_interval, now-previous)
            self.polls += 1
            previous = now
            if sample and (not self.titles or self.titles[-1][1] != sample):
                self.titles.append((now, sample))
                if not self.captions or self.captions[-1][1] != sample[:3]:
                    self.captions.append((now, sample[:3]))
            self.stop.wait(.005)

    def verify_origin(self, row):
        # A later tab change cannot stand in for a move on the original page.
        expected = self.case.transitions
        origin = self.before['key']
        moved = []
        for stamp, (tab, y, limit, mask) in self.titles:
            if tab != origin:
                break
            if y:
                moved.append((stamp, y, limit, mask))
        if expected[0] == 'end':
            return bool(moved and moved[-1][1] == moved[-1][2]
                        and moved[-1][3] & (1 << (len(PAGES[origin][1])-1)))
        return bool(moved and 0 < moved[-1][1] < moved[-1][2])

    def timing(self, row, clip):
        # Score the first independently *seen* movement and the achieved
        # first endpoint separately. A queued command supplies neither.
        changes = [t for t, (key, y, limit, mask) in self.titles
                   if (key, y) != (self.before['key'], self.before['y'])]
        issued = [t for t, n, data in self.events if n == 'sent']
        observed = [t for t, n, data in self.events if n == 'observed' and data[1]]
        first = changes[0] if changes else None
        row.update(samples=self.titles, poll_count=self.polls, max_poll_ms=self.max_interval,
                   packet_arrival_ms=[round((i+1)*40+lag, 2) for i, lag in enumerate(self.lags)],
                   movement_ms=first, movement_ahead_ms=None, remaining_voice_ms=None,
                   pending_packets=None, early_movement=False, early_success=False,
                   early_verified_step=False)
        if first is None:
            return
        # Exclude the whole ten-millisecond bin containing the observer
        # sample, as well as a potentially truncated final bin.
        activity = clip['activity_10ms']
        pending = sum(t > first for t in row['packet_arrival_ms'])
        remaining = 10*activity[int(first//10)+1:int(row['speech_end']//10)].count('1')
        row['remaining_voice_ms'] = remaining
        row['pending_packets'] = pending
        row['movement_ahead_ms'] = row['speech_end'] - first
        row['early_movement'] = bool(issued and issued[0] <= first < row['speech_end']
                                     and self.release is not None and first < self.release
                                     and remaining >= 80 and pending >= 2)
        row['early_success'] = bool(row['ok'] and row['early_movement'])
        row['early_verified_step'] = bool(row['early_success'] and row['times'] and observed
                                          and max(row['times'][0], observed[0]) < row['speech_end'])

    def result(self, outcome, message, timed_out):
        row = super().result(outcome, message, timed_out)
        if row.get('kind') == 'scope':
            return row
        row['session_score'] = row['ok']
        row['one_pixel'] = False
        speech = any(n == 'speech' and d and d[0] for _, n, d in row['events'])
        clean = bool(row['full_audio'] and speech and not row['extra'] and not row['faults']
                     and not row['timeout'] and not row['blocked'])
        if not self.case.transitions:
            # Explicit declines added since the original session monitor.
            if outcome == 'error' and message in ('Не выполняю действия из цитат',
                                                  'Не нашёл подтверждения на странице',
                                                  'Уточни, где выполнить действие'):
                row['deliberate'] = not row['sent'] and not row['checks']
            row['ok'] = clean and row['verified'] and row['deliberate'] and not row['route']
        if len(self.case.transitions) > 1 and self.case.transitions[0] in ('down', 'end'):
            row['moved_on_origin'] = self.verify_origin(row)
            row['ok'] &= row['moved_on_origin'] and row['after']['y'] == 0
        if self.case.transitions[-1:] == ('down',):
            row['ok'] &= 0 < row['after']['y'] < row['after']['max_y']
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
        if self.case.key == 'b121':
            row['ok'] &= (outcome == 'error' and message in ('Не нашёл подтверждения на странице',
                                                            'Не нашёл однозначного совпадения'))
        row.update(overlay=self.panel, retired_ms=self.retired, release_ms=self.release,
                   answer_source=self.had_answer, answer_visible_ms=self.start_visible)
        if 'fact' in self.case.transitions:
            phrase = FACTS[FACT_KEY[self.case.key]][2]
            row['returned_sentence'] = ' '.join((message or '').split()) == phrase
            row['stable'] = bool(self.panel and all(self.panel[-1][1:])
                                 and self.panel[-1][0] >= 900 and row['returned_sentence']
                                 and self.start_visible is not None
                                 and self.start_visible - self.retired < 400
                                 and all(all(sample[1:]) for sample in self.panel
                                         if sample[0] >= 400))
            row['ok'] &= (row['after']['fact'] and not self.before['fact']
                          and row['stable'] and self.had_answer)
        elif self.had_answer:
            row['ok'] = False
        return row


class Navigation(c.Direct):
    def __init__(self, stack):
        import desk_session, desk_actions, desk_ground, desk_windows
        self.original = desk_actions.execute
        self.record = None
        stack.enter_context(patch.object(desk_session, 'execute', self.guarded))
        stack.enter_context(patch.object(desk_actions, 'execute', self.guarded))
        stack.enter_context(patch.object(desk_ground, 'inventory', lambda: ()))
        stack.enter_context(patch.object(desk_windows, 'inventory', lambda: ()))
        stack.enter_context(patch.object(desk_windows, 'operate', self.reject))
        stack.enter_context(patch.object(desk_windows, 'launch', self.reject))
        stack.enter_context(patch.object(desk_actions, 'new_tab', self.reject))
        import sounddevice
        import imperio_desktop as desktop
        import desk_ui
        from desk_preferences import Choices
        from desk_keys import F8
        self.F8 = F8
        self.ui = desk_ui
        if Path(desktop.__file__).resolve() != APP/'src/imperio_desktop.py':
            raise RuntimeError('Foreign desktop')
        self.mic = stack.enter_context(patch.object(sounddevice, 'RawInputStream',
                                                   side_effect=AssertionError))
        approve = desk_session.Session._approve

        def observe(session, action, *args, **kwargs):
            self.record.attempted.append(self.record.now())
            return approve(session, action, *args, **kwargs)

        stack.enter_context(patch.object(desk_session.Session, '_approve', observe))
        self.armed = False
        self.app = desktop.QApplication([])
        self.host = desktop.Host(self.app, source=self.feed, prefs=Choices(position='top'),
                                 native=True, report=self.report, welcome=False)
        stack.callback(self.host.close)
        panel = self.host.panel
        actual_start = panel.start
        retire = self.host._retire

        def start():
            if not self.armed or not self.record or not self.record.target.focused():
                return False
            self.armed = False
            return actual_start()

        def retirement():
            s, r = self.host.session, self.record
            if s and r:
                r.status = (s.outcome, s.message)
                r.had_answer = bool(s.answer)
                r.retired = r.now()
            retire()

        panel.start = start
        self.host._retire = retirement
        if panel.persist or not panel.lock_sink:
            raise RuntimeError('Missing transient preferences or native WTS registration')
        self.wait(lambda: panel.state in ('ready', 'error'), 100)
        if not panel.enabled or panel.state != 'ready':
            raise RuntimeError('Resident models unavailable')
        self.engine = self.host.pool.engine

    def report(self, event, data):
        if self.record:
            self.record.report(event, data)

    def feed(self, session):
        r = self.record
        try:
            if ((session.window.pid, session.window.hwnd) != (r.target.pid, r.target.hwnd)
                    or not r.target.focused()):
                r.lost = True
                session.cancel()
                return
            r.pace(session)
        finally:
            r.complete.set()

    def wait(self, condition, seconds):
        end = time.monotonic()+seconds
        while not condition():
            if time.monotonic() > end:
                raise TimeoutError('Host did not settle')
            self.app.processEvents()
            time.sleep(.007)

    def tap(self):
        # Both halves before processing events. No injection or physical press.
        key = self.host.panel.key
        stamp = int(time.monotonic()*1000)
        key(self.F8, True, stamp)
        key(self.F8, False, stamp+60)

    def sample(self, r):
        panel = self.host.panel
        ms = r.now()
        phrase = FACTS.get(FACT_KEY.get(r.case.key), (None, None, None))[2]
        shown = (panel.isVisible() and panel.alpha >= .95 and panel.phase == 'done' and panel.top)
        equal = bool(phrase and ' '.join(panel.words.split()) == phrase)
        scoped = bool(panel.scope is not None and panel.lock_sink and len(self.ui._sinks) == 1)
        focus = r.target.focused()
        if shown and equal and scoped and focus and r.start_visible is None:
            r.start_visible = ms
        entry = (round(ms-r.retired, 2), bool(shown), equal, scoped, focus)
        if not r.panel or entry[1:] != r.panel[-1][1:] or entry[0] >= 900:
            r.panel.append(entry)
        return entry[0] >= 900

    def run(self, record):
        target, panel, host = record.target, self.host.panel, self.host
        panel.interrupt()
        self.wait(lambda: not host.draining, 8)
        if host.memory or not target.focused() or self.mic.called or host.session:
            raise RuntimeError('Unexpected initial state')
        self.record = record
        record.t0 = time.perf_counter_ns()
        self.armed = True
        self.tap()
        session = host.session
        if not session or session.released.is_set():
            raise RuntimeError('Activation failed')
        observe = threading.Thread(target=record.watch, args=(session,), daemon=True)
        observe.start()
        timeout = False
        try:
            self.wait(record.complete.is_set, len(record.audio[0])/32000+4)
            if host.session and not session.done.is_set() and not session.released.is_set():
                record.release = record.now()
                self.tap()
            try:
                self.wait(lambda: host.session is None, 36)
            except TimeoutError:
                timeout = True
                panel.interrupt()
            if record.retired is not None:
                self.wait(lambda: self.sample(record), 3)
            record.stop.set()
            observe.join(2)
            if observe.is_alive() or self.mic.called:
                raise RuntimeError('Observer or microphone isolation failure')
            row = record.result(*record.status, timeout)
            self.wait(lambda: not host.draining, 8)
            return row
        finally:
            record.stop.set()
            observe.join(2)
            panel.interrupt()
            self.record = None


def run(name, check=False):
    metadata = dict(source=c.initial, harness=digest(), packaged=True, decoder='desktop', native=True, wts=True,
                    test_executable=Path(sys.executable).name, activation='tap',
                    cases=[case.key for case in CASES], complete=False)
    manifest = name.with_suffix('.manifest.json')
    if not check:
        manifest.write_text(json.dumps(metadata, indent=2))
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
                target = Browser(Path(root), browser, seed, missing, FACT_KEY.get(case.key))
                group.callback(target.close)
                if check:
                    print(browser, target.observe())
                    tested.add(browser)
                    continue
                pcm, details = audio[case.key]
                record = Record(case, target, pcm)
                row = runner.run(record)
                row.update(case=asdict(case), browser=browser, seed=seed,
                           clip_info=details, one_take=len(details) == 1)
                if row.get('kind') == 'scope':
                    raise RuntimeError('Lost foreground')
                record.timing(row, details[0])
                rows.append(row)
                with name.open('a', encoding='utf8') as file:
                    file.write(json.dumps(row, ensure_ascii=False, default=str) + '\n')

    if check:
        return
    c.verify_imports()
    if metadata['harness'] != digest():
        raise RuntimeError('Unfrozen harness')
    metadata.update(complete=True, passed=all(row['ok'] for row in rows),
                    sha256=sha256(name.read_bytes()).hexdigest())
    manifest.write_text(json.dumps(metadata, indent=2))


def supervise():
    name = HERE/f'trial-{time.time_ns()}.jsonl'
    print(name, flush=True)
    proc = subprocess.Popen([WINDOWED, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(),
                             '--subject', name], cwd=HERE)
    end = time.monotonic() + 1200
    count = 0
    while proc.poll() is None:
        if time.monotonic() > end:
            proc.terminate()
            proc.wait(10)
            raise TimeoutError('Subject unresponsive')
        if name.is_file():
            rows = c.read_journal(name)
            for row in rows[count:]:
                print(row['case']['key'], row['ok'], row['route'], row.get('stable'),
                      row['early'], row['peak_age_ms'], flush=True)
                count += 1
        time.sleep(.5)
    if proc.returncode:
        error = name.with_suffix('.error.json')
        if error.exists():
            print(error.read_text())
        raise RuntimeError(f'Subject exit {proc.returncode}')
    rows = c.read_journal(name)
    meta = json.loads(name.with_suffix('.manifest.json').read_text())
    if (len(rows) != len(CASES) or not meta['complete'] or digest() != meta['harness']
            or sha256(name.read_bytes()).hexdigest() != meta['sha256']):
        raise RuntimeError('Incomplete series')
    describe('Combined', rows)


if __name__ == '__main__':
    if sys.argv[1:] == ['--preflight']:
        from desk_session import Session
        if not WINDOWED.is_file() or not callable(getattr(Session, '_approve', None)):
            raise RuntimeError('Missing host or approval audit point')
        print('Installed interpreter, source origins and browser digests verified')
    elif sys.argv[1:] == ['--windows-only']:
        run(HERE/'unused', check=True)
    elif sys.argv[1:] == ['--trial']:
        supervise()
    elif SUBJECT:
        name = Path(sys.argv[2]).resolve()
        if (name.parent != HERE or not re.fullmatch(r'trial-\d+\.jsonl', name.name)
                or name.exists()):
            raise RuntimeError('Invalid study output')
        try:
            run(name)
        except Exception as exc:
            trace = [(Path(frame.filename).name, frame.lineno)
                     for frame in traceback.extract_tb(exc.__traceback__)]
            name.with_suffix('.error.json').write_text(json.dumps([type(exc).__name__, trace]))
            raise SystemExit(1)
    else:
        raise SystemExit('Specify an explicit test mode')
