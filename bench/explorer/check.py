"""Explorer selection trial. Synthetic PCM and scripted consent only."""
import argparse
from contextlib import contextmanager, ExitStack
import ctypes
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
from time import monotonic, sleep
from types import SimpleNamespace
from unittest.mock import patch


PROJECT = Path(__file__).resolve().parents[2]
ROOT = PROJECT if '--source' in sys.argv else Path(os.environ['LOCALAPPDATA']) / 'Programs/Imperio'
PYTHON = ROOT / '.local/py/python.exe'
REQUEST = 'Выдели в этой папке файл с расписанием речных рейсов'
NAMES = ('Расписание теплоходов', 'Расписание электричек', 'Тарифы речного вокзала')
FAILURES = frozenset('''scope view-count view-owner explorer-identity new-window close lost-window-ownership
    view-changed view-private list-count list-identity list-membership unexpected-selection preselected
    foreign-scene incomplete-scene wrong-pattern revoked lost-scope scope-or-timeout approval-denied
    list-owner list-private list-pattern
    unverified interpreter source busy version installed-source stimulus invalid-report native
    no-speech no-selection-plan unsupported-state ambiguous changed no-consent no-call
    no-selection verification-failed session-error plan-wait plan-press plan-find plan-check plan-uncheck
    wrong-target-1 wrong-target-2 wrong-verb wrong-app repeated-prompt'''.split())


class Rejected(RuntimeError):
    pass


def require(ok, code):
    if not ok:
        raise Rejected(code)


@contextmanager
def fixture():
    token = secrets.token_hex(5)
    folder = Path(tempfile.mkdtemp(prefix=f'Imperio-{token}-'))
    files = {}
    state = SimpleNamespace(launched=False)
    try:
        for label in NAMES:
            path = folder / f'{label} {token}.txt'
            with path.open('xb') as f:
                files[path] = os.fstat(f.fileno())
        yield folder, tuple(files), state
    finally:
        # If Explorer reused a tab or focus changed, leave the harmless test
        # directory in place. Removing it could trigger shell navigation.
        if state.launched:
            raise Rejected('lost-window-ownership')
        # Never recursively remove a directory or take ownership of extra files.
        for path, before in files.items():
            after = path.lstat()
            if os.path.samestat(before, after) and not after.st_size and not path.is_symlink():
                path.unlink()
        folder.rmdir()


@contextmanager
def explorer(folder, state, *, source=None):
    import psutil
    import win32gui as gui
    from desk_access import Window, owner, user
    app = Path(os.environ['SystemRoot']) / 'explorer.exe'
    old = set()
    gui.EnumWindows(lambda h, _: old.add(h), None)
    # Match the generated title without collecting titles from other windows.
    find = user.FindWindowW
    find.argtypes = ctypes.c_wchar_p, ctypes.c_wchar_p
    find.restype = ctypes.c_void_p
    titles = [base + tail for base in (folder.name, str(folder))
              for tail in ('', ' - Проводник', ' - File Explorer', ' — Проводник')]
    subprocess.Popen(f'"{app}" /n,"{folder}"', executable=str(app))
    state.launched = True
    window = None

    def own():
        return (window and owner(window.hwnd) == window.pid
                and any(find('CabinetWClass', title) == window.hwnd for title in titles))

    def children(kind):
        hits = []
        def add(hwnd, _):
            if gui.GetClassName(hwnd) == kind:
                hits.append(hwnd)
        gui.EnumChildWindows(window.hwnd, add, None)
        return hits

    def owned_view():
        require(own() and gui.IsWindowVisible(window.hwnd), 'scope')
        views = children('SHELLDLL_DefView')
        require(len(views) == 1 and len(children('ShellTabWindowClass')) <= 1, 'view-count')
        require(owner(views[0]) == window.pid and gui.IsWindowVisible(views[0]), 'view-owner')
        return views[0]

    def validate():
        require(window.valid(), 'scope')
        return owned_view()

    attempted = False
    try:
        for _ in range(90):
            sleep(.1)
            # Explorer sometimes creates the exact new folder behind the
            # disposable browser. Identify it without touching other windows
            # or reading their captions. Keep ownership for cleanup only.
            matches = {find('CabinetWClass', title) for title in titles}
            matches.discard(None)
            matches.discard(0)
            if len(matches) != 1 or matches & old:
                continue
            hwnd, = matches
            current = Window.identify(hwnd)
            require(current.kind == 'CabinetWClass' and current.app == 'explorer.exe'
                    and Path(psutil.Process(current.pid).exe()) == app, 'explorer-identity')
            require(window is None or window == current, 'view-changed')
            window = current
            try:
                # Only a caller that owns a disposable foreground browser
                # may request setup focus. No keystroke or application
                # decision. Require the exact new shell view before and
                # after SetFocus, and refuse a different foreground.
                if (source is not None and not attempted and not window.valid()
                        and source.browser and source.valid()):
                    from desk_access import Access
                    from desk_windows import try_focus
                    view = owned_view()
                    attempted = True
                    try_focus(Access(), window, source,
                              lambda: source.valid() and owned_view() == view)
                    print('Verified fixture focus requested',flush=True)
                view = validate()
                break
            except Rejected:
                continue
        else:
            raise Rejected('new-window')
        yield window, view, validate
    finally:
        # Never close a reused window, a different folder or a second tab.
        if window and not gui.IsWindow(window.hwnd):
            state.launched = False
        elif (own() and len(children('SHELLDLL_DefView')) == 1
                and len(children('ShellTabWindowClass')) <= 1 and own()):
            gui.PostMessage(window.hwnd, 0x10, 0, 0)
            for _ in range(30):
                if not gui.IsWindow(window.hwnd):
                    break
                sleep(.05)
            require(not gui.IsWindow(window.hwnd), 'close')
            state.launched = False
        elif window:
            raise Rejected('lost-window-ownership')


