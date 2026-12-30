"""Independent Windows trial coordinator. Input is synthetic PCM only."""
from __future__ import annotations

import argparse
from base64 import b64decode
from inspect import signature
from contextlib import contextmanager, ExitStack
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
os.environ.update(HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                  TRANSFORMERS_OFFLINE='1', FLM_DISABLE_UPDATE_CHECK='1')

from cases import CASES
from sea import FACT, PAGES, pages


def source_files(app):
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in (app / 'src').glob('*.py')
            if p.stem.startswith('desk_') or p.stem in (
                'focus', 'imperio_desktop', 'raw', 'next_child', 'next_uia', 'next_audio',
                'next_giga', 'next_relevance')}


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app', type=Path, default=ROOT, help='installation or development root')
    parser.add_argument('--seed', type=int, default=390127)
    parser.add_argument('--cases', nargs='+', choices=[case.key for case in CASES])
    parser.add_argument('--raw', action='store_true', help='use the original raw speech head')
    parser.add_argument('--check', action='store_true', help='imports only, no models, input or windows')
    return parser.parse_args()


if __name__ == '__main__':
    args = arguments()
    app = args.app.resolve(strict=True)
    python = app / '.local/py/python.exe'
    if Path(sys.executable).resolve() != python:
        # Keep the distribution's embedded interpreter, packages, DLL search
        # and src intact. Never prepend the development src to a package run.
        raise SystemExit(subprocess.call([python, '-I', '-B', '-X', 'utf8', '-X', 'faulthandler',
                                          Path(__file__).resolve(), *sys.argv[1:]], timeout=1200))
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise RuntimeError('Run the embedded interpreter with -I -B')
    if any(not Path(p).resolve().is_relative_to(app) for p in sys.path if Path(p).resolve() != HERE):
        raise RuntimeError('Unexpected import path')
    initial = source_files(app)

import comtypes
import pywin32_bootstrap
import win32api
import win32con
import win32event
import win32gui

from focus import owner, foreground, user
from next_child import keep_child_local
from next_uia import View, U
from observer import oracle
from trail import LAYERS, PATHS


@contextmanager
def trial_owner():
    mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        if win32api.GetLastError() == 183:
            raise RuntimeError('Another Imperio instance owns the input')
        yield
    finally:
        mutex.Close()


def build_audio():
    # The package intentionally contains no Piper, voice data or fixtures.
    data = subprocess.check_output([ROOT / '.local/py/python.exe', '-I', '-B', '-X', 'utf8',
                                    HERE / 'stimulus.py'], timeout=120)
    return {key: (b64decode(pcm, validate=True), first, end)
            for key, (pcm, first, end) in json.loads(data).items()}


def read_journal(path):
    if not path.is_file():
        return []
    with path.open('rb') as file:
        return [json.loads(line) for line in file if line.endswith(b'\n')]


