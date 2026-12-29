"""Probe a visible answer followed by a real tab selection. Exclusive desktop only."""
from contextlib import contextmanager, ExitStack
import ctypes
from functools import wraps
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
from queue import Queue
import subprocess
import sys
from threading import Event
from time import monotonic as clock, sleep
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'.local/handoff'
SPEECH = 'Покажи время репетиции и потом перейди на соседнюю вкладку справа'
FIRST = 'Репетиция начнётся в девять утра.'
SECOND = 'Репетиция начнётся в полдень.'
THIRD = 'Репетиция начнётся в пять вечера.'
CHANGED = 'Репетицию перенесли на шесть вечера.'
MODES = ('normal', 'escape', 'switch', 'edit')


class Failure(Exception):
    pass


def require(ok, message):
    if not ok:
        raise Failure(message)


class Pool:
    """Replace speech and language inference only. Never return an answer string."""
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
        return SPEECH if pcm is None else ''

    def ask(self, prompt, limit, *, current, grammar, **options):
        from desk_intent import BROWSER_RULE, WITHDRAWAL, BYLINE, LINE_PROOF
        require(current() and SPEECH in prompt, 'Unexpected model input')
        if prompt.startswith(BYLINE):
            require(limit == 1 and grammar == 'root ::= "A" | "B"'
                    and not any(line in prompt for line in (FIRST, SECOND, THIRD, CHANGED)),
                    'Passage reached the source-only check')
            return 'A'
        if prompt.startswith(LINE_PROOF):
            require(limit == 1 and grammar == 'root ::= "A" | "B"'
                    and FIRST in prompt and not any(line in prompt for line in (SECOND, THIRD, CHANGED)),
                    'Unexpected visible evidence')
            return 'A'
        if options.get('withdrawal') and grammar == 'root ::= "A" | "B"':
            require(prompt.startswith(WITHDRAWAL) and limit==1, 'Unexpected withdrawal check')
            return 'B'
        if options.get('attribution') and grammar == 'root ::= "A" | "B"':
            return 'A'
        if grammar == BROWSER_RULE:
            return '["Read","RightOneTab"]'
        if grammar == 'root ::= "YES" | "NO"' and prompt.endswith('Should Windows execute?'):
            require('Proposed: Read, NextTab' in prompt, 'Unexpected corroboration request')
            return 'YES'
        if grammar == 'root ::= "TEXT" | "CONTROL" | "OTHER"':
            require(prompt.startswith('What is the outermost intent'), 'Unexpected intent request')
            return 'CONTROL'
        if grammar == 'root ::= "HERE" | "SOURCE"':
            return 'HERE'
        quoted = json.dumps(FIRST, ensure_ascii=False)
        if prompt.endswith('Passage number:'):
            index, = [line.partition('.')[0] for line in prompt.splitlines()
                      if line.partition('. ')[2] == quoted]
            require(index.isdecimal(), 'No fixture passage')
            return index
        if grammar == 'root ::= "yes" | "no"' and prompt.endswith(quoted):
            return 'yes'
        raise Failure('Unexpected model request')

    def erase(self, *args):
        pass

    cancel = interrupt = close = prepare = erase


def pulse(session):
    session.feed(b'\x00\x01'*640)
    session.release()


def registrations():
    from desk_keys import Device, user
    n = ctypes.c_uint(32)
    devices = (Device * n.value)()
    count = user.GetRegisteredRawInputDevices(devices, ctypes.byref(n), ctypes.sizeof(Device))
    require(0 <= count <= len(devices), 'Cannot query process input registrations')
    return {d.usage for d in devices[:count] if d.page == 1 and d.usage in (2, 6)}


