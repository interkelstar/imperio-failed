"""A real WPF controller, hidden list and two reviewed UIA operations."""
import argparse
from contextlib import contextmanager
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
from queue import Queue
from secrets import token_hex
import subprocess
import sys
import tempfile
from threading import Event, Thread
from time import monotonic, sleep


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCAL = ROOT/'.local'
PANEL = HERE/'Panel.cs'
FW = Path(os.environ['SystemRoot'])/'Microsoft.NET/Framework64/v4.0.30319'
LIBS = ('mscorlib.dll', 'System.dll', 'System.Core.dll', 'System.Xaml.dll',
        'WPF/WindowsBase.dll', 'WPF/PresentationCore.dll', 'WPF/PresentationFramework.dll',
        'WPF/UIAutomationTypes.dll', 'WPF/UIAutomationProvider.dll')
BUTTON = 'Show samples'
ITEMS = ('Ivory', 'Sand', 'Indigo')
CASES = ('approve', 'decline', 'stale', 'disable', 'unlinked')


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def emit(**info):
    print(json.dumps(info, allow_nan=False), flush=True)


def digest(path):
    check(path.resolve(strict=True) == path, 'Unexpected file path')
    return sha256(path.read_bytes()).hexdigest()


def environment(work):
    env = {k: os.environ[k] for k in ('SystemRoot','WINDIR','PROCESSOR_ARCHITECTURE','NUMBER_OF_PROCESSORS')}
    env.update(PATH=str(Path(env['SystemRoot'])/'System32'), TEMP=str(work), TMP=str(work),
               USERPROFILE=str(work), LOCALAPPDATA=str(work), APPDATA=str(work))
    return env


def build():
    check(LOCAL.resolve(strict=True) == LOCAL and FW.resolve(strict=True) == FW, 'Unexpected tool path')
    work = Path(tempfile.mkdtemp(dir=LOCAL, prefix='list-provider-'))
    check(work.resolve(strict=True) == work and not any(work.iterdir()), 'Private directory required')
    app = work/'Paper.exe'
    source = digest(PANEL)
    libraries = [FW/path for path in LIBS]
    check(all(p.resolve(strict=True) == p for p in libraries), 'Unexpected framework path')
    subprocess.run([FW/'csc.exe', '/noconfig', '/nostdlib+', '/target:exe', '/platform:x64',
                    '/checked+', '/nologo', '/optimize+', '/warnaserror+',
                    *(f'/reference:{p}' for p in libraries), f'/out:{app}', PANEL],
                   env=environment(work), cwd=work, check=True, timeout=30,
                   creationflags=subprocess.CREATE_NO_WINDOW)
    check(source == digest(PANEL), 'Fixture changed during compilation')
    expected = digest(app)
    emit(build=work.name, fixture_sha256=source, image_sha256=expected)
    return app, expected