class Files:
    """One UIA client per apartment. Query only the verified folder view."""
    def __init__(self, api, scope, files):
        from desk_access import U
        self.api, self.scope, self.u = api, scope, U
        self.names = {name: n for n, file in enumerate(files) for name in (file.stem, file.name)}
        condition = api.CreatePropertyCondition
        self.list_type = condition(U.UIA_ControlTypePropertyId, U.UIA_ListControlTypeId)
        self.roles = api.CreateOrCondition(
            condition(U.UIA_ControlTypePropertyId, U.UIA_ListItemControlTypeId),
            condition(U.UIA_ControlTypePropertyId, U.UIA_DataItemControlTypeId))
        names = [condition(U.UIA_NamePropertyId, name) for name in self.names]
        allowed = names[0]
        for other in names[1:]:
            allowed = api.CreateOrCondition(allowed, other)
        self.allowed = api.CreateAndCondition(self.roles, allowed)
        self.target = api.CreateAndCondition(self.roles, api.CreateOrCondition(*names[:2]))
        self.count = len(files)

    def view(self, hwnd):
        win, child, validate = self.scope
        api, u = self.api, self.u
        require(win.hwnd == hwnd and validate() == child, 'view-changed')
        root = api.ElementFromHandle(child)
        # A provider may fall back to a parent window. Never search that broader tree.
        handle = ctypes.cast(root.CurrentNativeWindowHandle, ctypes.c_void_p).value
        require(handle == child and root.CurrentProcessId == win.pid
                and not root.CurrentIsPassword, 'view-private')
        lists = root.FindAll(u.TreeScope_Subtree, self.list_type)
        require(lists.Length == 1, 'list-count')
        view = lists.GetElement(0)
        require(view.CurrentProcessId == win.pid, 'list-owner')
        require(not view.CurrentIsPassword, 'list-private')
        # Builds differ in AutomationId. Bind to the actual shell list under
        # the owned DefView and verify the full membership, including count.
        require(view.CurrentAutomationId == 'ItemsView' or
                view.CurrentClassName == 'UIItemsView', 'list-identity')
        require(view.GetCurrentPropertyValue(u.UIA_IsSelectionPatternAvailablePropertyId),
                'list-pattern')
        require(view.FindAll(u.TreeScope_Descendants, self.roles).Length == self.count
                and view.FindAll(u.TreeScope_Descendants, self.allowed).Length == self.count,
                'list-membership')
        require(validate() == child, 'view-changed')
        return view

    def matches(self, view, element):
        expected = view.FindAll(self.u.TreeScope_Descendants, self.target)
        return expected.Length == 1 and self.api.CompareElements(expected.GetElement(0), element)

    def observed(self):
        # Independent aggregate selection query. Do not use the Session's cached flags.
        view = self.view(self.scope[0].hwnd)
        pattern = view.GetCurrentPattern(self.u.UIA_SelectionPatternId)
        rows = pattern.QueryInterface(self.u.IUIAutomationSelectionPattern).GetCurrentSelection()
        if not rows.Length:
            return False
        require(rows.Length == 1 and self.matches(view, rows.GetElement(0)), 'unexpected-selection')
        return True


