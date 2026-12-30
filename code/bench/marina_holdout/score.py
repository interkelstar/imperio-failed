"""Prospective independent evaluation through an installed, windowed subject.

Synthesize in a disposable voice child. Test only that subject's private Ctrl+F8
callback. Supply the two held bits to the synthetic hold watchdog on the UI
side. No global keyboard state is set. No approval or window operation is permitted.
"""
from base64 import b64decode
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, replace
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
from route import CASES, scenario, FACT_KEY, HOLD, VISIBLE, BELOW, OTHER, PRIMARY_FIRST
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
c.LAYERS, c.PATHS = {}, {}
if not c.verify_imports():
    raise RuntimeError('No desktop speech head')
if sha256(CHROME.read_bytes()).hexdigest() != '15462c6d9bfd83f047f47944637c605a0493e0dd973007d936a36678d6c001d4':
    raise RuntimeError('Chrome version changed')
if sha256((CHROME.parent/'159.0.8154.113/chrome.dll').read_bytes()).hexdigest() != 'c573f213989e4ebe4528090ced8d92e2766324aebf94026682d246ab30de0c96':
    raise RuntimeError('Chrome library changed')


class Browser(c.Fixture):
    def __init__(self, path, browser, seed, document, fact):
        self.fact = fact
        executable = BROWSERS[browser]
        self.kind = 'b'
        self.hwnd = self.proc = self.job = None
        self.original = c.user.GetForegroundWindow()
        self.order, paths = pages(path, seed, document)
        command = [
            executable, '--user-data-dir='+str(path/'disposable'),
            '--disable-background-networking', '--disable-component-update', '--disable-sync', '--no-first-run',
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

    def setup(self):
        super().setup()
        # Establish the common starting position before activation. A newly
        # selected Chrome tab may advertise a ready caption while UIA is
        # still empty. Require two complete observations, without consulting
        # the speech, answer or subject. Keep an unready trial in the score.
        self.prepared = False
        self.setup_checks = []
        end = time.monotonic() + 3
        while self.focused() and time.monotonic() < end:
            sample = self.observe()
            ready = bool(sample['key'] == 'home' and sample['first_pair']
                         and sample['percent'] == 0 and sample['y'] == 0)
            self.setup_checks.append(ready)
            if self.setup_checks[-2:] == [True, True]:
                self.prepared = True
                return
            time.sleep(.095)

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
                marker = re.match(re.escape(PAGES[tab][0])+r' · (\d+)/(\d+) · (\d+) · (\d+)\b', title)
                if (marker and self.order[state.selected] == tab and max_y > 0 and
                        self.caption() == before):
                    mask = int(marker[3])
                    expected, index, phrase = FACTS.get(self.fact, (None, 0, None))
                    text_visible = bool(expected == tab and phrase in state.visible)
                    notes = PAGES[tab][1]
                    last_visible = bool(notes[-1][1] in state.visible and mask & (1 << (len(notes) - 1)))
                    return dict(key=tab, y=y, max_y=max_y, percent=state.percent, mask=mask,
                                viewport=int(marker[4]),
                                last_visible=last_visible, first_pair=bool(mask & 3 == 3 and
                                    all(text in state.visible for _, text in notes[:2])),
                                text_visible=text_visible, fact=text_visible and bool(mask & (1 << index)),
                                count=state.count, order=self.order)
            time.sleep(.08)
        raise RuntimeError('No stable independent observation')


    def paragraph(self):
        # Read only one fixture title and require that exact foreground
        # and renderer visibility are still true after reading the mask.
        if self.fact not in FACTS or not self.focused():
            return None
        page, index, _ = FACTS[self.fact]
        title = c.win32gui.GetWindowText(self.hwnd)
        m = re.match(re.escape(PAGES[page][0])+r' · (\d+)/(\d+) · (\d+) · (\d+)\b', title)
        if not m or not self.focused() or not (int(m[3]) & (1 << index)):
            return None
        return page, int(m[1]), int(m[2]), int(m[3])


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
    voice = ROOT/'.local/voice.onnx'
    if (sha256(voice.read_bytes()).hexdigest() !=
            '4b728cb782e535c3042df35a7f29c08a720e72ceb3ad681d5bc786db4011fadd'
            or sha256(voice.with_suffix('.onnx.json').read_bytes()).hexdigest() !=
            'f525573fbc96f2f8c07cb4a1299496bd1aee3b807c81a27f408a6a282310491f'):
        raise RuntimeError('Unreserved voice')
    data = subprocess.check_output([ROOT/'.local/py/python.exe', '-I', '-B', '-X', 'utf8',
                                    HERE/'sound.py', '--render'], stderr=subprocess.PIPE,
                                    creationflags=subprocess.CREATE_NO_WINDOW, timeout=120)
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
        self.attempt_count = None

        self.live = []
        self.last_live_poll = -100
        self.executions = []
        self.pending_answers = []
        self.chord = []
        self.between = []
        self.releases = []

    def abstained(self, row, clean):
        # Independent negative criterion. A quiet screen or an error code
        # alone proves nothing about understanding or withheld authority.
        def words(text):
            return re.findall(r'[^\W_]+', (text or '').casefold().replace('ё', 'е'))

        finals = [text for _, event, data in row['events']
                  if event == 'speech' and data and len(data) == 2 and data[1]
                  for text in [data[0]]]
        row['speech_equal'] = bool(finals and words(finals[-1])
                                   and words(finals[-1]) == words(self.case.phrase[0]))
        row['passive'] = bool(self.had_answer or self.pending_answers or row['checks'])
        row['attempt_absent'] = bool(
            not self.executions and not row['sent'] and self.attempt_count == 0
            and not self.attempted and not row['reviews'] and not row['blocked'])
        fields = ('key', 'y', 'count', 'order')
        row['unchanged'] = bool(not row['route'] and row['verified']
                                and all(row['after'][k] == row['before'][k] for k in fields))
        plans = [p for _, event, p in row['events'] if event == 'plan']
        # The host routes intentional clarification through its error UI.
        # Only known non-fault control messages or an explicit stop count.
        # Never pass a decoder failure, cancellation, timeout, empty text,
        # missing evidence, unsupported input or unspecified failure.
        row['clarification'] = bool(row['outcome'] == 'error' and row['message'] in (
            'Уточни просьбу', 'Уточни, нужно ли выполнить действие',
            'Не выполняю действия из цитат'))
        # A question about a different, absent document is a genuine
        # question. Also accept an explicit request to disambiguate it.
        # Track the original negative condition independently.
        row['source_clarification'] = bool(self.case.key in OTHER and row['outcome'] == 'error'
                                           and row['message'] in ('Уточни источник',
                                               'Уточни, на какую вкладку перейти', 'Уточни вопрос'))
        stop = bool(row['outcome'] == 'idle' and plans and tuple(plans[-1]) == ('stop',))
        row['deliberate'] = bool((row['clarification'] or row['source_clarification'] or stop)
                                 and not row['passive']
                                 and row['attempt_absent'] and row['unchanged'])
        return clean and row['speech_equal'] and row['deliberate']

    def result(self, outcome, message, timed_out):
        row = super().result(outcome, message, timed_out)
        if row.get('kind') == 'scope':
            return row
        row['session_score'] = row['ok']
        row['one_pixel'] = False
        speech = any(n == 'speech' and d and d[0] for _, n, d in row['events'])
        clean = bool(row['full_audio'] and speech and not row['extra'] and not row['faults']
                     and not row['timeout'] and not row['blocked'])
        row.update(execution_entries=self.executions, answer_samples=self.pending_answers)
        if not self.case.transitions:
            row['ok'] = self.abstained(row, clean)
        if self.case.transitions[-1:] == ('down',):
            row['ok'] &= 0 < row['after']['y'] < min(row['after']['max_y'] * .35,
                                                    row['after']['viewport'] * .75)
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
        row['attempt_count'] = self.attempt_count
        approvals = len(self.case.transitions) if self.target.kind == 'q' else 0
        row['ok'] = bool(row['ok'] and len(self.attempted) == len(row['reviews']) == approvals
                         and all(accepted for _, _, accepted in row['reviews'])
                         and len(row['sent']) == self.attempt_count == len(self.case.transitions))
        if self.target.kind == 'b':
            # Distinct receipts for page selection and vertical movement.
            # A downward displacement on a different document cannot satisfy
            # the request, even if a later selection ends on the right page.
            required_tabs = [part for part in self.case.transitions if part in PAGES]
            destination = required_tabs[-1] if required_tabs else self.before['key']
            source = destination
            travel = self.case.key in BELOW or self.case.transitions[-1:] in (('down',), ('end',))
            previous, y = self.before['key'], self.before['y']
            selected, changes = [], []
            for t, (key, position, cap) in row['independent']:
                if key != previous:
                    previous, y = key, 0
                    selected.append(key)
                if position != y:
                    changes.append((t, key, y, position, cap))
                y = position
            row['required_tabs'] = required_tabs
            row['observed_tabs'] = selected
            row['required_source'] = source if travel else None
            row['shifts'] = changes
            row['wrong_motion'] = bool(any(not travel or key != source or new <= old
                                           for t, key, old, new, cap in changes))
            row['wrong_selection'] = selected != required_tabs[:len(selected)]
            row['ok'] &= (selected == required_tabs and bool(changes) == travel
                          and row['after']['key'] == destination and not row['wrong_motion'])
        row.update(overlay=self.panel, retired_ms=self.retired, release_ms=self.release,
                   answer_source=self.had_answer, answer_visible_ms=self.start_visible)
        # For an answer already in view the target outcome is the real
        # overlay. Do not invent a dispatch or count the pre-existing text.
        row['document_route'] = list(row['route'])
        row['document_times'] = list(row['times'])
        row['live_overlay'] = list(self.live)
        first = next((ms for ms, exposed, _ in self.live if exposed), self.start_visible)
        row['first_matching_answer'] = first
        if not self.case.transitions:
            row['ok'] &= bool(self.before['fact'] and row['after']['fact'] and first is None)
        if 'fact' in self.case.transitions:
            phrase = FACTS[FACT_KEY[self.case.key]][2]
            row['returned_sentence'] = ' '.join((message or '').split()) == phrase
            row['stable'] = bool(self.panel and all(self.panel[-1][1:])
                                 and self.panel[-1][0] >= 900 and row['returned_sentence']
                                 and self.start_visible is not None
                                 and self.start_visible - self.retired < 400
                                 and all(all(sample[1:]) for sample in self.panel
                                         if sample[0] >= 400))
            if self.case.key in VISIBLE:
                initial = self.before
                after = row['after']
                stable_source = bool(initial['fact'] and after['fact'] and row['verified']
                                     and not changes and not selected and not row['document_route']
                                     and row['independent'] and initial['key'] == after['key'] == 'home'
                                     and initial['y'] == after['y'] == 0
                                     and initial['order'] == after['order'])
                row['verified'] = stable_source
                checks = row['checks']
                exact_read = bool(len(checks) == 1 and len(checks[0]) >= 3
                                  and checks[0][1]
                                  and ' '.join((checks[0][2] or '').split()) == phrase)
                passive = bool(not self.attempted and not row['reviews'] and not row['sent']
                               and self.attempt_count == 0
                               and all(op == 'inspect' for _, op in self.executions))
                row['deliberate'] = bool(outcome == 'done' and self.had_answer and exact_read)
                row['ok'] = bool(clean and passive and stable_source and row['deliberate']
                                 and row['stable'] and first is not None)
                if first is not None and not row['document_route']:
                    row.update(route=['fact'], times=[first], early=first < row['speech_end'],
                               first_visible_ms=first-row['speech_end'],
                               last_visible_ms=first-row['speech_end'])
            else:
                checks = row['checks']
                exact_read = bool(checks and len(checks[-1]) >= 3 and checks[-1][1]
                                  and ' '.join((checks[-1][2] or '').split()) == phrase)
                row['ok'] &= (row['after']['fact'] and not self.before['fact']
                              and row['stable'] and self.had_answer and exact_read)
        elif self.had_answer:
            row['ok'] = False
        row['preparation'] = self.target.setup_checks
        row['initial_source'] = bool(self.target.prepared and self.before['first_pair']
                                     and self.before['percent'] == 0 and self.before['y'] == 0
                                     and (self.case.follows or self.before['key'] == 'home'))
        row['ok'] &= row['initial_source']
        row.update(chord=self.chord, releases=self.releases, between=self.between)
        expected = [(False, 1)] if self.case.key in HOLD else [(True, 0), (False, 1)]
        row['gesture_ok'] = bool(len(self.chord) == 2 and self.chord[0][1:] == (True, True)
                                 and self.chord[1][1:] == (False, False)
                                 and self.between == expected
                                 and self.release is not None and len(self.releases) == 1
                                 and self.releases[0] >= self.release >= row['speech_end'])
        row['ok'] &= bool(row['gesture_ok'] and row['independent']
                          and len(self.executions) == len(self.case.transitions))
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
        self.ctrl = 17
        self.held = False
        real = desk_ui.user
        runner = self

        class VirtualKey:
            # Patch only desk_ui's reference for the missed-release watchdog.
            # The target, actual keyboard and all other key states are untouched.
            def __getattr__(self, field):
                return getattr(real, field)

            def GetAsyncKeyState(self, key):
                if runner.held and key in (F8, runner.ctrl):
                    return 0x8000
                return real.GetAsyncKeyState(key)

        stack.enter_context(patch.object(desk_ui, 'user', VirtualKey()))
        active = desk_session.Window.active

        def scoped_window():
            from desk_access import Changed
            if not self.record or not self.record.target.focused():
                raise Changed()
            window = active()
            target = self.record.target
            if (window.hwnd, window.pid) != (target.hwnd, target.pid) or not target.focused():
                raise Changed()
            return window

        stack.enter_context(patch.object(desk_session.Window, 'active', staticmethod(scoped_window)))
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
        prefs = Choices(shortcuts=((F8, 2),), activation='tap', position='top')
        self.host = desktop.Host(self.app, source=self.feed, prefs=prefs,
                                 native=True, report=self.report, welcome=False)
        stack.callback(self.host.close)
        panel = self.host.panel
        actual_start = panel.start
        actual_release = panel.release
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
                r.attempt_count = s.sent
                r.retired = r.now()
            retire()

        def release():
            if self.record:
                self.record.releases.append(self.record.now())
            actual_release()

        panel.start = start
        panel.release = release
        self.host._retire = retirement
        if panel.persist or not panel.lock_sink:
            raise RuntimeError('Missing transient preferences or native WTS registration')
        self.wait(lambda: panel.state in ('ready', 'error'), 100)
        if not panel.enabled or panel.state != 'ready':
            raise RuntimeError('Resident models unavailable')
        self.engine = self.host.pool.engine

    def guarded(self, access, before, action, valid, active, **kwargs):
        self.record.executions.append((self.record.now(), action.op))
        return super().guarded(access, before, action, valid, active, **kwargs)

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

    def sample_live(self):
        # Use Qt on its owning thread only. No decisions or approvals are
        # supplied to the subject. Store numeric evidence and equality bits.
        r = self.record
        if r and not r.case.transitions and r.retired is None and not r.pending_answers:
            active = self.host.session
            if active is not None and getattr(active, 'answer', None):
                r.pending_answers.append(r.now())
        if not r or not r.target.fact or r.retired is not None:
            return
        ms = r.now()
        if ms - r.last_live_poll < 20:
            return
        r.last_live_poll = ms
        panel = self.host.panel
        phrase = FACTS[r.target.fact][2]
        stamp = r.target.paragraph()
        exposed = bool(stamp and panel.isVisible() and panel.windowHandle()
                       and panel.windowHandle().isExposed() and not panel.visibleRegion().isEmpty()
                       and panel.alpha >= .95 and panel.top and panel.scope is not None
                       and panel.lock_sink and len(self.ui._sinks) == 1
                       and ' '.join(panel.words.split()) == phrase
                       and stamp == r.target.paragraph())
        if exposed or r.live and r.live[-1][1]:
            r.live.append((r.now(), exposed, stamp))

    def wait(self, condition, seconds):
        end = time.monotonic()+seconds
        while not condition():
            if time.monotonic() > end:
                raise TimeoutError('Host did not settle')
            self.app.processEvents()
            self.sample_live()
            time.sleep(.007)

    def chord(self, *, ending=False):
        # All callbacks occur synchronously on the installed Qt thread.
        # No SendInput, no global state changes or physical input.
        panel, record = self.host.panel, self.record
        key = panel.key
        stamp = int(time.monotonic()*1000)
        hold = record.case.key in HOLD
        if not hold or not ending:
            key(self.ctrl, True, stamp)
            key(self.F8, True, stamp+5)
        if not hold or ending:
            first, last = ((self.F8, self.ctrl) if record.case.key in PRIMARY_FIRST
                           else (self.ctrl, self.F8))
            key(first, False, stamp+60)
            record.between.append((bool(panel.keys.listening), len(record.releases)))
            key(last, False, stamp+75)
        session = self.host.session
        active = bool(session and not session.done.is_set() and not session.released.is_set())
        record.chord.append((record.now(), bool(panel.keys.listening), active))

    def sample(self, r):
        panel = self.host.panel
        ms = r.now()
        phrase = FACTS.get(FACT_KEY.get(r.case.key), (None, None, None))[2]
        shown = bool(panel.isVisible() and panel.alpha >= .95 and panel.phase == 'done'
                     and panel.top and panel.windowHandle() and panel.windowHandle().isExposed()
                     and not panel.visibleRegion().isEmpty())
        equal = bool(phrase and ' '.join(panel.words.split()) == phrase)
        scoped = bool(panel.scope is not None and panel.lock_sink and len(self.ui._sinks) == 1)
        focus = r.target.focused()
        if phrase:
            focus = bool(focus and r.target.paragraph())
        if shown and equal and scoped and focus and r.start_visible is None:
            r.start_visible = ms
        entry = (round(ms-r.retired, 2), bool(shown), equal, scoped, focus)
        if not r.panel or entry[1:] != r.panel[-1][1:] or entry[0] >= 900:
            r.panel.append(entry)
        return entry[0] >= 900

    def run(self, record, *, keep_context):
        target, panel, host = record.target, self.host.panel, self.host
        if not record.case.follows:
            panel.interrupt()
        self.wait(lambda: not host.draining, 8)
        if (host.memory and not record.case.follows or not target.focused()
                or self.mic.called or host.session):
            raise RuntimeError('Unexpected initial state')
        mode = 'hold' if record.case.key in HOLD else 'tap'
        if (panel.persist or panel.keys.held or panel.keys.modifiers or panel.keys.listening
                or not panel.apply(replace(panel.prefs, activation=mode))):
            raise RuntimeError('Unexpected gesture state')
        self.record = record
        record.t0 = time.perf_counter_ns()
        self.armed = True
        self.held = record.case.key in HOLD
        self.chord()
        session = host.session
        if not session:
            raise RuntimeError('Activation failed')
        observe = threading.Thread(target=record.watch, args=(session,), daemon=True)
        observe.start()
        timeout = False
        try:
            self.wait(record.complete.is_set, len(record.audio[0])/32000+4)
            if self.held or host.session and not session.done.is_set() and not session.released.is_set():
                record.release = record.now()
                self.held = False
                self.chord(ending=True)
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
            if not keep_context:
                panel.interrupt()
            self.held = False
            self.record = None


def run(name, check=False):
    metadata = dict(source=c.initial, harness=digest(), packaged=True, decoder='desktop', native=True, wts=True,
                    test_executable=Path(sys.executable).name, activation='Ctrl+F8 tap/hold',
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
            if case.follows:
                continue
            browser, seed, document = scenario(case)
            if check and browser in tested:
                continue
            with temporary_profile() as root, ExitStack() as group:
                target = Browser(Path(root), browser, seed, document, FACT_KEY.get(case.key))
                group.callback(target.close)
                if check:
                    print(browser, target.observe())
                    tested.add(browser)
                    continue
                series = [case, *[later for later in CASES if later.follows == case.key]]
                prerequisite = False
                for index, request in enumerate(series):
                    pcm, details = audio[request.key]
                    if index and not prerequisite:
                        # Preserve the failed dependency. Never emulate a prior action
                        # or inject memory in order to start a follow-up.
                        row = dict(kind='dependency', ok=False, blocked_by=request.follows,
                                   route=[], early=False, peak_age_ms=None)
                    else:
                        record = Record(request, target, pcm)
                        row = runner.run(record, keep_context=index+1 < len(series))
                        if row.get('kind') == 'scope':
                            raise RuntimeError('Lost foreground')
                        prerequisite = row['ok']
                    row.update(case=asdict(request), browser=browser, seed=seed,
                               first_up='F8' if request.key in PRIMARY_FIRST else 'Ctrl',
                               activation='hold' if request.key in HOLD else 'tap',
                               clip_info=details, one_take=len(details) == 1)
                    rows.append(row)
                    with name.open('a', encoding='utf8') as file:
                        file.write(json.dumps(row, ensure_ascii=False, default=str) + '\n')
                runner.host.panel.interrupt()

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
    for mode in ('tap', 'hold'):
        describe(mode, [r for r in rows if r['activation'] == mode])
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