@contextmanager
def owned(app, expected, linked):
    import win32gui
    from desk_access import Window, owner, user
    from next_child import keep_child_local

    token = token_hex(12)
    title = 'Imperio list ' + token
    check(digest(app) == expected, 'Fixture image changed')
    child = subprocess.Popen([app, token, 'linked' if linked else 'ordinary'], cwd=app.parent,
                             env=environment(app.parent), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    replies = Queue()
    job = reader = None

    def listen():
        try:
            for line in child.stdout:
                replies.put(line.decode('ascii').strip().split())
        finally:
            replies.put(None)

    def send(command):
        child.stdin.write((command+'\n').encode('ascii'))
        child.stdin.flush()

    def receive(timeout):
        row = replies.get(timeout=timeout)
        check(row and len(row) == 11 and row[0] == token and int(row[1]) == child.pid, 'Wrong child')
        return tuple(map(int, row[2:]))

    try:
        job = keep_child_local(child)
        reader = Thread(target=listen, daemon=True)
        reader.start()
        send(token)
        hwnd, *first = receive(12)
        emit(stage='startup', owner=owner(hwnd) == child.pid, active=first[5],
             foreground=user.GetForegroundWindow() == hwnd, visible=first[3],
             buttons=first[6], initial=first[2], hits=first[4])
        check(hwnd and child.poll() is None and owner(hwnd) == child.pid
              and win32gui.GetWindowText(hwnd) == title and user.GetForegroundWindow() == hwnd,
              'No genuine foreground fixture')
        window = Window.identify(hwnd)
        check(window.pid == child.pid and window.app == 'paper.exe' and not window.browser,
              'Unexpected process')

        def focused():
            return (child.poll() is None and owner(hwnd) == child.pid
                    and user.GetForegroundWindow() == hwnd and win32gui.GetWindowText(hwnd) == title
                    and window.valid())

        def observe(expected_opens, expected_choices, *, disable=False):
            check(focused(), 'Fixture lost focus')
            send('disable' if disable else 'observe')
            observed, *state = receive(4)
            check(observed == hwnd and focused(), 'Fixture changed')
            counts, index, visible, hits, active, button, enabled = (
                state[:2], state[2], state[3], state[4], state[5], state[6], state[7])
            emit(invokes=counts[0], selections=counts[1], index=index, visible=visible, hits=hits,
                 active=active, button=button, enabled=enabled)
            check(counts == [expected_opens, expected_choices] and index == 2*expected_choices
                  and visible == expected_opens and active == button == 1 and enabled == int(not disable)
                  and (disable or hits == expected_opens * len(ITEMS)), 'Independent WPF observation failed')

        check(first == [0,0,0,0,0,1,1,1], 'Initial WPF state or activation failed')
        yield window, title, focused, observe
    finally:
        try:
            child.stdin.close()
        except OSError:
            pass
        try:
            child.wait(timeout=4)
        except subprocess.TimeoutExpired:
            child.terminate()
            child.wait(timeout=4)
        finally:
            if job:
                job.Close()
            if reader:
                reader.join(2)
            child.stdout.close()
        check(child.returncode == 0 and reader and not reader.is_alive(), 'Fixture cleanup failed')


def failure(exc):
    """Only print exception classes and local product lines. Never log a UI string."""
    seen = set()
    while exc and id(exc) not in seen:
        seen.add(id(exc))
        tb = exc.__traceback__
        while tb:
            code = tb.tb_frame.f_code
            path = Path(code.co_filename)
            if path.parent in (ROOT/'src', HERE):
                emit(error=type(exc).__name__, file=path.name, method=code.co_name, line=tb.tb_lineno)
            tb = tb.tb_next
        exc = exc.__context__


def target(scene, window, title, opened=False):
    check(scene and scene.window == window and scene.title == title and not scene.private
          and not scene.incomplete and not scene.duplicates, 'Scene mismatch')
    button, = (r for r in scene.items if r.role == 'Button')
    listing, = (r for r in scene.items if r.role == 'List')
    rows = tuple(r for r in scene.items if r.role == 'ListItem')
    check(len(scene.items) == 5 and button.name == BUTTON and button.visible
          and listing.name == 'Paper samples' and listing.visible == opened
          and tuple(r.name for r in rows) == ITEMS and all(r.visible == opened for r in rows)
          and tuple(r.selected for r in rows) == (True,False,False), 'Unexpected scene controls')
    return button, listing, rows


def inspect(window, title, focused, linked):
    """Preflight on a private COM apartment. No prompt or pattern actuation."""
    import comtypes
    from desk_access import Access, Changed, ROLES, U
    from desk_actions import Action
    from desk_review import ReviewWatch
    from desk_reveal import RevealWatch

    def read():
        check(focused(), 'Initial focus missing')
        access = Access()
        access.cancelled = lambda: not focused()
        before = access.snapshot(window)
        check(before.window == window and before.title == title and focused(), 'Wrong initial window')
        root = access._native_root
        meta = access.structure.Clone()
        meta.TreeFilter = access.api.RawViewCondition
        raw = root.FindAllBuildCache(U.TreeScope_Descendants, access.api.RawViewCondition, meta)
        check(raw.Length <= 32 and focused(), 'Oversized raw tree')
        roles = [ROLES.get(raw.GetElement(i).CachedControlType, 'Unknown') for i in range(raw.Length)]
        emit(stage='tree', raw=roles,
             scene=[dict(role=r.role, visible=r.visible, enabled=r.enabled,
                         named=bool(r.name), selected=r.selected, ops=sorted(r.ops)) for r in before.items])
        wnd = root.GetCurrentPattern(U.UIA_WindowPatternId).QueryInterface(U.IUIAutomationWindowPattern)
        emit(stage='window', modal=bool(wnd.CurrentIsModal), state=wnd.CurrentWindowInteractionState,
             ready=U.WindowInteractionState_ReadyForUserInteraction)
        button, listing, _ = target(before, window, title)
        el = access.refs[button.uid]
        relation = el.CurrentControllerFor
        length = relation.Length if relation else 0
        matches = length == 1 and access.api.CompareElements(
            access.refs[listing.uid], relation.GetElement(0))
        emit(stage='controller', length=length, same_provider=bool(matches))
        check(matches if linked else length == 0, 'Unexpected controller relation')
        action = Action('invoke', button, list_step=True)
        now = access.snapshot(window)
        review = ReviewWatch(access, before, now, action, Event())
        try:
            proof = RevealWatch(access, review, focused)
        except Changed as exc:
            if linked:
                raise
            tb, failed_link = exc.__traceback__, False
            while tb:
                code = tb.tb_frame.f_code
                if Path(code.co_filename) == ROOT/'src/desk_reveal.py' and code.co_name == '_relationship':
                    failed_link = True
                tb = tb.tb_next
            check(failed_link and review.revoked.is_set(), 'Wrong reason for stopping unlinked disclosure')
            return
        check(linked, 'Unlinked disclosure passed preflight')
        try:
            proof.verify(access, access.snapshot(window), focused)
        finally:
            proof.invalidate()

    result = Queue()

    def worker():
        comtypes.CoInitializeEx(0)
        try:
            read()
            result.put(True)
        except Exception as exc:
            failure(exc)
            result.put(False)
        finally:
            comtypes.CoUninitialize()

    thread = Thread(target=worker, daemon=True)
    thread.start()
    thread.join(12)
    check(not thread.is_alive() and not result.empty() and result.get_nowait(), 'UIA preflight failed')
    emit(stage='preflight', ok=True, linked=linked)


def dispatch(case, window, title, focused, observe):
    from desk_access import Refused
    from desk_actions import Action
    from desk_session import Session, Speech
    from desk_reveal import RevealWatch

    notices, faults, approvals = [], [], []

    def report(event, value):
        if event == 'sent':
            notices.append(value)
        elif event == 'fault':
            faults.append(value[-1])

    session = Session(window, None, None, report=report, list_observer=RevealWatch)
    speech = session.speech = Speech(1, 'Show samples and select Indigo', True)
    session.release()
    session.flushed.set()
    observer = Thread(target=session._observe, daemon=True)
    request = None

    def current():
        return not session.done.is_set() and speech.same_input(session.speech) and focused()

    def step(action, before, answer):
        nonlocal request
        start = monotonic()
        result = Queue()
        choosing = action.op == 'choose'
        expected = 'Выбрать «Indigo»' if choosing else 'Нажать «Show samples» и проверить появление списка'
        check(current() and session.prompt is None, 'Stale start')

        def submit():
            try:
                result.put(('returned', session._dispatch(action, before, current)))
            except Refused as exc:
                result.put(('declined' if str(exc) == 'Действие отменено' else 'refused', None))
            except InterruptedError:
                result.put(('interrupted', None))
            except Exception as exc:
                failure(exc)
                result.put(('exception', None))

        request = Thread(target=submit, daemon=True)
        request.start()
        while request.is_alive() and not session.prompt and monotonic() - start < 8:
            sleep(.005)
        prompt = session.prompt
        emit(stage=action.op, prompt=bool(prompt), pre_ms=round((monotonic()-start)*1000, 2))
        if answer == 'unlinked':
            check(not prompt, 'Review offered without a controller')
        else:
            check(prompt and prompt[:2] == (window.app, expected) and current(), 'Missing or wrong review')
            if approvals:
                approvals[0](True)
            observe(int(choosing), 0)
            check(session.prompt is prompt and request.is_alive() and session.sent == int(choosing),
                  'Old approval changed the task')
            approvals.append(prompt[2])
            if answer == 'stale':
                session.speech = Speech(2, 'Cancelled', True)
            elif answer == 'disable':
                observe(1, 0, disable=True)
            prompt[2](answer != 'decline')
            prompt[2](True)
        request.join(8)
        check(not request.is_alive() and not result.empty() and session.prompt is None, 'Review timeout')
        status, receipt = result.get_nowait()
        emit(stage=action.op, status=status, sent=session.sent, notices=notices, faults=faults,
             verified=bool(receipt and receipt.verified), elapsed_ms=round((monotonic()-start)*1000, 2))
        check(focused() and not faults, 'Lost scope or UIA fault')
        if answer == 'approve':
            check(status == 'returned' and receipt and receipt.verified and receipt.changed
                  and current(), 'Unverified effect')
        elif answer == 'disable':
            check(status in ('refused','interrupted') and receipt is None, 'Disabled target accepted')
        else:
            wanted = dict(stale='interrupted', unlinked='refused', decline='declined')
            check(status == wanted[answer] and receipt is None, 'Unexpected approval outcome')
        return receipt

    try:
        observer.start()
        check(session.seen_scene.wait(5) and current(), 'No initial session observation')
        before = session.scene
        button, _, rows = target(before, window, title)
        opened = step(Action('invoke', button, list_step=True), before,
                      'unlinked' if case == 'unlinked' else 'approve')
        count = int(case != 'unlinked')
        check(session.sent == count and notices == ['invoke']*count, 'Wrong Invoke count')
        observe(count, 0)
        if opened:
            _, _, visible = target(opened.scene, window, title, True)
            check(opened.disclosed == tuple(r.uid for r in rows) == tuple(r.uid for r in visible),
                  'Row identities changed')
            selected = step(Action('choose', visible[2], list_step=True), opened.scene, case)
            count += int(case == 'approve')
            if selected:
                check(selected.scene.by_id(rows[2].uid).selected and not selected.scene.by_id(rows[0].uid).selected,
                      'Selection receipt mismatch')
            sleep(.2)
            observe(1, count-1, disable=case == 'disable')
        check(session.sent == count and notices == ['invoke', 'choose'][:count] and not faults
              and len(approvals) == (0 if case == 'unlinked' else 2), 'Unexpected operation or prompt')
    finally:
        session.cancel()
        if request:
            request.join(4)
        observer.join(4)
        check(not observer.is_alive() and not (request and request.is_alive()), 'Session owner still active')
        session.discard()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--build', action='store_true')
    group.add_argument('--inspect', action='store_true')
    group.add_argument('--live', choices=(*CASES, 'all'))
    args = parser.parse_args()
    check(sys.flags.isolated and sys.flags.dont_write_bytecode
          and Path(sys.executable).resolve() == LOCAL/'py/python.exe'
          and all(Path(p).resolve().is_relative_to(ROOT) for p in sys.path), 'Private Python required')

    def offline(event, args):
        if event in ('socket.connect','socket.sendto','socket.getaddrinfo','socket.bind'):
            raise OSError('Offline experiment')

    sys.addaudithook(offline)
    app, expected = build()
    if args.build:
        check(not {'comtypes','desk_access','torch','onnxruntime'} & sys.modules.keys(), 'Unexpected import')
        return
    # UIA rectangles are physical pixels. Match the other native probes in
    # this short-lived controller process only, before any UIA/COM import.
    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    import pywin32_bootstrap
    import win32api
    import win32event
    mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        check(win32api.GetLastError() != 183, 'Another input owner')
        import comtypes.client
        comtypes.client.gen_dir = None
        import desk_access, desk_actions, desk_review, desk_reveal, desk_session
        modules = (desk_access, desk_actions, desk_review, desk_reveal, desk_session)
        hashes = {}
        for module in modules:
            path = Path(module.__file__).resolve()
            check(path == ROOT/'src'/(module.__name__+'.py'), 'Foreign product module')
            hashes[module.__name__] = digest(path)
        emit(sources=hashes, scripted=True)
        for case in CASES if args.live == 'all' else [args.live or 'inspect']:
            emit(case=case)
            connected = case != 'unlinked'
            with owned(app, expected, connected) as context:
                window, title, focused, observe = context
                observe(0, 0)
                inspect(window, title, focused, connected)
                observe(0, 0)
                if args.live:
                    dispatch(case, *context)
            check(all(digest(ROOT/'src'/(name+'.py')) == value for name,value in hashes.items()),
                  'Product changed during the trial')
            emit(case=case, ok=True, closed=True)
    finally:
        mutex.Close()


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        failure(exc)
        raise SystemExit(1) from None