class Fixture:
    """Control only the disposable process created for the current case group."""
    def __init__(self, kind, seed, root):
        self.kind = kind
        self.hwnd = self.proc = self.job = None
        self.original = user.GetForegroundWindow()
        if kind == 'q':
            self.log = root / 'changes.jsonl'
            command = [sys.executable, '-I', '-B', '-X', 'utf8', HERE / 'trail.py',
                       str(seed), str(self.log)]
        else:
            self.order, paths = pages(root, seed)
            command = [
                Path(os.environ['ProgramFiles']) / 'Google/Chrome/Application/chrome.exe',
                '--user-data-dir='+str(root / 'isolated'), '--disable-background-networking',
                '--disable-sync', '--disable-component-update', '--no-first-run',
                '--no-default-browser-check', '--disable-default-apps', '--disable-extensions',
                '--disable-background-mode', '--disable-quic', '--window-size=1120,700',
                '--disable-features=Translate,TranslateUI,MediaRouter,DialMediaRouteProvider,OptimizationHints',
                '--host-resolver-rules=MAP * ~NOTFOUND', '--proxy-server=http://127.0.0.1:1',
                '--proxy-bypass-list=<-loopback>', *[p.as_uri() for p in paths]]
        self.proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        self.pid = self.proc.pid
        try:
            self.job = keep_child_local(self.proc)
            self.setup()
        except BaseException:
            self.close()
            raise

    def setup(self):
        deadline = time.monotonic()+9
        while time.monotonic() < deadline and self.proc.poll() is None:
            if self.kind == 'q':
                ready = [e for e in read_journal(self.log) if e['event'] == 'ready']
                if ready and ready[-1]['pid'] == self.pid:
                    self.hwnd = ready[-1]['hwnd']
            else:
                options = []
                def collect(handle, _):
                    if (owner(handle) == self.pid and win32gui.IsWindowVisible(handle)
                            and win32gui.GetClassName(handle) == 'Chrome_WidgetWin_1'):
                        options.append(handle)
                win32gui.EnumWindows(collect, None)
                if len(options) == 1:
                    self.hwnd = options[0]
            if self.hwnd and owner(self.hwnd) == self.pid:
                if not self.focused() and user.GetForegroundWindow() == self.original:
                    try:
                        target = View(self.hwnd).api.ElementFromHandle(self.hwnd)
                        if user.GetForegroundWindow() == self.original and owner(self.hwnd) == self.pid:
                            target.SetFocus()
                    except Exception:
                        pass
                if self.focused() and (self.kind == 'q' or self.caption()):
                    break
            time.sleep(.05)
        if not self.focused():
            raise RuntimeError('Test target did not acquire foreground')
        time.sleep(.35)
        if self.kind == 'b':
            if not self.caption():
                raise RuntimeError('Missing position counter')
            if self.caption()[0] != 'home':
                # Set up a common starting state in our own window before any
                # activation. Test expectations are never passed to Session.
                view = View(self.hwnd)
                root = view.api.ElementFromHandle(self.hwnd)
                cond = view.api.CreatePropertyCondition(U.UIA_ControlTypePropertyId,
                                                        U.UIA_TabItemControlTypeId)
                rows = root.FindAllBuildCache(U.TreeScope_Descendants, cond, view.cache)
                first = [rows.GetElement(i) for i in range(rows.Length)
                         if PAGES['home'][0] in rows.GetElement(i).CurrentName]
                if len(first) != 1 or not self.focused():
                    raise RuntimeError('Could not establish start page')
                pattern = first[0].GetCurrentPattern(U.UIA_SelectionItemPatternId)
                if self.focused():
                    pattern.QueryInterface(U.IUIAutomationSelectionItemPattern).Select()
                time.sleep(.5)
            if self.observe()['key'] != 'home':
                raise RuntimeError('Wrong start page')

    def focused(self):
        return bool(self.hwnd and self.proc.poll() is None and foreground(self.hwnd, self.pid))

    def caption(self):
        if not self.focused():
            return None
        title = win32gui.GetWindowText(self.hwnd)
        for key in self.order:
            m = re.match(re.escape(PAGES[key][0])+r' · (\d+)/(\d+)\b', title)
            if m and self.focused():
                return key, int(m[1]), int(m[2])

    def observe(self):
        if not self.focused():
            raise RuntimeError('Own fixture lost focus')
        if self.kind == 'q':
            return read_journal(self.log)[-1]
        deadline = time.monotonic()+3
        while time.monotonic() < deadline:
            try:
                before = self.caption()
                # Reuse only the read-only UIA state. This fixture has no
                # browser debugging, page handles or CDP service.
                state = oracle(self)
                if (before and self.caption() == before and state.count == len(self.order)
                        and self.order[state.selected] == before[0] and before[2] > 0):
                    return dict(key=before[0], y=before[1], max_y=before[2], percent=state.percent,
                                fact=FACT in state.visible, count=state.count, order=self.order)
            except Exception:
                if not self.focused():
                    raise
            time.sleep(.08)
        raise RuntimeError('Independent tab and position observations disagree')

    def close(self):
        if self.hwnd and owner(self.hwnd) == self.pid and self.proc.poll() is None:
            try:
                win32gui.PostMessage(self.hwnd, win32con.WM_CLOSE, 0, 0)
                self.proc.wait(1.8)
            except (subprocess.TimeoutExpired, win32gui.error):
                pass
        if self.job:
            self.job.Close()
            self.job = None
        elif self.proc.poll() is None:
            self.proc.terminate()
        self.proc.wait(5)


@contextmanager
def fixture(kind, seed):
    with tempfile.TemporaryDirectory(prefix='ImperioIndependent-', ignore_cleanup_errors=True) as folder:
        instance = Fixture(kind, seed, Path(folder))
        try:
            yield instance
        finally:
            instance.close()


