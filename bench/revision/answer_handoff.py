"""Probe the window between the final UIA answer check and overlay presentation.

Run with the checkout's .local/py/python.exe -I -B -X utf8 or the installed
private interpreter and --installed. Requires exclusive use of the desktop.
The model pool and audio source are fixtures. The session, host GUI timer,
subscription, native notification, tab selection and overlay are real.
Only the fixture selects a tab. No physical input or microphone is needed.
"""
import argparse
from contextlib import contextmanager, ExitStack
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
from queue import Queue
import sys
from threading import Event, get_ident
from time import monotonic as clock, sleep
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[2]
QUESTION = 'Во сколько начинается смена?'
FIRST = 'Смена начинается в девять утра.'
SECOND = 'Смена начинается в четыре дня.'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


class FixturePool:
    """Return one sealed question and pick its answer from actual UIA candidates."""
    def __init__(self):
        self.worker = self.engine = self
        self.proc = SimpleNamespace(poll=lambda: None)
        self.status = Queue()

    def request(self, load, backend):
        self.status.put(('asr', ''))
        self.status.put(('ready', 'CPU'))

    def available(self):
        return True

    def need(self, cancelled):
        return self, None

    @contextmanager
    def decoding(self, done, report):
        yield lambda: self

    def feed(self, pcm):
        return QUESTION if pcm is None else ''

    def ask(self, prompt, limit, *, current, grammar, **options):
        from desk_intent import BROWSER_RULE, INQUIRY, BYLINE, LINE_PROOF
        require(current() and QUESTION in prompt, 'Unexpected model request')
        if prompt.startswith((BYLINE,LINE_PROOF)) and grammar == 'root ::= "A" | "B"' and limit==1:
            require((FIRST in prompt) == prompt.startswith(LINE_PROOF), 'Unexpected source or answer')
            return 'A'
        if prompt.startswith(INQUIRY) and grammar == 'root ::= "A" | "B"' and limit == 1:
            return 'A'
        if options.get('attribution') and grammar == 'root ::= "A" | "B"':
            return 'A'
        if grammar == BROWSER_RULE:
            return '["Read"]'
        if grammar == 'root ::= "YES" | "NO"':
            return 'YES'
        if grammar == 'root ::= "HERE" | "SOURCE"':
            return 'HERE'
        answer = json.dumps(FIRST, ensure_ascii=False)
        if prompt.endswith('Passage number:'):
            index, = [line.partition('.')[0] for line in prompt.splitlines()
                      if line.partition('. ')[2] == answer]
            require(index.isdecimal(), 'No fixture passage')
            return index
        if grammar == 'root ::= "yes" | "no"' and prompt.endswith(answer):
            return 'yes'
        raise RuntimeError('Unexpected fixture decision')

    def erase(self, *args):
        pass

    cancel = interrupt = close = prepare = erase


def pulse(session):
    # One synthetic ingress packet to exercise the normal seal and retirement.
    session.feed(b'\x00\x01'*640)
    session.release()


