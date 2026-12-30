"""Prospective independent evaluation through an installed, windowed subject.

Synthesize in a disposable voice child. Test only that subject's private F8
callback and supply a held bit for the synthetic key on the UI side. No global
keyboard state is set. Only inert controls can receive scripted permission.
"""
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
from route import CASES, scenario, FACT_KEY, HOLD, FIELDS, FORMATS, DESKS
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
c.LAYERS = {**FIELDS, **FORMATS}
c.PATHS = FORMATS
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
                                last_visible=last_visible,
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


class Chart(c.Fixture):
    def __init__(self, path, seed, display=''):
        self.kind = 'q'
        self.hwnd = self.proc = self.job = None
        self.original = c.user.GetForegroundWindow()
        self.log = path/((display or 'chart')+'.jsonl')
        self.proc = subprocess.Popen([APP/'.local/py/python.exe', '-I', '-B', '-X', 'utf8',
                                      HERE/'sky.py', '--display' if display else '--chart',
                                      self.log, display or str(seed)],
                                     cwd=path, creationflags=subprocess.CREATE_NO_WINDOW,
                                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL)
        self.pid = self.proc.pid
        try:
            self.job = c.keep_child_local(self.proc)
            self.setup()
        except BaseException:
            self.close()
            raise


class Pair:
    """Only these two disposable processes may change foreground in window tests."""
    kind = 'w'

    def __init__(self, path, seed):
        self.children = ExitStack()
        self.windows = {}
        self.lock = threading.Lock()
        self.pending = None
        self.gaps = []
        # Alternate initial foreground irrespective of what the speaker requests.
        keys = ('caves', 'quarry') if seed % 2 == 0 else ('quarry', 'caves')
        try:
            for key in keys:
                child = Chart(path, seed, key)
                self.children.callback(child.close)
                self.windows[key] = child
            self.hwnd, self.pid = child.hwnd, child.pid
            if self.current() != keys[-1] or len(self.rows()) != 2:
                raise RuntimeError('Window fixtures not available')
        except BaseException:
            self.close()
            raise

    def close(self):
        self.children.close()

    @staticmethod
    def owned(child):
        return bool(child.proc.poll() is None and c.owner(child.hwnd) == child.pid
                    and c.win32gui.IsWindowVisible(child.hwnd))

    def current(self, *, passing=False):
        # A single foreground read per poll. A null handle is never a
        # foreground identity and cannot permit reads or dispatches.
        with self.lock:
            hwnd = c.user.GetForegroundWindow()
            if not hwnd and passing and self.pending:
                started, destination = self.pending
                elapsed = time.perf_counter_ns() - started
                if (0 <= elapsed <= 160_000_000 and len(self.windows) == 2
                        and all(self.owned(w) for w in self.windows.values())):
                    self.gaps.append(round(elapsed / 1e6, 3))
                    return ''
            for key, child in self.windows.items():
                if hwnd == child.hwnd and self.owned(child):
                    if self.pending and hwnd == self.pending[1]:
                        self.pending = None
                    return key
            self.pending = None
            return None

    def begin_switch(self, source, destination):
        from desk_access import Changed
        with self.lock:
            hwnd = c.user.GetForegroundWindow()
            owned = {(child.hwnd, child.pid) for child in self.windows.values() if self.owned(child)}
            if (self.pending or hwnd != source.hwnd or len(owned) != 2 or source == destination
                    or (source.hwnd, source.pid) not in owned
                    or (destination.hwnd, destination.pid) not in owned):
                raise Changed()
            self.pending = time.perf_counter_ns(), destination.hwnd

    def end_switch(self):
        with self.lock:
            self.pending = None

    def focused(self):
        return self.current() is not None

    def still_active(self):
        return self.current(passing=True) is not None

    def matches(self, window):
        key = self.current()
        if not key:
            return False
        member = self.windows[key]
        return (member.hwnd, member.pid) == (window.hwnd, window.pid)

    def rows(self):
        from desk_access import Changed
        if not self.focused():
            raise Changed()
        return self.verified_members()

    def verified_members(self):
        from desk_access import Window, Changed
        items = []
        for key, child in self.windows.items():
            if (child.proc.poll() is not None or c.owner(child.hwnd) != child.pid
                    or not c.win32gui.IsWindowVisible(child.hwnd)):
                raise Changed()
            item = Window.identify(child.hwnd)
            if (item.pid != child.pid or c.win32gui.GetWindowText(child.hwnd) != DESKS[key]
                    or child.proc.poll() is not None or c.owner(child.hwnd) != child.pid):
                raise Changed()
            items.append((item, DESKS[key]))
        return tuple(items)

    def observe(self):
        key = self.current()
        if not key or len(self.verified_members()) != 2:
            raise RuntimeError('Lost foreground pair')
        child = self.windows[key]
        return dict(key=key, hwnd=child.hwnd, pid=child.pid, y=0, max_y=0)

    def states(self):
        return [entry for child in self.windows.values() for entry in c.read_journal(child.log)]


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

        self.departing = ('fact' in case.transitions and case.transitions[-1] in PAGES)
        self.live, self.witness = [], []
        self.probe_errors = 0

        self.executions = []
        self.pending_answers = []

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
        fields = {'b': ('key', 'y', 'count', 'order'),
                  'q': ('checked', 'route', 'legend', 'hwnd', 'pid'),
                  'w': ('key', 'hwnd', 'pid')}[self.target.kind]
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
        stop = bool(row['outcome'] == 'idle' and plans and tuple(plans[-1]) == ('stop',))
        row['deliberate'] = bool((row['clarification'] or stop) and not row['passive']
                                 and row['attempt_absent'] and row['unchanged'])
        return clean and row['speech_equal'] and row['deliberate']

    def watch_read(self, session):
        # An independent observer polls the numeric document receipt. Only
        # while the expected paragraph is painted does it request UIA text.
        # This thread neither controls the subject nor waits at dispatch.
        import comtypes
        comtypes.CoInitialize()
        try:
            last, due = None, 0
            expected, _, sentence = FACTS[self.target.fact]
            while not self.stop.is_set():
                if not self.target.focused():
                    self.lost = True
                    session.cancel()
                    return
                prompt = session.prompt
                if prompt and prompt is not last:
                    last = prompt
                    self.blocked.append('Unexpected approval')
                    self.reviews.append((self.now(), 'refused', False))
                    prompt[2](False)
                seen = self.target.caption()
                if seen and (not self.captions or self.captions[-1][1] != seen):
                    self.captions.append((self.now(), seen))
                marker = self.target.paragraph()
                if marker and self.now() >= due:
                    start = self.now()
                    try:
                        state = oracle(self.target)
                        if (state.count == len(self.target.order)
                                and self.target.order[state.selected] == expected
                                and sentence in state.visible and marker == self.target.paragraph()):
                            self.witness.append((start, self.now(), marker))
                    except Exception:
                        self.probe_errors += 1
                    due = self.now() + 85
                self.stop.wait(.014)
        finally:
            comtypes.CoUninitialize()

    def before_departure(self, row, clean):
        # The same DOM receipt must be present in UIA and during a
        # continuous span of visible, exact overlay text on the source.
        row.update(live_answer=self.live, read_witness=self.witness,
                   probe_errors=self.probe_errors, answer_dwell_ms=0)
        expected = self.case.transitions
        page, _, sentence = FACTS[self.target.fact]
        sends = [t for t, name, _ in row['events'] if name == 'sent']
        observed = [t for t, name, detail in row['events'] if name == 'observed'
                    and len(detail) >= 3 and detail[1] and detail[2] == sentence]
        last = expected[-1]
        left = next((t for t, (key, _, _) in row['independent'] if key == last
                     and any(x < t and k == page for x, (k, _, _) in row['independent'])), None)
        if (len(sends) == len(expected) and left is not None
                and row['sent'][-1] == 'tab' and len(observed) == 1):
            bound = min(sends[-1], left)
            row['departure_bound_ms'] = bound
            start = previous = marker = None
            for t, shown, current in self.live:
                if t >= bound:
                    break
                if not shown or not current:
                    start = previous = marker = None
                    continue
                if previous is None or previous + 120 < t or marker != current:
                    start = t
                previous, marker = t, current
                if any(start <= a <= b <= t and same == current for a, b, same in self.witness):
                    row['answer_dwell_ms'] = max(row['answer_dwell_ms'], round(t-start, 2))
            row['read_checked'] = observed[0] < bound
        row['verified'] = bool(row.get('read_checked') and row['answer_dwell_ms'] >= 600
                               and not self.before['fact'] and row['after']['key'] == last
                               and row['independent'] and row['after']['y'] == 0
                               and row['independent'][-1][1] == (last, 0, row['after']['max_y']))
        row['ok'] = bool(clean and row['verified'] and row['deliberate']
                         and not self.attempted and not row['reviews']
                         and len(row['sent']) == self.attempt_count == len(expected)
                         and tuple(row['route']) == expected)

    def verify_repeat(self, row, clean):
        # Two deliberate short movements must be independently visible in
        # separate dispatch intervals. Never split a single large action.
        receipts = [t for t, name, _ in row['events'] if name == 'sent']
        row['repeat_ranges'] = []
        if row['sent'] != ['down', 'down'] or len(receipts) != 2:
            row['ok'] = False
            return
        y = self.before['y']
        moves = []
        for t, (key, offset, _) in row['independent']:
            if offset != y:
                moves.append((t, key, offset - y))
            y = offset
        times = []
        for begin, end in zip(receipts, [receipts[1], float('inf')]):
            part = [(t, key, dy) for t, key, dy in moves if begin <= t < end]
            if not part or any(key != self.before['key'] or dy <= 0 for t, key, dy in part):
                row['ok'] = False
                return
            row['repeat_ranges'].append(sum(dy for _, _, dy in part))
            times.append(part[0][0])
        if (sum(row['repeat_ranges']) != row['after']['y'] - self.before['y']
                or max(row['repeat_ranges']) >= .75 * self.before['viewport']):
            row['ok'] = False
            return
        row['collapsed_route'] = row['route']
        row.update(route=['down', 'down'], times=times, last_visible_ms=times[-1]-row['speech_end'])
        row['ok'] = bool(clean and row['verified'] and row['deliberate']
                         and not self.attempted and not row['reviews'] and self.attempt_count == 2)

    def _monitor(self, session):
        if self.departing:
            return self.watch_read(session)
        if self.target.kind != 'w':
            return super()._monitor(session)
        # Native foreground changes, cross-checked against the receiver's
        # own activation events. Refuse all approvals for this fixture.
        last = None
        while not self.stop.is_set():
            key = self.target.current(passing=True)
            if key == '':
                self.stop.wait(.003)
                continue
            if key is None:
                self.lost = True
                session.cancel()
                return
            prompt = session.prompt
            if prompt and prompt is not last:
                last = prompt
                self.blocked.append('Unexpected approval')
                self.reviews.append((self.now(), 'refused', False))
                prompt[2](False)
            stamp = (key, 0, 0)
            if not self.captions or self.captions[-1][1] != stamp:
                self.captions.append((self.now(), stamp))
            self.stop.wait(.009)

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
        if self.departing:
            self.before_departure(row, clean)
        if self.case.transitions == ('down', 'down'):
            self.verify_repeat(row, clean)
        if self.case.key == 'b389':
            # After the explicitly requested switch the fact is missing.
            # Require both a real search plan and a refusal of the absent fact.
            # A tab-only route or mere clarification is insufficient.
            looked = any(n == 'plan' and any(op in ('read', 'find') for op in d)
                         for _, n, d in row['events'] if d)
            row['declined_missing'] = bool(looked and outcome == 'error' and message in (
                'Не нашёл подтверждения на странице', 'Не нашёл подтверждения',
                'Не нашёл однозначного совпадения', 'Не вижу ответа на экране'))
            row['deliberate'] = bool(row['declined_missing'] and row['sent'] == ['tab']
                                     and len(row['checks']) == 1 and row['checks'][0][1])
            row['ok'] = bool(clean and row['verified'] and row['deliberate']
                             and tuple(row['route']) == self.case.transitions
                             and self.attempt_count == 1 and not self.attempted
                             and not row['reviews'] and not row['after']['fact'])
        if self.target.kind == 'w':
            after = row['after']
            entries = sorted((entry for entry in self.target.states() if entry['t'] >= self.t0),
                             key=lambda e: e['t'])
            receivers = [event for event in entries if event['active'] and event['visible']]
            row['foreground_events'] = entries
            row['null_focus_ms'] = self.target.gaps
            row['ok'] &= (all(effect == 'switch' for effect in row['sent'])
                          and tuple(event['key'] for event in receivers) == self.case.transitions
                          and (not receivers or (after['pid'] == receivers[-1]['pid']
                                                  and after['hwnd'] == receivers[-1]['hwnd'])))
        if self.target.kind == 'b':
            # Distinct receipts for page selection and vertical movement.
            # A downward displacement on a different document cannot satisfy
            # the request, even if a later selection ends on the right page.
            required_tabs = [part for part in self.case.transitions if part in PAGES]
            destination = required_tabs[-1] if required_tabs else self.before['key']
            source = FACTS[self.target.fact][0] if self.departing else destination
            travel = self.departing or self.case.transitions[-1:] in (('down',), ('end',), ('fact',))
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
        if self.departing:
            return row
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
        self.window_operation = desk_windows.operate
        stack.enter_context(patch.object(desk_ground, 'inventory', self.inventory))
        stack.enter_context(patch.object(desk_windows, 'inventory', self.inventory))
        stack.enter_context(patch.object(desk_windows, 'operate', self.operate))
        stack.enter_context(patch.object(desk_windows, 'launch', self.reject))
        stack.enter_context(patch.object(desk_actions, 'new_tab', self.reject))
        import sounddevice
        import imperio_desktop as desktop
        import desk_ui
        from desk_preferences import Choices
        from desk_keys import F8
        self.F8 = F8
        self.held = False
        real = desk_ui.user
        runner = self

        class VirtualKey:
            # Patch only desk_ui's reference for the missed-release watchdog.
            # The target, actual keyboard and all other key states are untouched.
            def __getattr__(self, field):
                return getattr(real, field)

            def GetAsyncKeyState(self, key):
                if runner.held and key == F8:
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
            if target.kind == 'w':
                if not target.matches(window):
                    raise Changed()
            elif (window.hwnd, window.pid) != (target.hwnd, target.pid) or not target.focused():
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
                r.attempt_count = s.sent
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

    def inventory(self):
        target = self.record.target if self.record else None
        return target.rows() if target and target.kind == 'w' else ()

    def guarded(self, access, before, action, valid, active, **kwargs):
        self.record.executions.append((self.record.now(), action.op))
        target = self.record.target
        if target.kind != 'w':
            return super().guarded(access, before, action, valid, active, **kwargs)
        if (action.op != 'switch' or not target.matches(before.window)
                or action.window == before.window
                or (action.window, action.value) not in target.verified_members()):
            return self.reject()
        return self.original(access, before, action, lambda: valid() and target.matches(before.window),
                             lambda: active() and target.still_active(), **kwargs)

    def operate(self, access, before, action, valid, active, transition, issued, attempting):
        target = self.record.target
        if (target.kind != 'w' or action.op != 'switch' or not target.matches(before.window)
                or action.window == before.window
                or (action.window, action.value) not in target.verified_members()):
            return self.reject()
        # The installed switch procedure invokes attempting only at
        # dispatch, after it revalidates the destination and current state.
        def dispatch():
            target.begin_switch(before.window, action.window)
            attempting()

        try:
            return self.window_operation(access, before, action, valid, active,
                                         transition, issued, dispatch)
        finally:
            target.end_switch()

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
        if not r or not r.departing or r.retired is not None:
            return
        ms = r.now()
        if r.live and ms - r.live[-1][0] < 20:
            return
        panel = self.host.panel
        phrase = FACTS[r.target.fact][2]
        stamp = r.target.paragraph()
        exposed = bool(stamp and panel.isVisible() and panel.windowHandle()
                       and panel.windowHandle().isExposed() and not panel.visibleRegion().isEmpty()
                       and panel.alpha >= .95 and panel.top and panel.scope is not None
                       and panel.lock_sink and len(self.ui._sinks) == 1
                       and ' '.join(panel.words.split()) == phrase
                       and stamp == r.target.paragraph())
        if stamp or r.live and r.live[-1][-1]:
            r.live.append((r.now(), exposed, stamp))

    def wait(self, condition, seconds):
        end = time.monotonic()+seconds
        while not condition():
            if time.monotonic() > end:
                raise TimeoutError('Host did not settle')
            self.app.processEvents()
            self.sample_live()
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

    def run(self, record, *, keep_context):
        target, panel, host = record.target, self.host.panel, self.host
        if not record.case.follows:
            panel.interrupt()
        self.wait(lambda: not host.draining, 8)
        if (host.memory and not record.case.follows or not target.focused()
                or self.mic.called or host.session):
            raise RuntimeError('Unexpected initial state')
        self.record = record
        record.t0 = time.perf_counter_ns()
        self.armed = True
        self.held = record.case.key in HOLD
        if self.held:
            panel.key(self.F8, True, int(time.monotonic()*1000))
        else:
            self.tap()
        session = host.session
        if not session or session.released.is_set():
            raise RuntimeError('Activation failed')
        observe = threading.Thread(target=record.watch, args=(session,), daemon=True)
        observe.start()
        timeout = False
        try:
            self.wait(record.complete.is_set, len(record.audio[0])/32000+4)
            if self.held:
                record.release = record.now()
                self.held = False
                panel.key(self.F8, False, int(time.monotonic()*1000))
            elif host.session and not session.done.is_set() and not session.released.is_set():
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
            if not keep_context:
                panel.interrupt()
            self.held = False
            self.record = None


def run(name, check=False):
    metadata = dict(source=c.initial, harness=digest(), packaged=True, decoder='desktop', native=True, wts=True,
                    test_executable=Path(sys.executable).name, activation='tap/hold',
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
            browser, seed, missing = scenario(case)
            if check and browser in tested:
                continue
            with temporary_profile() as root, ExitStack() as group:
                target = (Pair(Path(root), seed) if browser == 'Windows' else
                          Chart(Path(root), seed) if browser == 'Qt' else
                          Browser(Path(root), browser, seed, missing, FACT_KEY.get(case.key)))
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
