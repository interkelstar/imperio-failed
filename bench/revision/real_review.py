r"""Live review lifetime check with an isolated, in-memory Qt window.

Run .local\py\python.exe -I -B -X utf8 bench\revision\real_review.py --source --live
or use the installed private interpreter and --installation <root> --live.
Only the fixture's TogglePattern may receive input. No voice, inference,
keyboard, pointer, host, user profile, or physical confirmation is involved.
The controller supplies answers to Session.prompt. It does not replace
_approve, _dispatch, _submit, the observing apartment, or the UIA executor.
"""
import argparse
from contextlib import contextmanager
from dataclasses import replace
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
CASES = ('approve', 'approve-again', 'decline', 'revision', 'revision-at-send',
         'replace-open', 'replace-at-send', 'fresh-approve', 'fresh-reverse')
APPROVED = {'approve', 'approve-again', 'fresh-approve', 'fresh-reverse'}
TITLE = 'Imperio isolated review '
LABEL = 'Guides '


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def emit(**row):
    print(json.dumps(row, ensure_ascii=False), flush=True)


def fixture(token):
    """Only Qt knows which concrete widget fired, independently of UIA."""
    require(len(token) == 16 and sys.stdin.buffer.readline(40) == (token+'\n').encode('ascii'),
            'Missing private fixture pipe')
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QCheckBox, QWidget

    app = QApplication([])
    form = QWidget()
    form.setWindowTitle(TITLE + token)
    form.setFixedSize(385, 148)
    boxes, events = [], []
    for index in range(3):
        box = QCheckBox((LABEL if index < 2 else 'Border ') + token, form)
        box.setGeometry(24, 24 if index < 2 else 78, 340, 36)
        box.toggled.connect(lambda checked, i=index: events.append([i, int(checked)]))
        boxes.append(box)
    boxes[1].hide()
    boxes[2].setFocus()
    commands = Queue()

    def listen():
        for line in sys.stdin.buffer:
            commands.put(line.strip())
        commands.put(b'exit')

    def state():
        emit(pid=os.getpid(), hwnd=int(form.winId()), token=token,
             visible=[i for i, b in enumerate(boxes) if b.isVisible()],
             checked=[int(b.isChecked()) for b in boxes], events=events)

    def tick():
        try:
            cmd = commands.get_nowait()
        except Empty:
            return
        if cmd in (b'replace', b'restore'):
            old = int(cmd == b'restore')
            boxes[2].setFocus()
            boxes[old].hide()
            boxes[1-old].show()
        elif cmd != b'observe':
            app.quit()
            return
        QTimer.singleShot(100 if cmd == b'observe' else 30, state)

    Thread(target=listen, daemon=True).start()
    timer = QTimer()
    timer.timeout.connect(tick)
    timer.start(8)
    form.show()
    form.raise_()
    form.activateWindow()
    QTimer.singleShot(200, state)
    QTimer.singleShot(60000, app.quit)
    return app.exec()


@contextmanager
def owned():
    import win32gui
    from desk_access import Window, owner, user
    from next_child import keep_child_local
    from next_uia import View

    token = token_hex(8)
    previous = user.GetForegroundWindow()
    child = subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', '-u', HERE,
                              *sys.argv[1:], '--fixture', token],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    replies = Queue()
    reader = job = None

    def listen():
        try:
            for line in child.stdout:
                replies.put(json.loads(line))
        finally:
            replies.put(None)

    def send(command):
        child.stdin.write((command+'\n').encode('ascii'))
        child.stdin.flush()

    try:
        job = keep_child_local(child)
        reader = Thread(target=listen, daemon=True)
        reader.start()
        send(token)
        first = replies.get(timeout=8)
        require(first and first['pid'] == child.pid and first['token'] == token, 'Wrong child')
        hwnd = first['hwnd']

        def ours():
            return (child.poll() is None and owner(hwnd) == child.pid
                    and win32gui.GetWindowText(hwnd) == TITLE + token)

        require(ours(), 'Fixture identity missing')
        window = Window.identify(hwnd)
        require(window.pid == child.pid and not window.browser, 'Wrong window owner')

        def focused():
            return ours() and user.GetForegroundWindow() == hwnd and window.valid()

        if not focused() and user.GetForegroundWindow() == previous:
            # Only the private top-level fixture can receive focus.
            root = View(hwnd).api.ElementFromHandle(hwnd)
            if ours() and root.CurrentProcessId == child.pid and user.GetForegroundWindow() == previous:
                root.SetFocus()
                sleep(.2)

        def ask(command):
            require(focused(), 'Fixture lost focus')
            send(command)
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
        require(child.returncode == 0 and not reader.is_alive(), 'Fixture cleanup failed')


