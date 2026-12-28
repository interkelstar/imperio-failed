r"""Measure UIA cancellation against an unresponsive, owned Qt provider.

Run .local\py\python.exe -I -B -X utf8 bench\revision\provider.py --source
or pass the installation root instead. --check only verifies the imports.
No microphone, model, input hook, keyboard, mouse or control activation.
"""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
from queue import Empty, Queue
from secrets import token_hex
import subprocess
import sys
from threading import Event, Thread
from time import perf_counter as clock, sleep
from unittest.mock import patch


HERE = Path(__file__).resolve()
STALL = 6.
CLIENTS = ('CUIAutomation', 'CUIAutomation8')


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def emit(**data):
    print(json.dumps(data), flush=True)


def ms(seconds):
    return round(seconds * 1000, 2)


def fixture(token):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QPushButton, QWidget
    app = QApplication([])
    form = QWidget()
    form.setWindowTitle('Imperio UIA '+token)
    form.setFixedSize(330, 100)
    button = QPushButton('Before '+token, form)
    button.setGeometry(25, 30, 280, 40)
    commands = Queue()
    def listen():
        for line in sys.stdin.buffer:
            commands.put(line.strip())
        commands.put(b'exit')
    def poll():
        try:
            command = commands.get_nowait()
        except Empty:
            return
        if command == b'stall':
            # Only this disposable window's event loop stops serving UIA.
            emit(event='stall', when=clock())
            sleep(STALL)
            button.setText('After '+token)
            emit(event='resumed', when=clock())
        else:
            app.quit()
    Thread(target=listen, daemon=True).start()
    timer = QTimer()
    timer.timeout.connect(poll)
    timer.start(10)
    form.show()
    form.raise_()
    form.activateWindow()
    QTimer.singleShot(200, lambda: emit(event='ready', token=token, hwnd=int(form.winId()), pid=os.getpid()))
    QTimer.singleShot(40000, app.quit)
    return app.exec()


@contextmanager
def owned_provider():
    import win32gui
    from desk_access import Window, owner, user
    from next_child import keep_child_local
    from next_uia import View
    token = token_hex(6)
    previous = user.GetForegroundWindow()
    child = subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', '-u', HERE,
                              *sys.argv[1:], '--fixture', token],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    replies = Queue()
    def listen():
        for line in child.stdout:
            replies.put(json.loads(line))
        replies.put(None)
    def receive(event, timeout=9):
        row = replies.get(timeout=timeout)
        require(row and row['event'] == event, 'Unexpected provider reply')
        return row
    job = reader = None
    try:
        job = keep_child_local(child)
        reader = Thread(target=listen, daemon=True)
        reader.start()
        first = receive('ready')
        require(first['token'] == token and first['pid'] == child.pid, 'Wrong process')
        hwnd = first['hwnd']
        def ours():
            return (child.poll() is None and owner(hwnd) == child.pid
                    and win32gui.GetWindowText(hwnd) == 'Imperio UIA '+token)
        require(ours(), 'Wrong window')
        window = Window.identify(hwnd)
        if not window.valid() and user.GetForegroundWindow() == previous:
            element = View(hwnd).api.ElementFromHandle(hwnd)
            if ours() and user.GetForegroundWindow() == previous and element.CurrentProcessId == child.pid:
                element.SetFocus()
                sleep(.2)
        def stall():
            require(ours() and window.valid(), 'Fixture lost focus')
            child.stdin.write(b'stall\n')
            child.stdin.flush()
            return receive('stall')['when']
        require(ours() and window.valid(), 'No fixture foreground')
        yield token, window, stall, receive
    finally:
        try:
            child.stdin.close()
        except OSError:
            pass
        try:
            child.wait(timeout=8)
        except subprocess.TimeoutExpired:
            child.terminate()
            child.wait(timeout=4)
        finally:
            if job:
                job.Close()
            if reader:
                reader.join(2)
            child.stdout.close()
        require(child.returncode == 0 and not (reader and reader.is_alive()), 'Provider did not exit cleanly')