def run(app, browser, desktop, ui, subject):
    import ctypes
    from desk_access import Access
    from desk_keys import Device, F8, user
    from desk_preferences import Choices
    import sounddevice

    def registrations():
        # Current process only. Count registrations, never read keystrokes.
        n = ctypes.c_uint(32)
        devices = (Device * n.value)()
        count = user.GetRegisteredRawInputDevices(devices, ctypes.byref(n), ctypes.sizeof(Device))
        require(0 <= count <= len(devices), 'Cannot query raw input registration')
        return {d.usage for d in devices[:count] if d.page == 1 and d.usage in (2, 6)}

    require(not registrations(), 'Another input sink')

    window = browser.window
    require(window.browser and (window.pid, window.hwnd) == (browser.pid, browser.hwnd),
            'Unexpected fixture window')
    access = Access()  # The external observer owns its own GUI-thread COM references.
    gui = get_ident()
    attempts, issued, callbacks = [], [], []

    def spin(ready, timeout=5):
        until = clock()+timeout
        while True:
            app.processEvents()
            require(window.valid(), 'Fixture lost focus')
            if ready():
                return
            require(clock() < until, 'Timed out waiting for '+ready.__name__)
            sleep(.006)

    def snapshot():
        scene = access.snapshot(window)
        if (scene.selected and len(scene.tabs) == 2 and len(scene.documents) == 1
                and not scene.private and not scene.incomplete
                and all(t.name.startswith(browser.names[0]+' · 0/0') for t in scene.tabs)):
            return scene

    def visible(scene, name):
        return scene and any(i.visible and i.role == 'Text' and i.name == name for i in scene.body)

    def prepared():
        return visible(snapshot(), FIRST)

    spin(prepared)
    initial = snapshot()
    caption = browser.title()
    require(visible(initial, FIRST) and not visible(initial, SECOND)
            and caption.startswith(browser.names[0]+' · 0/0'), 'Missing initial page')

    class ScopedHost(desktop.Host):
        allowed = False

        def start(self):
            if not self.allowed or not window.valid():
                return False
            self.allowed = False
            return super().start()

    def report(event, data):
        if event in ('sent', 'fault', 'audio_fault'):
            issued.append(event)

    execute = subject.execute
    def inspect_only(client, before, action, *args, **kwargs):
        require(window.valid() and before.window == window and action.op == 'inspect'
                and action.item and action.item.visible and action.item.name == FIRST
                and action.item in before.body, 'Unexpected application action')
        attempts.append(action.op)
        return execute(client, before, action, *args, **kwargs)

    def exercise(changed):
        verified, proceed, checking = Event(), Event(), Event()
        submits, invalidated, presented, finished = [], [], [], []
        diagnostics = []
        end = subject.Session._end
        deny = subject.Refused.__init__

        def capture_end(s):
            diagnostics.append(('end', s.outcome, bool(s.answer), bool(s.draft),
                                bool(s.scene), s.count, s.sent, s.flushed.is_set(),
                                s.speech.lost_guard))
            return end(s)

        def capture_denial(error, *args, **kw):
            frame = sys._getframe(1)
            if frame.f_code.co_name == '__init__':
                frame = frame.f_back
            diagnostics.append((type(error).__name__, Path(frame.f_code.co_filename).name,
                                frame.f_code.co_name, frame.f_lineno))
            return deny(error, *args, **kw)

        verify = subject.Session._verify_answer
        submit = subject.Session._submit
        finish = host._finish
        notice = ui._changed
        present = panel.present

        def observe_submit(s, *args, **kwargs):
            if checking.is_set():
                submits.append(s.answer_armed.is_set() and get_ident() != gui)
            return submit(s, *args, **kwargs)

        def hold(s, bound):
            checking.set()
            try:
                verify(s, bound)
            finally:
                checking.clear()
            verified.set()
            # Only the decision worker pauses. Never wait here on the GUI thread.
            require(get_ident() != gui and proceed.wait(10), 'Handoff barrier expired')

        @ui._notice
        def observe_event(handle, event, hwnd, obj, child, thread, tick):
            sink = ui._sinks.get(handle)
            watched = sink and sink.hwnd == window.hwnd and not sink.stale
            notice(handle, event, hwnd, obj, child, thread, tick)
            if watched and sink.stale:
                invalidated.append((handle, event, get_ident() == gui))

        def observe_finish(s):
            finished.append((s.outcome, s.message == FIRST, s.sent))
            return finish(s)

        def observe_present(phase, text, *args, **kwargs):
            if FIRST in text:
                presented.append((phase, kwargs.get('scope')))
            return present(phase, text, *args, **kwargs)

        require(not ui._sinks and not host.armed and not host.session and not host.draining
                and not panel.scope and not panel.words and not panel.isVisible()
                and not host.memory and browser.title() == caption, 'Unclean trial start')
        with ExitStack() as stack:
            callbacks.append(observe_event)  # Keep native callback addresses live until shutdown.
            stack.enter_context(patch.object(subject.Refused, '__init__', capture_denial))
            stack.enter_context(patch.object(subject.Session, '_end', capture_end))
            stack.enter_context(patch.object(subject.Session, '_submit', observe_submit))
            stack.enter_context(patch.object(subject.Session, '_verify_answer', hold))
            stack.enter_context(patch.object(host, '_finish', observe_finish))
            stack.enter_context(patch.object(panel, 'present', observe_present))
            stack.enter_context(patch.object(ui, '_changed', observe_event))
            # Close any surviving subscription before releasing its ctypes callback.
            stack.callback(panel.interrupt)
            stack.callback(host.cancel)
            stack.callback(proceed.set)
            host.allowed = True
            panel.key(F8, True, 1000)
            panel.key(F8, False, 1070)
            s = host.session
            require(s and s.window == window and s.before_answer, 'No native session')
            spin(lambda: verified.is_set() or s.done.is_set())
            require(verified.is_set() and submits == [True] and not s.done.is_set()
                    and host.armed and host.armed[0] is s.answer,
                    f'No prearmed final verification, submits={submits}, events={issued}, '
                    f'switch={changed}, diagnostics={diagnostics[-12:]}')
            scope = host.armed[1]
            handle = scope.handle
            require(handle and ui._sinks == {handle: scope} and scope() and not presented
                    and not invalidated and browser.title() == caption, 'Unexpected early display or invalidation')
            if changed:
                scene = snapshot()
                require(visible(scene, FIRST) and scene.selected.uid == initial.selected.uid,
                        'Current fixture changed before selection')
                other, = [t for t in scene.tabs if not t.selected]
                select = access.pattern(other, 'SelectionItem').Select
                require(window.valid() and browser.title() == caption and not scope.stale, 'Selection lost scope')
                select()

                def switched():
                    now = snapshot()
                    return (visible(now, SECOND) and not visible(now, FIRST)
                            and now.selected.uid == other.uid and scope.stale)

                spin(switched)
                require(len(invalidated) == 1 and invalidated[0][0] == handle and invalidated[0][2]
                        and browser.title() == caption and not s.done.is_set()
                        and not presented, 'Missing same-caption notification during handoff')
            proceed.set()
            spin(lambda: host.session is None and not host.draining)
            require(finished == [('done', True, 0)] and host.armed is None
                    and browser.title() == caption and not issued, 'Did not reach the native handoff')
            if changed:
                require(not presented and FIRST not in panel.words and not host.memory and not panel.scope
                        and not ui._sinks and scope.handle is None, 'Stale answer escaped')
            else:
                spin(lambda: panel.isVisible() and panel.alpha >= .95)
                require(panel.phase == 'done' and ' '.join(panel.words.split()) == FIRST
                        and presented == [('done', scope)] and panel.scope is scope
                        and scope.handle == handle and scope() and not invalidated,
                        'Control answer did not keep its original subscription')
            panel.interrupt()
            panel.clear()
            require(not ui._sinks and scope.handle is None and not panel.words
                    and not panel.isVisible() and not host.memory, 'Lingering answer state')
            print(json.dumps(dict(switch=changed, same_caption=True, armed_before_submit=True,
                                  event=hex(invalidated[0][1]) if invalidated else None,
                                  presented=len(presented), clean=True)), flush=True)

    with patch.object(desktop, 'Resident', FixturePool), patch.object(subject, 'execute', inspect_only), \
            patch.object(sounddevice, 'RawInputStream', side_effect=AssertionError) as mic:
        host = ScopedHost(app, source=pulse, report=report, native=True, prefs=Choices(), welcome=False)
        panel = host.panel
        try:
            spin(lambda: panel.enabled and panel.state == 'ready')
            require(panel.lock_sink and not panel.persist, 'Unsafe panel')
            require(registrations() == {2, 6}, 'Missing input owner')
            for changed in (False, True):
                exercise(changed)
        finally:
            host.close()
            app.processEvents()
        print(json.dumps(dict(registered=sorted(registrations()), reference=panel.raw is not None,
                              actions=attempts, faults=issued, mic=mic.called)),flush=True)
        require(not registrations(), 'Retained process input registrations')
        require(not mic.called and attempts == ['inspect', 'inspect'] and not issued and not ui._sinks
                and panel.raw is None and panel.lock_sink is None and not host.draining
                and host.session is None and host.armed is None and not host.timer.isActive(),
                'Unexpected input or incomplete cleanup')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--installed', action='store_true')
    args = parser.parse_args()
    root = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio' if args.installed else ROOT
    require(Path(sys.executable).resolve() == root/'.local/py/python.exe' and sys.flags.isolated
            and sys.dont_write_bytecode and sys.flags.utf8_mode
            and all(Path(d).resolve().is_relative_to(root) for d in sys.path),
            'Use the matching private interpreter with -I -B -X utf8')
    import imperio_desktop as desktop
    import desk_ui
    import desk_session
    import psutil
    for name in ('imperio_desktop', 'desk_ui', 'desk_session', 'desk_access', 'desk_actions', 'desk_ground'):
        require(Path(sys.modules[name].__file__).resolve() == root/'src'/(name+'.py'), 'Foreign module')
    require(hasattr(desktop.Host, '_before_answer') and hasattr(desktop.Host, '_finish'),
            'The selected build predates the answer handoff')
    spec = spec_from_file_location('fixture', ROOT/'src/check_desktop_browser.py')
    fixture = module_from_spec(spec)
    spec.loader.exec_module(fixture)
    process = psutil.Process()
    lock = desktop.win32event.CreateMutex(None, False, desktop.MUTEX)
    try:
        require(desktop.win32api.GetLastError() != 183, 'Another input owner')
        require(not process.children(recursive=True) and not desk_ui._sinks, 'Unclean process')
        app = desktop.QApplication([])
        title = 'Расписание '+uuid4().hex[:8]
        with fixture.Browser((title, title), body=[f'<p>{fact}</p>' for fact in (FIRST, SECOND)]) as browser:
            run(app, browser, desktop, desk_ui, desk_session)
        require(browser.process.poll() is not None and not browser.root.exists()
                and not process.children(recursive=True) and not desk_ui._sinks, 'Fixture did not retire')
        print(json.dumps(dict(installed=args.installed, clean=True)), flush=True)
    finally:
        lock.Close()


if __name__ == '__main__':
    main()