@contextmanager
def diagnostics(trace, elapsed, window, ids):
    """Only numeric locations and program identifiers from this private fixture."""
    import desk_actions
    import desk_ground
    import desk_session

    stages, refusals, evidence = [], [], []
    trace.update(stages=stages, refusals=refusals, document_checks=evidence)
    modules = {'desk_actions', 'desk_ground', 'desk_access', 'desk_session', 'desk_intent', 'desk_view',
               'imperio_desktop', 'desk_ui', '__main__'}

    def location(frame, line):
        module = frame.f_globals.get('__name__')
        if module in modules:
            return (module, frame.f_code.co_name, line)

    # Refusals can be caught inside the decision loop, leaving no traceback
    # at retirement. Record their creation sites, never the message or args.
    original = desk_session.Refused.__init__

    def created(exc, *args, **kwargs):
        original(exc, *args, **kwargs)
        if len(refusals) < 32:
            frame = sys._getframe(1)
            sites = []
            try:
                for _ in range(6):
                    if frame is None:
                        break
                    site = location(frame, frame.f_lineno)
                    if site:
                        sites.append(site)
                    frame = frame.f_back
            finally:
                del frame
            refusals.append(dict(ms=elapsed(), error=type(exc).__name__, sites=sites))

    def watch(stack, target, name):
        method = getattr(target, name)

        @wraps(method)
        def timed(*args, **kwargs):
            event = dict(stage=method.__qualname__, start=elapsed())
            if len(stages) < 64:
                stages.append(event)
            try:
                return method(*args, **kwargs)
            except Exception as exc:
                sites = []
                entry = exc.__traceback__
                while entry:
                    site = location(entry.tb_frame, entry.tb_lineno)
                    if site and site[1] != 'timed':
                        sites.append(site)
                    entry = entry.tb_next
                event.update(error=type(exc).__name__, sites=sites[-6:])
                raise
            finally:
                event['end'] = elapsed()

        stack.enter_context(patch.object(target, name, timed))

    consistent = desk_ground.consistent_document

    def document(scene):
        result = consistent(scene)
        # Inspect immutable data only. Do not query another UIA tree or log
        # titles, IDs, captured speech, answers or provider error messages.
        if (scene.window == window and not scene.private and len(evidence) < 64
                and tuple(t.uid for t in scene.tabs) == ids):
            docs, tab = scene.documents, scene.selected
            item = dict(ms=elapsed(), consistent=bool(result), incomplete=scene.incomplete,
                        unresolved=scene.unresolved_strip, documents=len(docs), selected=bool(tab))
            if docs and tab:
                doc = docs[0]
                item.update(unique_tab=scene.unique(tab.uid), unique_document=scene.unique(doc.uid),
                            complete_tab=tab.complete_name, complete_document=doc.complete_name,
                            caption_visible=desk_actions.caption_visible(scene),
                            selected_matches=desk_actions._names_document(tab.name, doc.name),
                            other_matches=sum(desk_actions._names_document(t.name, doc.name)
                                              for t in scene.tabs if t.uid != tab.uid))
            evidence.append(item)
        return result

    eligibility = getattr(desk_session.Session, '_initial_read', None)
    def initial_read(session, scene, bound, draft, commands):
        result = eligibility(session, scene, bound, draft, commands)
        if scene.window == window and scene.selected and scene.documents and not scene.private:
            doc = scene.documents[0]
            trace['view'] = dict(result=bool(result), present=bool(session.initial_view),
                                 available=bool(desk_session.shared_view(scene)),
                                 same=desk_session.shared_view(scene) == session.initial_view,
                                 exact=[t.name == doc.name for t in scene.tabs],
                                 suffixes=[len(t.name)-len(doc.name) for t in scene.tabs],
                                 count=session.count, sent=session.sent,
                                 sealed=bound.sealed, flushed=session.flushed.is_set(),
                                 quoted=bound.quoted, lost=bound.lost_guard, revised=bound.revised,
                                 alternate=bool(bound.alternate), freeze=desk_session.freeze(bound.words),
                                 presentation=desk_session.presentation(bound.words),
                                 complete=draft.complete, equal=commands==draft.orders,
                                 same_input=draft.source.same_input(bound),
                                 commands=[o.op for o in commands])
        return result

    with ExitStack() as stack:
        if eligibility:
            stack.enter_context(patch.object(desk_session.Session, '_initial_read', initial_read))
        stack.enter_context(patch.object(desk_session.Refused, '__init__', created))
        stack.enter_context(patch.object(desk_ground, 'consistent_document', document))
        for target, names in (
            (Pool, ('ask',)),
            (desk_session, ('plan', 'research_scope', 'source_permits', 'ground')),
            (desk_session.Session, ('_document', '_apply', '_verify_answer', '_read_before_leaving')),
        ):
            for name in names:
                watch(stack, target, name)
        yield