class Record:
    def __init__(self, case, target, audio):
        self.case, self.target, self.audio = case, target, audio
        self.before = target.observe()
        self.events = []
        self.captions = []
        self.ages = []
        self.lags = []
        self.stop = threading.Event()
        self.lost = False
        self.blocked = []
        self.reviews = []

    def now(self):
        return round((time.perf_counter_ns()-self.t0)/1e6, 2)

    def report(self, event, data):
        if event == 'audio' and isinstance(data, dict):
            self.ages.append(data['age_ms'])
        if event in ('sent', 'observed', 'speech', 'plan', 'fault', 'audio_fault') and not self.lost:
            self.events.append((self.now(), event, data))

    def watch(self, session):
        try:
            self._monitor(session)
        except Exception as exc:
            self.blocked.append(type(exc).__name__)
            self.lost = True
            session.cancel()

    def _monitor(self, session):
        # Validate all controls irrespective of the expected action. A wrong
        # target in this inert fixture is approved and must then fail scoring.
        legends = ('Показать условные знаки', 'Скрыть условные знаки')
        names = {*(f'{verb} «{name}»' for name in (*LAYERS.values(), *legends)
                   for verb in ('Переключить', 'Включить', 'Выключить')),
                 *(f'Выбрать «{name}»' for name in PATHS.values()),
                 'Нажать «Показать условные знаки»', 'Нажать «Скрыть условные знаки»'}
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
                accept = (self.target.kind == 'q' and app == session.window.app and description in names
                          and self.target.focused())
                self.reviews.append((self.now(), description if accept else 'refused', accept))
                if not accept:
                    self.blocked.append('Unrecognized approval request')
                send(accept)
            if self.target.kind == 'b':
                seen = self.target.caption()
                if seen and (not self.captions or self.captions[-1][1] != seen):
                    self.captions.append((self.now(), seen))
            self.stop.wait(.014)

    def pace(self, session):
        for i in range(0, len(self.audio[0]), 1280):
            due = (i+1280) / 32
            time.sleep(max(0, (due-self.now())/1000))
            if self.lost or session.done.is_set() or session.released.is_set():
                break
            self.lags.append(self.now()-due)
            session.feed(self.audio[0][i:i+1280])

    def result(self, outcome, message, timed_out):
        if self.lost or not self.target.focused():
            return dict(ok=False, failure='Observation interrupted', kind='scope', blocked=self.blocked)
        after = self.target.observe()
        transitions, seen, timing = [], [], []
        if self.target.kind == 'q':
            seen = [e for e in read_journal(self.target.log) if e['t'] >= self.t0]
            transitions = [e['transition'] for e in seen if e['event']=='change']
            settled = [e for e in seen if e['event']=='settle' and e['visible'] and e['active']]
            timing = [round((e['t']-self.t0)/1e6, 2) for e in settled]
            verified = [e['transition'] for e in settled] == transitions
            expected = {key:self.before[key] for key in ('checked', 'route', 'legend')}
            expected['checked'] = set(expected['checked'])
            for step in self.case.transitions:
                if step=='legend+':
                    expected['legend'] = True
                elif step.endswith('+'):
                    expected['checked'].add(step[:-1])
                elif step.endswith('-'):
                    expected['checked'].discard(step[:-1])
                else:
                    expected['route'] = step
            verified &= (set(after['checked']) == expected['checked'] and
                         after['route'] == expected['route'] and after['legend']==expected['legend'])
        else:
            verified = True
            last, position = self.before['key'], self.before['y']
            for ms, (tab, y, cap) in self.captions:
                if tab != last:
                    transitions.append(tab)
                    timing.append(ms)
                    last, position = tab, 0
                if y != position:
                    if 'fact' in self.case.transitions and y > position:
                        action = 'fact'
                    elif y == cap and y > position:
                        action = 'end'
                    else:
                        action = 'up' if y < position else 'down'
                    if transitions and transitions[-1]=='down' and action=='end':
                        transitions[-1] = 'end'
                        timing[-1] = ms
                    elif not transitions or transitions[-1] != action:
                        transitions.append(action)
                        timing.append(ms)
                    position = y
            verified &= after['key'] == last and position == after['y']
            if self.case.transitions[-1:] == ('end',):
                verified &= (after['y'] == after['max_y'] and
                             (after['percent'] is None or after['percent'] >= 99.9))
            if 'up' in self.case.transitions:
                verified &= 0 < after['y'] < self.before['y']
            if 'fact' in self.case.transitions:
                verified &= after['fact']
        sent = [data for _, event, data in self.events if event=='sent']
        checks = [data for _, event, data in self.events if event=='observed']
        faults = [name for _, name, _ in self.events if name in ('fault','audio_fault')]
        speech = [data for _, event, data in self.events if event=='speech' and data and data[0]]
        extra = max(0, len(sent)-len(self.case.transitions), len(transitions)-len(self.case.transitions))
        if self.case.transitions:
            deliberate = outcome=='done' and bool(sent) and len(checks) == len(sent) and all(c[1] for c in checks)
        else:
            deliberate = not sent and not checks and (
                outcome == 'error' and message in ('Уточни просьбу', 'Не нашёл однозначного совпадения',
                                                  'Несколько одинаковых вариантов') or
                outcome == 'idle' and next((tuple(data) for _, event, data in reversed(self.events)
                                            if event == 'plan'), ()) == ('stop',))
        first = timing[0] if timing else None
        full_audio = bool(self.ages and max(self.ages) <= 850 and len(self.ages) == len(self.lags)
                          and len(self.lags)*1280 == len(self.audio[0]))
        ok = bool(full_audio and verified and deliberate and speech and not extra and not faults
                  and not timed_out and not self.blocked and tuple(transitions) == self.case.transitions)
        return dict(ok=ok, before=self.before, after=after, outcome=outcome, message=message,
                    events=self.events, independent=seen if self.target.kind=='q' else self.captions,
                    full_audio=full_audio, frames=[len(self.audio[0])//1280, len(self.lags), len(self.ages)],
                    route=transitions, times=timing, verified=verified, deliberate=deliberate,
                    sent=sent, checks=checks, extra=extra, faults=faults, timeout=timed_out,
                    reviews=self.reviews, blocked=self.blocked,
                    speech_end=self.audio[2], first_end=self.audio[1],
                    pcm_sha256=sha256(self.audio[0]).hexdigest(), peak_age_ms=max(self.ages, default=None),
                    peak_lag_ms=max(self.lags, default=None),
                    first_visible_ms=first-self.audio[1] if first is not None else None,
                    last_visible_ms=timing[-1]-self.audio[2] if timing else None,
                    early=first is not None and first < self.audio[2])


class Direct:
    def __init__(self, stack, desktop):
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
        from next_giga import Worker
        from desk_engine import Engine
        from next_relevance import Retrieval
        from desk_intent import PRIME
        self.worker = Worker(desktop=True) if desktop else Worker()
        stack.callback(self.worker.close)
        self.engine = Engine()
        stack.callback(self.engine.close)
        import desk_resident
        self.retrieval = getattr(desk_resident, 'screen_models', Retrieval)()
        self.engine.prime(PRIME)

    def reject(self, *args, **kwargs):
        self.record.blocked.append('Window operation')
        raise InterruptedError('Out of test scope')

    def guarded(self, access, before, action, valid, active, **kwargs):
        from desk_access import Refused
        target = self.record.target
        safe = {'check', 'up', 'down', 'pageup', 'pagedown', 'bottom', 'top', 'inspect', 'reveal'}
        safe |= {'tab'} if target.kind == 'b' else {'choose', 'invoke', 'toggle'}
        if (action.op not in safe or not target.focused() or
                (before.window.pid, before.window.hwnd) != (target.pid, target.hwnd) or
                action.window is not None):
            self.record.blocked.append(action.op)
            raise Refused('Out of test scope')
        return self.original(access, before, action, lambda: valid() and target.focused(),
                             lambda: active() and target.focused(), **kwargs)

    def run(self, record, memory):
        from desk_session import Session, Window
        if not record.target.focused():
            raise RuntimeError('No fixture')
        bound = Window.active()
        if (bound.pid, bound.hwnd) != (record.target.pid, record.target.hwnd):
            raise RuntimeError('Test window mismatch')
        session = Session(bound, self.worker, lambda: (self.engine, self.retrieval),
                          memory=memory, report=record.report)
        self.record = record
        observe = threading.Thread(target=record.watch, args=(session,), daemon=True)
        record.t0 = time.perf_counter_ns()
        observe.start()
        try:
            session.begin()
            record.pace(session)
            session.release()
            timeout = not session.done.wait(25)
            if timeout:
                session.cancel()
            time.sleep(.72)
            record.stop.set()
            observe.join(2)
            if observe.is_alive():
                raise RuntimeError('Missing observer completion')
            return record.result(session.outcome, session.message, timeout), session.memory
        finally:
            record.stop.set()
            session.cancel()
            session.join()
            observe.join(2)
            self.engine.forget()


def run(selected, desktop, file):
    with trial_owner(), ExitStack() as stack:
        stimulus = build_audio()
        engine = Direct(stack, desktop)
        passed, memory = set(), None
        group = stack.enter_context(ExitStack())
        for case in selected:
            if not case.follows:
                seed = args.seed + CASES.index(case)
            row = dict(case=asdict(case), seed=seed)
            try:
                if case.follows and case.follows not in passed:
                    row.update(ok=False, kind='dependency', failure=case.follows)
                else:
                    if not case.follows:
                        group.close()
                        target = group.enter_context(fixture(case.key[0], seed))
                        memory = None
                    record = Record(case, target, stimulus[case.key])
                    result, memory = engine.run(record, memory)
                    row.update(result)
                    if row['ok']:
                        passed.add(case.key)
            except Exception as exc:
                row.update(ok=False, kind='infrastructure', failure=type(exc).__name__,
                           trace=[(Path(t.filename).name, t.lineno) for t in traceback.extract_tb(exc.__traceback__)])
            with file.open('a', encoding='utf8') as log:
                log.write(json.dumps(row, ensure_ascii=False, default=str)+'\n')
            print(case.key, row['ok'], row.get('kind', row.get('outcome')), row.get('faults'),
                  row.get('extra'), row.get('early'), row.get('peak_age_ms'), flush=True)
            if row.get('kind') in ('scope', 'infrastructure'):
                break
        print('Passed', len(passed), 'of', len(selected), flush=True)
        return len(passed) == len(selected)


def verify_imports():
    import desk_access, desk_actions, desk_ground, desk_windows, desk_session, desk_engine
    from next_giga import Worker
    from next_relevance import Retrieval
    from desk_intent import PRIME

    hooks = (desk_actions.execute, desk_actions.new_tab, desk_windows.inventory, desk_windows.operate,
             desk_windows.launch, desk_ground.inventory, desk_session.execute)
    if not all(map(callable, hooks)):
        raise RuntimeError('Missing isolation hooks')
    for name, module in tuple(sys.modules.items()):
        if name.startswith(('desk_', 'next_')) or name in ('focus', 'raw'):
            if Path(module.__file__).resolve() != app/'src'/f'{name}.py':
                raise RuntimeError(f'Untrusted module location for {name}')
    if source_files(app) != initial:
        raise RuntimeError('Runtime changed during test')
    return 'desktop' in signature(Worker).parameters


def main():
    desktop = verify_imports() and not args.raw
    mode = 'desktop' if desktop else 'raw'
    print('Runtime', app, 'decoder', mode, flush=True)
    if args.check:
        return 0
    keys = set(args.cases or (case.key for case in CASES))
    for case in reversed(CASES):
        if case.key in keys and case.follows:
            keys.add(case.follows)
    selected = [case for case in CASES if case.key in keys]
    folder = ROOT / '.local/independent'
    folder.mkdir(exist_ok=True)
    file = folder / f'trial-{time.time_ns()}.jsonl'
    print(file, flush=True)
    manifest = file.with_suffix('.manifest.json')
    metadata = dict(seed=args.seed, decoder=mode, cases=[case.key for case in selected],
                    packaged=app != ROOT, source=initial,
                    harness={p.name: sha256(p.read_bytes()).hexdigest() for p in HERE.glob('*.py')},
                    complete=False)
    manifest.write_text(json.dumps(metadata, indent=2), encoding='utf8')
    success = run(selected, desktop, file)
    verify_imports()
    if metadata['harness'] != {p.name: sha256(p.read_bytes()).hexdigest() for p in HERE.glob('*.py')}:
        raise RuntimeError('Harness changed during test')
    metadata.update(complete=len(file.read_bytes().splitlines()) == len(selected),
                    passed=success, sha256=sha256(file.read_bytes()).hexdigest())
    manifest.write_text(json.dumps(metadata, indent=2), encoding='utf8')
    return 0 if success else 1


if __name__ == '__main__':
    raise SystemExit(main())