def exercise(token, window, focused, ask):
    from desk_access import Changed, Refused
    from desk_actions import Action
    from desk_session import Session, Speech

    # One observer across consecutive reviews. Hold previous callbacks to
    # replay consent while a later request is still waiting for its own reply.
    expected, notices, faults = [], [], []
    previous_reply = request = None
    label = LABEL + token
    initial_uid = None

    def state(command='observe', *, replacement=False):
        row = ask(command)
        if (row['visible'] != [int(replacement), 2] or row['events'] != expected
                or row['checked'] != [len(expected) % 2, 0, 0]):
            emit(ok=False, command=command, qt_events=row['events'], visible=row['visible'],
                 checked=row['checked'], expected=expected)
            raise RuntimeError('Unexpected Qt state')
        return row

    def revise():
        session.speech = replace(session.speech, revision=session.speech.revision+1,
                                 words='Отмена')

    def report(event, value):
        if event == 'fault':
            faults.append(event)
        if event != 'sent':
            return
        notices.append(value)
        require(value == 'toggle' and focused(), 'Unexpected dispatch observer')
        if case == 'revision-at-send':
            revise()
        elif case == 'replace-at-send':
            state('replace', replacement=True)

    session = Session(window, None, None, report=report)
    observer = Thread(target=session._observe, daemon=True)

    def wait_scene(*, replacement=False):
        # Demand a new observation, including after restoration of the first
        # widget. Do not select or interrogate another HWND on loss of focus.
        since = monotonic()
        while monotonic() - since < 3:
            require(focused() and not session.done.is_set() and observer.is_alive(), 'Observation stopped')
            scene = session.scene
            if scene and scene.captured > since:
                require(scene.window == window and not scene.private and not scene.incomplete
                        and scene.title == TITLE + token, 'Invalid fixture scene')
                rows = [r for r in scene.items if r.role == 'CheckBox' and r.name == label and r.visible]
                if len(rows) == 1:
                    item = rows[0]
                    if (item.complete_name and item.enabled and scene.unique(item.uid) and 'Toggle' in item.ops
                            and item.toggle == (0 if replacement else len(expected) % 2)
                            and (initial_uid is None or (item.uid != initial_uid) == replacement)):
                        return scene, item
            sleep(.01)
        raise RuntimeError('No fresh control with the required identity')

    try:
        state()
        observer.start()
        for index, case in enumerate(CASES):
            before, target = wait_scene()
            if initial_uid is None:
                initial_uid = target.uid
            action = Action('toggle', target, str(1 - target.toggle))
            verb = 'Включить' if action.value == '1' else 'Выключить'
            bound = session.speech = Speech(2*index+1, verb+' '+label, True)
            sent, notified = session.sent, len(notices)
            outcomes = Queue()

            def current():
                return not session.done.is_set() and bound.same_input(session.speech) and focused()

            def dispatch():
                try:
                    outcomes.put((session._dispatch(action, before, current), 'ok'))
                except InterruptedError:
                    outcomes.put((None, 'interrupted'))
                except Refused as exc:
                    code = ('changed' if str(exc) == str(Changed()) else
                            'declined' if str(exc) == 'Действие отменено' else 'other')
                    outcomes.put((None, code))
                except Exception as exc:
                    outcomes.put((None, type(exc).__name__))

            request = Thread(target=dispatch, daemon=True)
            start = monotonic()
            request.start()
            while request.is_alive() and not session.prompt and monotonic() - start < 4:
                require(current(), 'Lost initial review scope')
                sleep(.005)
            prompt = session.prompt
            require(prompt and prompt[:2] == (window.app, f'{verb} «{label}»')
                    and current(), 'Missing or incorrect review')
            if previous_reply:
                previous_reply(True)
            state()
            require(request.is_alive() and session.prompt is prompt and session.sent == sent
                    and len(notices) == notified, 'Old consent reached a new request')
            reply = previous_reply = prompt[2]
            if case == 'replace-open':
                # Withhold any answer. Only a live observation of the changed
                # control can dismiss the review before its 11-second timeout.
                state('replace', replacement=True)
            else:
                if case == 'revision':
                    revise()
                reply(case != 'decline')
                reply(True)  # Duplicate approval, including after a refusal.
            request.join(4)
            require(not request.is_alive() and session.prompt is None and not outcomes.empty(),
                    'Review did not retire')
            result, reason = outcomes.get_nowait()
            success = case in APPROVED
            wanted = ('ok' if success else 'declined' if case == 'decline'
                      else 'interrupted' if case.startswith('revision') else 'changed')
            swapped = case.startswith('replace')
            if success:
                expected.append([0, int(action.value)])
            if swapped:
                other, row = wait_scene(replacement=True)
                require(row.box == target.box and row.name == target.name and other.title == before.title,
                        'Replacement changed geometry or label')
            observed_qt = state(replacement=swapped)
            if swapped:
                state('restore')
                wait_scene()
                reply(True)  # A late reply after the original widget returned.
                observed_qt = state()
            verified = bool(result and result.verified and result.changed
                            and result.scene.by_id(target.uid).toggle == int(action.value))
            attempted = session.sent - sent
            observed = notices[notified:]
            ok = (reason == wanted and verified == success and (result is not None) == success
                  and not faults and not session.done.is_set() and attempted == int(success)
                  and observed == (['toggle'] if success or case.endswith('-at-send') else []))
            emit(case=case, ok=ok, result=reason, verified=verified, attempts=attempted,
                 observer=observed, qt_events=observed_qt['events'], replaced=swapped,
                 elapsed_ms=round((monotonic()-start)*1000, 2))
            require(ok, 'Unexpected review result for '+case)
        state()
    finally:
        session.cancel()
        if request and request.ident:
            request.join(3)
        if observer.ident:
            observer.join(3)
        require(not observer.is_alive() and not (request and request.is_alive()), 'Worker still running')
        session.discard()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--source', action='store_true')
    group.add_argument('--installation', type=Path)
    parser.add_argument('--live', required=True, action='store_true')
    parser.add_argument('--fixture', help=argparse.SUPPRESS)
    args = parser.parse_args()
    root = HERE.parents[2] if args.source else args.installation.resolve(strict=True)
    if not args.source:
        require(root != HERE.parents[2] and (root/'bin/Imperio.exe').is_file(), 'Invalid installation')
    require(sys.flags.isolated and sys.dont_write_bytecode
            and Path(sys.executable).resolve() == root/'.local/py/python.exe'
            and all(Path(d).resolve().is_relative_to(root) for d in sys.path), 'Foreign interpreter path')
    if args.fixture:
        return fixture(args.fixture)
    import desk_access, desk_actions, desk_session, desk_review
    import win32api, win32event
    hashes = {}
    for module in (desk_access, desk_actions, desk_session, desk_review):
        path = Path(module.__file__).resolve()
        require(path == root/'src'/(module.__name__+'.py'), 'Foreign module')
        hashes[module.__name__] = sha256(path.read_bytes()).hexdigest()
    require(desk_session.ReviewWatch is desk_review.ReviewWatch, 'Missing review guard')
    lock = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        require(win32api.GetLastError() != 183, 'Another input owner is running')
        emit(source=args.source, scripted=True, cases=len(CASES), hashes=hashes)
        with owned() as context:
            exercise(*context)
    finally:
        lock.Close()
    emit(completed=True, cases=len(CASES))


if __name__ == '__main__':
    raise SystemExit(main())