def exercise(app, browser, mode, trace):
    import imperio_desktop as desktop
    import desk_session as subject
    import desk_surface as surface
    import desk_ui as ui
    from desk_access import Access
    from desk_keys import F8, ESC
    from desk_preferences import Choices
    from win32gui import IsWindowVisible

    window = browser.window
    require(window.browser and (window.pid, window.hwnd) == (browser.pid, browser.hwnd),
            'Unexpected fixture window')
    caption = browser.title()
    require(caption.startswith(browser.names[0]+' · 0/0'), 'Fixture page is not stationary')
    observer = Access()  # Independent GUI-apartment references, never the session's scene.
    times, actions, observed, issues = {}, [], [], []
    trace.update(ms=times, actions=actions, observed=observed, issues=issues)
    cleared = Event()
    start = clock()

    def mark(event):
        return times.setdefault(event, round((clock()-start)*1000, 2))

    def owned():
        return window.valid() and browser.process.poll() is None and browser.title() == caption

    def pump():
        app.processEvents()
        require(owned(), 'Fixture lost focus, caption or scroll position')
        require(not issues, 'Unexpected effect, fault or painting')
        sleep(.005)

    def sample():
        require(owned(), 'Out-of-scope observation')
        scene = observer.snapshot(window)
        require(owned() and not scene.private, 'Fixture observation rejected')
        if (scene.selected and len(scene.tabs) == 3 and len(scene.documents) == 1
                and not scene.incomplete
                and all(t.name.startswith(browser.names[0]+' · 0/0') for t in scene.tabs)):
            texts = [i.name for i in scene.body if i.visible and i.role == 'Text']
            if len(texts) == 1:
                return scene, texts[0]
        return None, None

    # Give new background tabs time to load and Chrome time to annotate the strip.
    while clock()-start < 2.8:
        pump()
    initial, text = sample()
    require(initial and text == FIRST and initial.tabs[0] == initial.selected, 'Invalid source')
    ids = tuple(t.uid for t in initial.tabs)
    require(len(set(ids)) == 3, 'Unidentifiable tabs')
    source = initial.documents[0].uid

    class ScopedHost(desktop.Host):
        allowed = False

        def start(self):
            if not self.allowed or not owned():
                return False
            self.allowed = False
            return super().start()

    def report(event, data):
        if event == 'sent':
            trace['sent'] = data
            trace['hwnd_visible_at_sent'] = bool(IsWindowVisible(hwnd))
            mark('sent')
            if data != 'tab' or mode != 'normal' or not cleared.is_set() or not owned():
                issues.append('forbidden dispatch')
                raise Failure('Dispatch blocked')
        elif event == 'observed':
            op, ok, detail = data
            observed.append(op)
            if not ok or op == 'read' and detail != FIRST:
                issues.append('invalid postcondition')
            mark('verified_'+op)
        elif event in ('fault', 'audio_fault'):
            issues.append(event)

    execute = subject.execute

    def bounded(client, before, action, *args, **kwargs):
        actions.append(action.op)
        allowed = (owned() and not issues and before.window == window and before.selected
                   and before.selected.uid == ids[0] and before.documents[0].uid == source
                   and tuple(t.uid for t in before.tabs) == ids and action.item and not action.review)
        if allowed and actions == ['inspect']:
            allowed = action.item in before.body and action.item.visible and action.item.name == FIRST
        elif allowed and mode == 'normal' and actions == ['inspect', 'tab']:
            allowed = (cleared.is_set() and action.item == before.tabs[1]
                       and observed == ['read'] and 'full_paint' in times
                       and times['hidden']-times['full_paint'] >= 5000)
        else:
            allowed = False
        if not allowed:
            issues.append('blocked action')
            raise Failure('Unsafe fixture effect')
        attempting = kwargs['attempting']

        def dispatch():
            if (mode != 'normal' or action.op != 'tab' or not owned() or not cleared.is_set()
                    or issues or 'sent' not in times or 'attempt' in times):
                issues.append('blocked native attempt')
                raise Failure('Unsafe fixture dispatch')
            mark('attempt')
            attempting()

        return execute(client, before, action, *args, **dict(kwargs, attempting=dispatch))

    class DrawObserver:
        """Forward the real draw call unchanged. No desktop capture or Qt calls on workers."""
        def __init__(self, painter):
            self.painter = painter

        def __getattr__(self, name):
            return getattr(self.painter, name)

        def drawText(self, area, flags, words):
            p = self.painter
            result = p.drawText(area, flags, words)
            if ' '.join(words.split()) == FIRST:
                mark('first_paint')
                if (cleared.is_set() or 'sent' in times or 'verified_read' not in times
                        or not session.flushed.is_set() or not session.released.is_set()
                        or not panel.busy or panel.phase != 'done'):
                    issues.append('out-of-order answer')
                metrics = p.fontMetrics()
                clip = area.intersected(p.clipBoundingRect())
                if (p.opacity() == 1. and clip.width() >= metrics.horizontalAdvance(FIRST)
                        and clip.height() >= metrics.height() and panel.isVisible()
                        and panel.windowHandle().isExposed() and IsWindowVisible(hwnd)):
                    mark('full_paint')
            return result

    bubble = surface.bubble

    def draw(painter, *args):
        return bubble(DrawObserver(painter), *args)

    host = ScopedHost(app, source=pulse, report=report, native=True, prefs=Choices(),
                      inputs=lambda: (), welcome=False)
    panel = host.panel
    hwnd = int(panel.winId())
    clear = panel.clear
    present = panel.present

    def show(phase, text, *args, **kwargs):
        if FIRST in text:
            if phase != 'done' or 'present' in times or 'verified_read' not in times:
                issues.append('unexpected presentation')
            mark('present')
        return present(phase, text, *args, **kwargs)

    def hide():
        was_answer = ' '.join(panel.words.split()) == FIRST
        clear()
        if was_answer:
            if panel.words or panel.scope or panel.isVisible() or IsWindowVisible(hwnd):
                issues.append('incomplete clear')
            else:
                mark('hidden')
                cleared.set()

    def follow():
        nonlocal start, session
        while not panel.enabled or panel.state != 'ready':
            require(clock()-start < 6, 'Host not ready')
            pump()
        require(panel.lock_sink and not panel.persist and registrations() == {2, 6}
                and not ui._sinks and not host.session and not host.memory, 'Unsafe panel')
        start = clock()
        host.allowed = True
        panel.key(F8, True, 1000)
        panel.key(F8, False, 1070)
        session = host.session
        require(session and session.window == window and session.before_answer, 'No native session')
        watch = None
        last_sample = -1
        retired = None
        terminal = None
        while True:
            pump()
            require(not panel.prompt and not host.prompt, 'Unexpected approval')
            require(clock()-start < 12, 'Observation deadline')
            if 'full_paint' in times and watch is None:
                watch = panel.scope
                require(host.session is session and watch and watch() and ui._sinks == {watch.handle: watch}
                        and panel.busy and not session.done.is_set() and host.armed[1] is watch
                        and panel.isVisible() and IsWindowVisible(hwnd), 'Unprotected display')
                require(ctypes.windll.dwmapi.DwmFlush() == 0, 'Composition fence failed')
                mark('composed')
            if watch and 'interrupted' not in times and 'hidden' not in times and mode != 'edit':
                require(' '.join(panel.words.split()) == FIRST and panel.busy and watch()
                        and panel.scope is watch and IsWindowVisible(hwnd) and panel.isVisible()
                        and panel.windowHandle().isExposed(), 'Premature loss of answer')
            if clock()-last_sample > .090:
                scene, text = sample()
                last_sample = clock()
                terminal = None
                if scene:
                    require(tuple(t.uid for t in scene.tabs) == ids, 'Catalog replaced')
                    index = ids.index(scene.selected.uid)
                    terminal = (index, text)
                    if index == 0:
                        require(scene.documents[0].uid == source, 'Source document changed')
                        if text == CHANGED:
                            require(mode == 'edit' and 'source_at_paint' in times, 'Mistimed edit')
                            if 'edited' not in times:
                                trace['active_at_edit_sample'] = not session.done.is_set()
                                require(retired is None, 'Edit first observed after retirement')
                            mark('edited')
                        elif text == FIRST and watch and 'interrupted' not in times:
                            mark('source_at_paint')
                            if mode in ('escape', 'switch') and clock()-start > times['composed']/1000+.35:
                                require(not session.done.is_set() and not actions[1:] and not cleared.is_set()
                                        and watch() and owned(), 'Too late to interrupt')
                                mark('interrupted')
                                if mode == 'escape':
                                    panel.key(ESC, True, 2000)
                                    panel.key(ESC, False, 2050)
                                else:
                                    select = observer.pattern(scene.tabs[2], 'SelectionItem').Select
                                    require(owned(), 'Lost focus before fixture switch')
                                    select()
                    elif index == 1:
                        require(mode == 'normal' and cleared.is_set() and 'attempt' in times,
                                'Unexpected tab motion')
                        if text == SECOND:
                            mark('destination')
                    else:
                        require(mode == 'switch' and 'interrupted' in times, 'Unexpected third tab')
                        if text == THIRD:
                            mark('substitution')
            if not host.session and not host.draining:
                if retired is None:
                    retired = clock()
                    mark('retired')
                if clock()-retired > .45 and terminal:
                    break
        trace.update(outcome=session.outcome, tab=terminal[0], dispatches=session.sent)
        trace['display'] = dict(watched=watch is not None, source_at_paint='source_at_paint' in times,
                                watch_closed=watch is not None and watch.handle is None,
                                no_sinks=not ui._sinks, disarmed=not host.armed,
                                no_scope=not panel.scope, no_answer=FIRST not in panel.words,
                                done=session.done.is_set(), idle=not panel.busy)
        require(watch and 'source_at_paint' in times and watch.handle is None and not ui._sinks
                and not host.armed and not panel.scope and FIRST not in panel.words
                and session.done.is_set() and not panel.busy, 'Missing display or lingering state')
        if mode == 'normal':
            order = ('verified_read', 'present', 'first_paint', 'full_paint', 'composed', 'source_at_paint',
                     'hidden', 'sent', 'attempt', 'destination')
            require(all(k in times for k in order) and all(times[a] <= times[b] for a,b in zip(order, order[1:]))
                    and actions == ['inspect', 'tab'] and observed == ['read', 'next']
                    and session.outcome == 'done' and session.sent == 1 and terminal == (1, SECOND),
                    'Incomplete read then next')
        else:
            require(actions == ['inspect'] and observed == ['read'] and not session.sent
                    and 'sent' not in times and session.outcome in ('idle','error'),
                    'Revoked sequence continued')
            expected = {'switch': (2, THIRD), 'escape': (0, FIRST), 'edit': (0, CHANGED)}
            require(terminal == expected[mode] and ('edited' if mode == 'edit' else 'interrupted') in times,
                    'Missing intervention')

    session = None
    with patch.object(subject, 'execute', bounded), patch.object(surface, 'bubble', draw), \
            patch.object(panel, 'clear', hide), patch.object(panel, 'present', show), \
            diagnostics(trace, lambda: round((clock()-start)*1000, 2), window, ids):
        try:
            follow()
        finally:
            host.close()
            app.processEvents()
    require(not issues and not ui._sinks and not registrations() and panel.raw is None
            and panel.lock_sink is None and not host.draining and not host.session
            and not host.armed and not host.timer.isActive(), 'Incomplete host cleanup')