def trial(stack, scope, files, pcm, worker, intelligence):
    import desk_session
    from desk_access import Access, Refused, U, CreateObject
    window, child, validate = scope
    observer = Files(CreateObject(U.CUIAutomation, interface=U.IUIAutomation), scope, files)
    # Allow delayed shell population before any PCM or approval.
    for _ in range(30):
        try:
            observer.view(window.hwnd)
            break
        except Rejected:
            sleep(.1)
    require(not observer.observed(), 'preselected')
    approvals, calls = [], []

    class ScopedAccess(Access):
        def __init__(self):
            super().__init__()
            self.files = Files(self.api, scope, files)
            self.filter = self.api.CreateAndCondition(self.filter, self.files.allowed)
            self.api = SimpleNamespace(ElementFromHandle=self.files.view,
                                       CompareElements=self.api.CompareElements)

        def snapshot(self, win):
            require(win == window and validate() == child, 'foreign-scene')
            scene = super().snapshot(win)
            require(len(scene.items) == len(files) and
                    {self.files.names.get(i.name) for i in scene.items} == set(range(len(files)))
                    and all(i.visible and i.complete_name and i.enabled and 'SelectionItem' in i.ops
                            and i.uid in self.refs for i in scene.items), 'incomplete-scene')
            return scene

        def pattern(self, item, name):
            require(name == 'SelectionItem' and self.files.names.get(item.name) == 0, 'wrong-pattern')
            selection = super().pattern(item, name)
            element = self.refs[item.uid]
            def select():
                view = self.files.view(window.hwnd)
                require(approvals == [item.name] and not calls and self.files.matches(view, element)
                        and not element.CurrentIsOffscreen and element.CurrentIsEnabled
                        and validate() == child and self.current(), 'revoked')
                calls.append(monotonic())
                selection.Select()
            return SimpleNamespace(Select=select)

    execute = desk_session.execute
    def guarded(access, scene, action, current, active, **kwargs):
        if not (scene.window == window and action.op == 'choose' and action.review and action.item
                and kwargs.get('approved') and approvals == [action.item.name] and not calls):
            raise Refused('Out of scope')
        access.current = current
        return execute(access, scene, action, current, active, **kwargs)

    stack.enter_context(patch.object(desk_session, 'Access', ScopedAccess))
    stack.enter_context(patch.object(desk_session, 'execute', guarded))
    stack.enter_context(patch('desk_actions.qt_list_choice', side_effect=Refused('No clicks')))
    stack.enter_context(patch('desk_ground.inventory', return_value=()))
    stack.enter_context(patch('desk_windows.inventory', return_value=()))
    # A full-path title can include the user profile. Return only the fixture name.
    def safe_title(hwnd):
        require(hwnd == window.hwnd and validate() == child, 'scope')
        return files[0].parent.name
    import win32gui
    stack.enter_context(patch('desk_access.win32gui', SimpleNamespace(
        GetWindowText=safe_title, IsIconic=win32gui.IsIconic)))
    # Check the real cache path as well as the independent observer in preflight mode.
    ScopedAccess().snapshot(window)
    if not pcm:
        return {'preflight': True, 'items': len(files), 'actions': 0}
    stats = {'select': False}
    def report(key, data):
        if key == 'plan':
            stats['select'] = tuple(data) == ('select',)
            stats['reason'] = ('plan-'+data[0] if len(data)==1 and 'plan-'+data[0] in FAILURES
                               else 'no-selection-plan')
    session = desk_session.Session(window, worker, lambda: intelligence, report=report)
    start = monotonic()
    session.begin()
    try:
        for i in range(0, len(pcm), 1280):
            require(validate() == child, 'lost-scope')
            session.feed(pcm[i:i+1280])
            sleep(max(0, start + min(i+1280, len(pcm))/32000 - monotonic()))
        session.release()
        answered = None
        visible = None
        while not session.done.wait(.02):
            require(monotonic()-start < 36 and validate() == child, 'scope-or-timeout')
            prompt = session.prompt
            if prompt and prompt is not answered:
                app, label, reply = prompt
                require(not approvals, 'repeated-prompt')
                require(app == 'explorer.exe', 'wrong-app')
                require(label.startswith('Выбрать «'), 'wrong-verb')
                for name, n in observer.names.items():
                    if n and label == f'Выбрать «{name}»':
                        raise Rejected('wrong-target-'+str(n))
                permitted = [name for name, n in observer.names.items()
                             if n == 0 and label == f'Выбрать «{name}»']
                require(not approvals and app == 'explorer.exe' and len(permitted) == 1
                        and not observer.observed(), 'approval-denied')
                approvals.extend(permitted)
                answered = prompt
                reply(True)
            if calls and not visible and observer.observed():
                visible = monotonic()
        selected = observer.observed()
        end = monotonic()
        require(bool(session.speech.words), 'no-speech')
        require(stats['select'], stats.get('reason', 'no-selection-plan'))
        if not approvals:
            require(session.message != 'Уточни, включить или выключить', 'unsupported-state')
            require(session.message != 'Не нашёл однозначного совпадения', 'ambiguous')
            require(session.message != 'Окно изменилось', 'changed')
            raise Rejected('no-consent')
        require(calls, 'no-call')
        require(selected, 'no-selection')
        require(session.count == 1, 'verification-failed')
        require(session.outcome == 'done', 'session-error')
        require(selected and len(calls) == len(approvals) == session.sent == session.count == 1
                and session.outcome == 'done', 'unverified')
        return {'selected': True, 'scripted_approvals': len(approvals), 'actions': len(calls),
                'pcm_ms': len(pcm)//32, 'observed_ms': round(((visible or end)-start)*1000)}
    finally:
        session.cancel()
        session.join()
        session.discard()


def subject(pcm):
    require(Path(sys.executable).resolve() == PYTHON.resolve(), 'interpreter')
    import pywin32_bootstrap
    import win32api
    import win32event
    import desk_session
    from desk_engine import Engine
    from desk_intent import PRIME
    from desk_resident import screen_models
    from next_giga import Worker
    require(Path(desk_session.__file__).resolve().parent == ROOT/'src', 'source')
    with ExitStack() as stack:
        mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
        stack.callback(mutex.Close)
        require(win32api.GetLastError() != 183, 'busy')
        worker = intelligence = None
        if pcm:
            worker = Worker(desktop=True)
            stack.callback(worker.close)
            engine = stack.enter_context(Engine())
            engine.prime(PRIME)
            intelligence = engine, screen_models()
        with fixture() as (folder, files, state), explorer(folder, state) as scope:
            return trial(stack, scope, files, pcm, worker, intelligence)


def run(release, preflight):
    if release is None and ROOT == PROJECT:
        return start(preflight)
    inventory = json.loads((release/'installed.json').read_text('utf-8'))
    version = ctypes.create_unicode_buffer(64)
    size = ctypes.c_uint(len(version))
    require(not ctypes.windll.msi.MsiGetProductInfoExW(
        inventory['product'], None, 2, 'VersionString', version, ctypes.byref(size))
        and version.value == inventory['version'], 'version')
    for name, expected in inventory['files'].items():
        if name.startswith('src/') or name in ('.local/py/python.exe', '.local/py/python312._pth'):
            file = ROOT/name
            require(file.resolve().is_relative_to(ROOT) and
                    hashlib.sha256(file.read_bytes()).hexdigest() == expected, 'installed-source')
    return start(preflight)


def start(preflight):
    pcm = b''
    if not preflight:
        from check_desktop_flow import sound
        pcm = sound(REQUEST)
        require(16000 < len(pcm) < 400000, 'stimulus')
    source = ['--source'] if ROOT == PROJECT else []
    result = subprocess.run([PYTHON, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(), '--subject', *source],
                            input=pcm, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            timeout=150, cwd=ROOT)
    # No provider errors, window titles, transcripts or arbitrary child output.
    record = json.loads(result.stdout.splitlines()[-1])
    require(isinstance(record, dict) and all((k == 'reason' and v in FAILURES) or
            k in ('preflight', 'items', 'actions', 'selected', 'scripted_approvals',
                  'pcm_ms', 'observed_ms', 'failed') and type(v) in (int, bool)
            for k, v in record.items()), 'invalid-report')
    print(json.dumps(record))
    return result.returncode


if __name__ == '__main__':
    if sys.argv[1:] in (['--subject'], ['--subject', '--source']):
        try:
            print(json.dumps(subject(sys.stdin.buffer.read())), flush=True)
        except Exception as error:
            reason = str(error) if isinstance(error, Rejected) else 'native'
            print(json.dumps({'failed': True, 'reason': reason}), flush=True)
            sys.exit(1)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument('--installed', type=Path, help='registered release inventory folder')
        mode.add_argument('--source', action='store_true', help='development code only')
        parser.add_argument('--preflight', action='store_true', help='check the folder and UIA only')
        args = parser.parse_args()
        try:
            sys.exit(run(args.installed, args.preflight))
        except Exception as error:
            reason = str(error) if isinstance(error, Rejected) else 'native'
            print(json.dumps({'failed': True, 'reason': reason}))
            sys.exit(1)
