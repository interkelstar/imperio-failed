r"""Live synthetic UIA approval checks in one owned Qt process.

Run .local\py\python.exe -I -B -X utf8 bench\revision\forms.py --source
or pass the installation root instead. Add --check for imports only.
Use --boundaries for the separate grouped and scrolled field fixture.
Only Session observation and application run. Actions and approvals are scripted.
No host, speech, model, input hooks, keyboard, mouse or other UI targets.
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
from threading import Thread
from time import monotonic, sleep


HERE = Path(__file__).resolve()
CASES = ('plain', 'toggle', 'decline', 'disabled', 'visible',
         'prompt-edit', 'prompt-name', 'dispatch-edit', 'dispatch-name')
BOUNDARIES = ('sibling', 'scrolled')


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def emit(**data):
    print(json.dumps(data, ensure_ascii=False), flush=True)


def fixture(token, boundaries):
    """Report Qt state over the private pipe, independently of UI Automation."""
    from PySide6.QtCore import QTimer, QSignalBlocker
    from PySide6.QtWidgets import (QApplication, QCheckBox, QGroupBox, QLineEdit,
                                   QPushButton, QScrollArea, QWidget)
    app = QApplication([])
    form = QWidget()
    form.setWindowTitle('Imperio form '+token)
    if boundaries:
        form.setFixedSize(370, 260)
        actions = QGroupBox('Actions', form)
        actions.setGeometry(5, 5, 360, 120)
        fields = QGroupBox('Fields', form)
        fields.setGeometry(5, 130, 360, 120)
        scroll = QScrollArea(fields)
        scroll.setGeometry(8, 24, 340, 85)
        contents = QWidget()
        contents.setFixedSize(300, 480)
        scroll.setWidget(contents)
    else:
        form.setFixedSize(370, 190)
        actions = contents = form
    button = QPushButton('Probe '+token, actions)
    button.setGeometry(25, 25 if boundaries else 20, 310, 38)
    check = QCheckBox('Flag '+token, actions)
    check.setGeometry(25, 72, 310, 32)
    # Absolute positions keep the button and every other exposed item fixed
    # when this empty Edit appears. Never request the field's contents.
    field = QLineEdit(contents)
    field.setGeometry(25, 120, 310, 34)
    field.hide()
    events = []
    def clicked():
        events.append('invoke')
        button.setEnabled(False)
    button.clicked.connect(clicked)
    check.toggled.connect(lambda _: events.append('toggle'))
    pending = Queue()
    def listen():
        for line in sys.stdin.buffer:
            pending.put(line.decode('ascii').strip())
        pending.put('exit')
    def state():
        clipped = boundaries and not scroll.viewport().rect().intersects(
            field.geometry().translated(contents.pos()))
        emit(pid=os.getpid(), hwnd=int(form.winId()), token=token,
             enabled=button.isEnabled(), renamed=button.text() != 'Probe '+token,
             checked=check.isChecked(), visible=field.isVisible(),
             writable=field.isEnabled(), events=events, clipped=clipped)
    def poll():
        try:
            command = pending.get_nowait()
        except Empty:
            return
        if boundaries and command in BOUNDARIES:
            button.setFocus()
            field.setGeometry(12, 340 if command == 'scrolled' else 12, 270, 34)
            field.show()
            scroll.verticalScrollBar().setValue(0)
        elif not boundaries and command in CASES:
            button.setEnabled(True)
            button.setText('Probe '+token)
            with QSignalBlocker(check):
                check.setChecked(False)
            field.setEnabled(command != 'disabled')
            field.setVisible(command in ('visible', 'disabled'))
            button.setFocus()
        elif command == 'edit':
            field.show()
        elif command == 'name':
            button.setText('Other '+token)
        elif command != 'observe':
            app.quit()
            return
        QTimer.singleShot(200 if command == 'observe' else 60, state)
    Thread(target=listen, daemon=True).start()
    timer = QTimer()
    timer.timeout.connect(poll)
    timer.start(8)
    form.show()
    form.raise_()
    form.activateWindow()
    QTimer.singleShot(180, state)
    QTimer.singleShot(60000, app.quit)
    return app.exec()


@contextmanager
def owned_form():
    import win32gui
    from desk_access import Window, owner, user
    from next_child import keep_child_local
    from next_uia import View
    token = token_hex(5)
    prev = user.GetForegroundWindow()
    child = subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', '-u', HERE,
                              *sys.argv[1:], '--fixture', token],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    replies = Queue()
    def listen():
        for line in child.stdout:
            replies.put(json.loads(line))
        replies.put(None)
    job = reader = None
    try:
        job = keep_child_local(child)
        reader = Thread(target=listen, daemon=True)
        reader.start()
        first = replies.get(timeout=8)
        require(first and first['pid'] == child.pid and first['token'] == token, 'Wrong child')
        hwnd = first['hwnd']
        def ours():
            return (child.poll() is None and owner(hwnd) == child.pid
                    and win32gui.GetWindowText(hwnd) == 'Imperio form '+token)
        require(ours(), 'Fixture identity missing')
        window = Window.identify(hwnd)
        def focused():
            return ours() and window.valid()
        if not focused() and user.GetForegroundWindow() == prev:
            element = View(hwnd).api.ElementFromHandle(hwnd)
            if ours() and user.GetForegroundWindow() == prev and element.CurrentProcessId == child.pid:
                element.SetFocus()
                sleep(.2)
        def ask(command):
            require(focused(), 'Fixture lost focus')
            child.stdin.write((command+'\n').encode('ascii'))
            child.stdin.flush()
            row = replies.get(timeout=3)
            require(row and row['pid'] == child.pid and row['hwnd'] == hwnd
                    and row['token'] == token and focused(), 'Fixture changed')
            return row
        require(focused(), 'No fixture foreground')
        yield token, window, focused, ask
    finally:
        try:
            child.stdin.close()
        except OSError:
            pass
        try:
            child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            child.terminate()
            child.wait(timeout=3)
        finally:
            if job:
                job.Close()
            if reader:
                reader.join(2)
            child.stdout.close()


def exercise(case, token, win, focused, ask, prior):
    from desk_actions import Action
    from desk_access import Refused
    from desk_session import Session

    before = ask(case)
    deny_before_review = case == 'visible' or case in BOUNDARIES
    require(before['events'] == prior and before['enabled'] and not before['checked']
            and not before['renamed'] and before['visible'] == (deny_before_review or case == 'disabled')
            and before['clipped'] == (case == 'scrolled')
            and before['writable'] == (case != 'disabled'), 'Invalid initial state')
    toggle = case == 'toggle'
    op = 'toggle' if toggle else 'invoke'
    name = ('Flag ' if toggle else 'Probe ')+token
    expected = ('Включить' if toggle else 'Нажать')+' «'+name+'»'
    sent, reviews, faults = [], [], []
    def mutate(phase):
        if case.startswith(phase+'-'):
            change = case.split('-')[1]
            row = ask(change)
            require(row['events'] == prior and (row['renamed'] if change == 'name' else
                    row['visible'] and row['writable']), 'Mutation failed')
    def report(event, value):
        if event == 'sent':
            require(focused() and value == op and not sent and reviews == [True], 'Invalid dispatch')
            sent.append(op)
            mutate('dispatch')
        elif event == 'fault':
            faults.append(event)

    session = Session(win, None, None, report=report)
    def current():
        return not session.done.is_set() and focused()
    # Do not call begin(). Only the production UIA apartment is needed.
    observer = Thread(target=session._observe, daemon=True)
    request = None
    observer.start()
    replies = Queue()
    try:
        require(session.seen_scene.wait(5) and current(), 'No initial scene')
        scene = session.scene
        require(scene.window == win and not scene.private and not scene.incomplete, 'Wrong scene')
        role, pattern = ('CheckBox', 'Toggle') if toggle else ('Button', 'Invoke')
        rows = [r for r in scene.items if r.name == name and r.role == role and r.visible
                and r.enabled and r.complete_name and r.uid and pattern in r.ops]
        require(len(rows) == 1, 'Expected one synthetic control')
        action = Action(op, rows[0], '1' if toggle else '')
        def apply():
            try:
                replies.put((session._dispatch(action, scene, current), ''))
            except Refused as exc:
                replies.put((None, str(exc)))
            except InterruptedError:
                replies.put((None, session.message))
        request = Thread(target=apply, daemon=True)
        request.start()
        deadline = monotonic()+8
        handled = None
        while request.is_alive():
            require(focused() and monotonic() < deadline, 'Request interrupted')
            prompt = session.prompt
            if prompt and prompt is not handled:
                require(not reviews and prompt[:2] == (win.app, expected) and not deny_before_review,
                        'Unexpected approval request')
                handled = prompt
                mutate('prompt')
                require(current() and session.prompt is prompt, 'Review expired')
                reviews.append(case != 'decline')
                prompt[2](reviews[0])
            request.join(.01)
        result, refusal = replies.get_nowait()
    finally:
        session.cancel()
        if request:
            request.join(2)
        observer.join(3)
        require(not observer.is_alive() and not (request and request.is_alive()), 'Thread still active')
        session.discard()
    after = ask('observe')
    positive = case in ('plain', 'toggle', 'disabled')
    reason = ('Действие отменено' if case == 'decline' else 'Окно изменилось' if case.endswith('name')
              else 'Проверь поля формы и нажми вручную')
    # A late field refusal can precede or follow the dispatch observer.
    # The independent Qt signal count, never that observer, proves delivery.
    expected_sent = ([op],) if positive or case.startswith('dispatch-') else ([],)
    if case == 'prompt-edit':
        expected_sent = ([], [op])
    ok = (not faults and reviews == ([] if deny_before_review else [case != 'decline'])
          and sent in expected_sent
          and after['events'] == prior+([op] if positive else [])
          and after['enabled'] == (not positive or toggle) and after['checked'] == toggle
          and ((result is not None and result.verified == toggle and not refusal) if positive
               else result is None and refusal == reason))
    emit(case=case, ok=ok, reviews=reviews, dispatch_observer=sent, signals=after['events'][len(prior):],
         verified=result.verified if result else None, expected_refusal=refusal == reason,
         visible_edit=after['visible'], clipped=after['clipped'], renamed=after['renamed'], faults=len(faults))
    require(ok, 'Unexpected result for '+case)
    return after['events']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('installation', type=Path, nargs='?')
    group.add_argument('--source', action='store_true')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--boundaries', action='store_true')
    parser.add_argument('--fixture', help=argparse.SUPPRESS)
    args = parser.parse_args()
    root = HERE.parents[2] if args.source else args.installation.resolve(strict=True)
    if not args.source:
        require(root != HERE.parents[2] and (root/'bin/Imperio.exe').is_file(), 'Use a package or --source')
    exe = root/'.local/py/python.exe'
    if Path(sys.executable).resolve() != exe:
        return subprocess.call([exe, '-I', '-B', '-X', 'utf8', '-u', HERE, *sys.argv[1:]], timeout=75)
    require(sys.flags.isolated and sys.dont_write_bytecode
            and all(Path(d).resolve().is_relative_to(root) for d in sys.path), 'Foreign interpreter path')
    if args.fixture:
        require(not args.check and len(args.fixture) == 10, 'Invalid fixture arguments')
        return fixture(args.fixture, args.boundaries)
    cases = BOUNDARIES if args.boundaries else CASES
    import desk_access, desk_actions, desk_session
    import win32api, win32event
    hashes = {}
    for module in (desk_access, desk_actions, desk_session):
        path = Path(module.__file__).resolve()
        require(path == root/'src'/(module.__name__+'.py'), 'Foreign module')
        hashes[module.__name__] = sha256(path.read_bytes()).hexdigest()
    require(hasattr(desk_access.Access, 'require_invoke'), 'This package predates the form guard')
    emit(checked=True, source=args.source, cases=len(cases), live=not args.check, hashes=hashes)
    if args.check:
        return 0
    lock = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        require(win32api.GetLastError() != 183, 'Another input owner is running')
        with owned_form() as form:
            prior = []
            for case in cases:
                prior = exercise(case, *form, prior)
    finally:
        lock.Close()
    emit(completed=True, source=args.source, cases=len(cases))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