def run(root, emit):
    import imperio_desktop as desktop
    import desk_ground
    import desk_ui
    import psutil
    import sounddevice
    for name in ('imperio_desktop', 'desk_ui', 'desk_surface', 'desk_session', 'desk_access',
                 'desk_actions', 'desk_intent', 'desk_ground'):
        require(Path(sys.modules[name].__file__).resolve() == root/'src'/(name+'.py'), 'Foreign module')
    require(hasattr(desktop.Host, '_read_in_place'), 'This build predates intermediate answers')
    spec = spec_from_file_location('fixture', ROOT/'src/check_desktop_browser.py')
    fixture = module_from_spec(spec)
    spec.loader.exec_module(fixture)
    process = psutil.Process()
    with ExitStack() as stack:
        lock = desktop.win32event.CreateMutex(None, False, desktop.MUTEX)
        other = desktop.win32api.GetLastError() == 183
        stack.callback(lock.Close)
        require(not other and not registrations() and not desk_ui._sinks, 'Another input owner')
        stack.enter_context(patch.object(desktop, 'Resident', Pool))
        mic = stack.enter_context(patch.object(sounddevice, 'RawInputStream', side_effect=AssertionError))
        inventory = stack.enter_context(patch.object(desk_ground, 'inventory', side_effect=AssertionError))
        app = desktop.QApplication([])
        for mode in MODES:
            require(not process.children(recursive=True) and not registrations(), 'Unclean start')
            title = 'Расписание '+uuid4().hex[:8]
            body = [f'<p id="entry">{fact}</p>' for fact in (FIRST, SECOND, THIRD)]
            if mode == 'edit':
                body[0] += ("<script>addEventListener('load',()=>setTimeout(()=>{"
                            "document.getElementById('entry').firstChild.data="+
                            json.dumps(CHANGED, ensure_ascii=False)+"},5500))</script>")
            trace = dict(mode=mode, ok=False)
            try:
                with fixture.Browser((title,)*3, body=body) as browser:
                    exercise(app, browser, mode, trace)
                require(browser.process.poll() is not None and not browser.root.exists()
                        and not process.children(recursive=True) and not mic.called
                        and not inventory.called, 'Incomplete fixture isolation or cleanup')
                trace['ok'] = True
            finally:
                emit(trace)