def measure(kind, token, win, stall, receive):
    import desk_access
    import desk_session
    from comtypes.client import CreateObject
    from desk_access import U
    warm, arm, entered, returned = Event(), Event(), Event(), Event()
    times, data = {}, dict(client=kind)
    class Observed(desk_access.Access):
        def __init__(self):
            if kind == 'CUIAutomation8':
                api = CreateObject(U.CUIAutomation8, interface=U.IUIAutomation2)
                api.ConnectionTimeout = 1200
                api.TransactionTimeout = 2600
                data.update(connection_ms=api.ConnectionTimeout, transaction_ms=api.TransactionTimeout)
                require((api.ConnectionTimeout, api.TransactionTimeout) == (1200, 2600), 'Wrong deadlines')
            else:
                api = CreateObject(U.CUIAutomation, interface=U.IUIAutomation)
            # Only the COM factory differs. Build the production cache and
            # conditions on the selected interface in the observer's own MTA.
            with patch.object(desk_access, 'CreateObject', lambda *args, **kwargs: api):
                super().__init__()
            require(self.api is api, 'Unexpected UIA client')

        def snapshot(self, window):
            require(window == win, 'Foreign target')
            if not warm.is_set():
                start = clock()
                scene = super().snapshot(window)
                data['warm_ms'] = ms(clock()-start)
                require(has_marker(scene, 'Before'), 'No initial marker')
                warm.set()
                return scene
            if returned.is_set():
                return super().snapshot(window)
            require(arm.wait(5), 'Missing stall signal')
            times['start'] = clock()
            entered.set()
            try:
                scene = super().snapshot(window)
                data['snapshot'] = ('before' if has_marker(scene, 'Before') else
                                    'after' if has_marker(scene, 'After') else 'incomplete')
                return scene
            except Exception as exc:
                data['snapshot'] = type(exc).__name__
                if hasattr(exc, 'hresult'):
                    data['hresult'] = hex(exc.hresult & 0xffffffff)
                raise
            finally:
                times['returned'] = clock()
                returned.set()

    def has_marker(scene, label):
        return (scene.window == win and not scene.private and not scene.incomplete
                and any(i.visible and i.role == 'Button' and i.name == label+' '+token for i in scene.items))

    @contextmanager
    def observation():
        session = desk_session.Session(win, None, None)
        observer = Thread(target=session._observe, daemon=True)
        with patch.object(desk_session, 'Access', Observed):
            observer.start()
            try:
                yield session, observer
            finally:
                session.cancel()
                arm.set()
                observer.join(15)
                require(not observer.is_alive(), 'UIA apartment did not drain')
                session.discard()

    with observation() as (session, observer):
        require(session.seen_scene.wait(5) and warm.is_set() and not session.done.is_set(), 'Warmup failed')
        paused = stall()
        arm.set()
        require(entered.wait(2), 'Snapshot did not enter during stall')
        sleep(.2)
        cancel = clock()
        session.cancel()
        stopped = clock()
        require(session.done.is_set() and session.released.is_set(), 'Cancellation failed')
        observer.join(15)
        drained = clock()
        require(not observer.is_alive() and returned.is_set(), 'Blocked observer')
        resumed = receive('resumed')['when']
        data.update(stall_ms=ms(resumed-paused), snapshot_ms=ms(times['returned']-times['start']),
                    pending_at_cancel=cancel < times['returned'],
                    cancel_ms=ms(stopped-cancel), drain_after_cancel_ms=ms(drained-stopped),
                    start_after_stall_ms=ms(times['start']-paused),
                    drained_before_resume=drained < resumed)
        require(paused <= times['start'] < cancel < resumed and resumed-paused >= STALL-.01,
                'Invalid stall interval')
    require(win.valid(), 'Lost foreground during suspension')
    start = clock()
    with observation() as (session, _):
        require(session.seen_scene.wait(5) and not session.done.is_set()
                and has_marker(session.scene, 'After'), 'Recovery failed')
        data.update(recovery_ms=ms(clock()-start), recovered=True)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('installation', type=Path, nargs='?')
    group.add_argument('--source', action='store_true')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--fixture', help=argparse.SUPPRESS)
    args = parser.parse_args()
    root = HERE.parents[2] if args.source else args.installation.resolve(strict=True)
    if not args.source:
        require(root != HERE.parents[2] and (root/'bin/Imperio.exe').is_file(), 'Use a package or --source')
    exe = root/'.local/py/python.exe'
    if Path(sys.executable).resolve() != exe:
        return subprocess.call([exe, '-I', '-B', '-X', 'utf8', '-u', HERE, *sys.argv[1:]], timeout=100)
    require(sys.flags.isolated and sys.dont_write_bytecode
            and all(Path(d).resolve().is_relative_to(root) for d in sys.path), 'Foreign interpreter path')
    if args.fixture:
        require(not args.check and len(args.fixture) == 12, 'Invalid fixture arguments')
        return fixture(args.fixture)
    import desk_access, desk_session
    import psutil, win32api, win32event
    hashes = {}
    for module in (desk_access, desk_session):
        path = Path(module.__file__).resolve()
        require(path == root/'src'/(module.__name__+'.py'), 'Foreign module')
        hashes[module.__name__] = sha256(path.read_bytes()).hexdigest()
    for name in (*CLIENTS, 'IUIAutomation', 'IUIAutomation2'):
        require(hasattr(desk_access.U, name), 'Missing UIA interface')
    emit(checked=True, source=args.source, hashes=hashes, live=not args.check)
    if args.check:
        return 0
    controller = psutil.Process()
    lock = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        require(win32api.GetLastError() != 183, 'Another input owner is running')
        for kind in CLIENTS:
            with owned_provider() as provider:
                data = measure(kind, *provider)
            require(not controller.children(recursive=True), 'A provider is still running')
            emit(**data, children=0)
    finally:
        lock.Close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