def main():
    args = sys.argv[1:]
    subject = len(args) == 2 and args[0] == '--subject'
    require(subject or args in ([], ['--installed']), 'Expected no arguments or --installed')
    root = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio' if args else ROOT
    windowed = root/'bin/Imperio.exe'
    require(Path(sys.executable).resolve() == (windowed if subject else root/'.local/py/python.exe')
            and sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode
            and all(Path(d).resolve().is_relative_to(root) for d in sys.path),
            'Use the matching private interpreter with -I -B -X utf8')
    key = args[1] if subject else uuid4().hex
    require(len(key) == 32 and set(key) <= set('0123456789abcdef'), 'Invalid run key')
    OUT.mkdir(exist_ok=True)
    require(OUT.resolve() == OUT, 'Unexpected output location')
    path = OUT/(key+'.jsonl')
    if not subject:
        print(path, flush=True)
    if args == ['--installed']:
        result = subprocess.run([windowed, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(),
                                 '--subject', key], cwd=OUT, stdin=subprocess.DEVNULL)
        records = path.read_text(encoding='utf8').splitlines() if path.is_file() else []
        print('\n'.join(records))
        require(result.returncode == 0 and len(records) == len(MODES)+1
                and json.loads(records[-1]) == dict(installed=True, clean=True), 'Windowed probe failed')
        return
    with path.open('x', encoding='utf8', newline='\n') as out:
        def emit(data):
            line = json.dumps(data)
            print(line, file=out, flush=True)
            if not subject:
                print(line, flush=True)

        try:
            run(root, emit)
        except Exception as exc:
            info = sys.exc_info()[2]
            while info.tb_next:
                info = info.tb_next
            emit(dict(error=type(exc).__name__, line=info.tb_lineno,
                      reason=str(exc) if isinstance(exc, Failure) else 'Unexpected exception'))
            raise SystemExit(1) from None
        emit(dict(installed=subject, clean=True))


if __name__ == '__main__':
    main()
