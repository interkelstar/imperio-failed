"""Opt-in Win32 disclosure trial with the development or installed private interpreter."""
import argparse
import commctrl as tv
from contextlib import contextmanager
import ctypes as c
from ctypes import wintypes as w
from dataclasses import replace
from hashlib import sha256
from importlib import import_module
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
BASE = HERE.parents[2]
TITLE = 'Imperio isolated tree '
LABEL = 'Section '


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def emit(**row):
    print(json.dumps(row), flush=True)


def runtime_root(installed):
    """Keep installed tests on the packaged interpreter, modules and search path."""
    root = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio' if installed else BASE
    require(root.resolve(strict=True) == root and (root != BASE) == installed,
            'Unexpected runtime root')
    if installed:
        host = root/'bin/Imperio.exe'
        require(host.is_file() and host.resolve(strict=True) == host, 'Missing installed host')
    require(sys.flags.isolated and sys.flags.utf8_mode and sys.dont_write_bytecode
            and Path(sys.executable).resolve(strict=True) == root/'.local/py/python.exe'
            and sys.path and all(p and Path(p).resolve().is_relative_to(root) for p in sys.path)
            and Path(tv.__file__).resolve(strict=True) == root/'.local/py/win32/lib/commctrl.py',
            'Foreign interpreter or search path')
    return root


def module_hashes(root):
    require(runtime_root(root != BASE) == root, 'Unexpected module root')
    hashes = {}
    for name in ('desk_access', 'desk_actions', 'desk_session', 'desk_review', 'desk_expand',
                 'desk_windows', 'focus', 'next_child', 'next_uia'):
        module = import_module(name)
        path = Path(module.__file__).resolve(strict=True)
        require(path == root/'src'/(name+'.py') and
                Path(module.__spec__.origin).resolve(strict=True) == path, 'Foreign module')
        hashes[name] = sha256(path.read_bytes()).hexdigest()
    return hashes


def native_report(sibling, node, children, relation, states, count):
    """Keep the fixture oracle independent of Action, UIA and expected outcomes."""
    names = {sibling: 'other', node: 'target', children[0]: 'first', children[1]: 'second', 0: 'none'}
    mask = tv.TVIS_EXPANDED | tv.TVIS_EXPANDPARTIAL | tv.TVIS_SELECTED
    flags, direct = states
    # Selection and EXPANDEDONCE may remain set on a closed parent.
    opened = bool(flags & tv.TVIS_EXPANDED)
    visible = []
    current = relation(tv.TVGN_FIRSTVISIBLE, 0)
    while current and len(visible) <= 4:
        visible.append(current)
        current = relation(tv.TVGN_NEXTVISIBLE, current)
    caret = relation(tv.TVGN_CARET, 0)
    checks = dict(
        count=count == 4 and len(names) == 5,
        state=bool(flags & tv.TVIS_SELECTED) and not flags & tv.TVIS_EXPANDPARTIAL
              and (flags & mask) == (direct & mask),
        roots=(relation(tv.TVGN_ROOT, 0) == sibling and relation(tv.TVGN_NEXT, sibling) == node
               and not relation(tv.TVGN_NEXT, node)),
        children=(relation(tv.TVGN_CHILD, node) == children[0]
                  and relation(tv.TVGN_NEXT, children[0]) == children[1]
                  and not relation(tv.TVGN_NEXT, children[1])
                  and all(relation(tv.TVGN_PARENT, row) == node for row in children)),
        selected=caret == node,
        viewport=visible == [sibling, node] + (children if opened else []))
    return dict(stable=all(checks.values()), opened=opened, checks=checks,
                visible=[names.get(v, 'unknown') for v in visible], caret=names.get(caret, 'unknown'),
                state_bits=[flags & mask, direct & mask])


def pipe_commands(read, commands, signal):
    """Keep the queue authoritative when two writes share a wakeup or a read."""
    def publish(command):
        commands.put(command)
        signal()

    pending = b''
    while True:
        packet = read(64)
        if not packet:
            publish(b'invalid' if pending else b'exit')
            return
        pending += packet
        while pending.startswith(b'observe\n'):
            pending = pending[8:]
            publish(b'observe')
        if not b'observe\n'.startswith(pending):
            publish(b'invalid')
            return


def pump(win, gui, api, signal, commands, events, observe, clock=monotonic):
    """Wait for a private pipe wakeup or window work, including synchronous UIA calls."""
    start = clock()
    ready = False
    while clock() < start+65 and gui.IsWindow(win):
        if gui.PumpWaitingMessages() or not gui.IsWindow(win):
            return 1
        if not ready and clock() >= start+.25:
            events.clear()
            observe()
            ready = True
        try:
            command = commands.get_nowait()
        except Empty:
            due = start + (65 if ready else .25)
            delay = max(1, int((due-clock())*1000))
            code = api.MsgWaitForMultipleObjectsEx((signal,), delay, api.QS_ALLINPUT,
                                                   0x0004)  # MWMO_INPUTAVAILABLE
            require(code in (api.WAIT_OBJECT_0, api.WAIT_OBJECT_0+1, api.WAIT_TIMEOUT),
                    'Fixture message wait failed')
            continue
        if command == b'exit':
            gui.DestroyWindow(win)
            return 0
        require(ready and command == b'observe', 'Unexpected fixture request')
        observe()
    return 1


def fixture(token):
    """A native common control reports its own state over private pipes."""
    require(len(token) == 16 and sys.stdin.buffer.readline(40) == (token+'\n').encode('ascii'),
            'Missing fixture handshake')
    import pywintypes  # Load pywintypes312.dll from the private runtime.
    import win32api, win32con as wc, win32event, win32gui as gui

    class TVItem(c.Structure):
        _fields_ = [('mask', w.UINT), ('handle', w.HANDLE), ('state', w.UINT),
                    ('stateMask', w.UINT), ('text', w.LPWSTR), ('length', c.c_int),
                    ('icon', c.c_int), ('selectedIcon', c.c_int), ('children', c.c_int),
                    ('param', w.LPARAM)]

    class Insert(c.Structure):
        _fields_ = [('parent', w.HANDLE), ('after', w.HANDLE), ('item', TVItem)]

    class Header(c.Structure):
        _fields_ = [('sender', w.HWND), ('identifier', c.c_size_t), ('code', c.c_int)]

    flags = (w.DWORD * 2)(8, 2)  # ICC_TREEVIEW_CLASSES
    require(c.windll.comctl32.InitCommonControlsEx(c.byref(flags)), 'Tree control unavailable')
    instance = win32api.GetModuleHandle(None)
    tree = None
    events = []
    activity = dict(activations=0, deactivations=0, focus_events=0)
    ui = c.windll.user32
    for query in (ui.GetForegroundWindow, ui.GetActiveWindow, ui.GetFocus):
        query.restype = w.HWND

    def handle(hwnd, msg, wp, lp):
        if msg == wc.WM_ACTIVATE:
            activity['activations' if wp & 0xffff else 'deactivations'] += 1
        if msg == wc.WM_SETFOCUS:
            activity['focus_events'] += 1
        if msg == wc.WM_NOTIFY and tree and lp:
            header = Header.from_address(lp)
            if header.sender == tree:
                if header.code in (-455, -406):  # TVN_ITEMEXPANDEDW/A
                    events.append('branch')
                if header.code in (-451, -402):  # TVN_SELCHANGEDW/A
                    events.append('selection')
        return gui.DefWindowProc(hwnd, msg, wp, lp)

    cls = gui.WNDCLASS()
    cls.hInstance, cls.lpszClassName, cls.lpfnWndProc = instance, 'TreeTrial'+token, handle
    cls.hbrBackground = wc.COLOR_WINDOW + 1
    gui.RegisterClass(cls)
    win = gui.CreateWindowEx(0, cls.lpszClassName, TITLE+token, wc.WS_OVERLAPPEDWINDOW,
                             70, 70, 560, 345, 0, 0, instance, None)
    style = (wc.WS_CHILD | wc.WS_VISIBLE | wc.WS_BORDER | tv.TVS_HASBUTTONS | tv.TVS_HASLINES
             | tv.TVS_LINESATROOT | tv.TVS_SHOWSELALWAYS | tv.TVS_DISABLEDRAGDROP | tv.TVS_NOTOOLTIPS)
    tree = gui.CreateWindowEx(0, 'SysTreeView32', '', style, 16, 16, 465, 225, win, 21, instance, None)
    send = c.windll.user32.SendMessageW
    send.argtypes = w.HWND, w.UINT, w.WPARAM, w.LPARAM
    send.restype = c.c_ssize_t

    def insert(parent, label, children):
        data = Insert(parent, tv.TVI_LAST, TVItem(mask=tv.TVIF_TEXT | tv.TVIF_CHILDREN,
                                                 text=label, children=children))
        value = send(tree, tv.TVM_INSERTITEMW, 0, c.addressof(data))
        require(value, 'Initialization failed')
        return value

    sibling = insert(tv.TVI_ROOT, 'Other '+token, 0)
    node = insert(tv.TVI_ROOT, LABEL+token, 1)
    children = [insert(node, name+token, 0) for name in ('North ', 'South ')]
    gui.ShowWindow(win, wc.SW_SHOWNORMAL)
    gui.UpdateWindow(win)
    # Do this once, after the control has a visible viewport. No selection,
    # positioning or other repair is allowed after the handshake.
    require(send(tree, tv.TVM_SELECTITEM, tv.TVGN_CARET, node), 'Missing initial native selection')
    send(tree, tv.TVM_SELECTITEM, tv.TVGN_FIRSTVISIBLE, sibling)
    commands = Queue()
    wake = win32event.CreateEvent(None, False, False, None)

    def listen():
        pipe_commands(lambda count: os.read(sys.stdin.fileno(), count), commands,
                      lambda: win32event.SetEvent(wake))

    def observe():
        def relation(code, item):
            return send(tree, tv.TVM_GETNEXTITEM, code, item)
        mask = tv.TVIS_EXPANDED | tv.TVIS_EXPANDPARTIAL | tv.TVIS_SELECTED
        item = TVItem(mask=tv.TVIF_STATE | tv.TVIF_HANDLE, handle=node, stateMask=mask)
        require(send(tree, tv.TVM_GETITEMW, 0, c.addressof(item)), 'Cannot read native row')
        direct = send(tree, tv.TV_FIRST + 39, node, mask)  # TVM_GETITEMSTATE
        facts = native_report(sibling, node, children, relation, (item.state, direct),
                              send(tree, tv.TVM_GETCOUNT, 0, 0))
        foreground, focus = ui.GetForegroundWindow(), ui.GetFocus()
        flags = dict(**activity, foreground=foreground == win, no_foreground=not foreground,
                     active=ui.GetActiveWindow() == win, focus_tree=focus == tree,
                     focus_window=focus == win, no_focus=not focus,
                     visible=bool(gui.IsWindowVisible(win)), enabled=bool(gui.IsWindowEnabled(win)),
                     no_activate=bool(gui.GetWindowLong(win, -20) & 0x08000000),
                     iconic=bool(gui.IsIconic(win)))
        emit(token=token, pid=os.getpid(), hwnd=win, events=events, activity=flags, **facts)

    reader = Thread(target=listen, daemon=True)
    reader.start()
    try:
        return pump(win, gui, win32event, wake, commands, events, observe)
    finally:
        reader.join(.5)
        if not reader.is_alive():
            wake.Close()


def ready_foreground(previous, hwnd, foreground, ours, valid, request, *, clock=monotonic, pause=sleep,
                     separate=False, focus_child=False):
    """Only during setup. Never chase a different foreground or recover a lost one."""
    start = clock()
    samples = dict(previous=0, missing=0, changed=0, fixture=0)
    attempts = []
    first = None
    reason = 'timeout'
    methods = ('native',) if separate else ('tree',) if focus_child else ('uia', 'native')
    while clock()-start < 4:
        if not ours():
            reason = 'identity'
            break
        current = foreground()
        kind = ('fixture' if current == hwnd else 'missing' if not current else
                'previous' if current == previous else 'changed')
        samples[kind] += 1
        if kind == 'changed' or first is not None and kind != 'fixture':
            reason = 'lost' if first is not None else 'changed'
            break
        if kind == 'fixture':
            if not valid():
                reason = 'invalid'
                break
            if first is None:
                first = clock()
            if clock()-first >= .15:
                reason = 'ready'
                break
        elif ((kind == 'previous' or separate and kind == 'missing' and not previous)
              and len(attempts) < len(methods) and clock()-start >= .15+.55*len(attempts)):
            method = methods[len(attempts)]
            result = request(method)
            attempts.append([method, result])
            if result in ('identity', 'changed', 'unsafe'):
                reason = result
                break
            if result == 'acquired':
                first = clock()
        pause(.05)
    return dict(reason=reason, had_previous=bool(previous), samples=samples, attempts=attempts,
                elapsed_ms=round((clock()-start)*1000))


@contextmanager
def owned(*, focus_child=False):
    installed = Path(sys.executable).resolve(strict=True).parents[2] != BASE
    runtime_root(installed)
    import win32gui
    from desk_access import Window, owner, user
    from next_child import keep_child_local
    from next_uia import View

    previous = user.GetForegroundWindow()
    trial = os.environ.get('IMPERIO_FIXTURE_DESKTOP')
    if trial:
        import runpy
        probe = runpy.run_path(str(HERE.with_name('separate.py')))
        require(trial.startswith('ImperioLab_') and probe['own_desktop']() == trial
                and probe['input_is_default']() and not previous, 'Expected empty private desktop')
    token = token_hex(8)
    child = subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', '-u', HERE, '--live',
                              *(['--installed'] if installed else []), '--fixture', token], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
    job = reader = None
    rows = Queue()

    def listen():
        try:
            for line in child.stdout:
                rows.put(json.loads(line))
        finally:
            rows.put(None)

    def ask(value):
        child.stdin.write((value+'\n').encode('ascii'))
        child.stdin.flush()
        row = rows.get(timeout=6)
        require(row and row['pid'] == child.pid and row['token'] == token, 'Wrong child reply')
        return row

    try:
        job = keep_child_local(child)
        reader = Thread(target=listen, daemon=True)
        reader.start()
        initial = ask(token)
        hwnd = initial['hwnd']

        def verify(row, stage, foreground):
            ok = (stage == 'initialization' or foreground) and row['hwnd'] == hwnd and row['stable']
            if not ok:
                emit(stage=stage, foreground=foreground, same_hwnd=row['hwnd'] == hwnd,
                     **{k: row[k] for k in ('checks', 'state_bits', 'caret', 'visible', 'opened', 'events')})
            require(ok, 'Fixture changed')

        verify(initial, 'initialization', None)
        require(not initial['opened'] and not initial['events'], 'Unexpected initial branch state')

        def ours():
            return (child.poll() is None and owner(hwnd) == child.pid
                    and win32gui.GetWindowText(hwnd) == TITLE+token)

        require(ours(), 'Wrong fixture window')
        window = Window.identify(hwnd)
        require(window.pid == child.pid and not window.browser, 'Wrong fixture owner')

        def focused():
            return ours() and user.GetForegroundWindow() == hwnd and window.valid()

        def eligible():
            if not ours():
                return 'identity'
            if (not win32gui.IsWindowVisible(hwnd) or not win32gui.IsWindowEnabled(hwnd)
                    or win32gui.IsIconic(hwnd) or user.GetAncestor(hwnd, 3) != hwnd
                    or win32gui.GetWindowLong(hwnd, -20) & 0x08000000):
                return 'unsafe'
            current = user.GetForegroundWindow()
            if current == hwnd:
                return 'acquired'
            if not current and not trial:
                return 'missing'
            if current != previous:
                return 'changed'

        def request(method):
            status = eligible()
            if status:
                return status
            if method == 'native':
                # Standard activation only, subject to the normal Windows veto.
                return 'accepted' if user.SetForegroundWindow(w.HWND(hwnd)) else 'denied'
            try:
                if method == 'tree':
                    from next_uia import U
                    tree = win32gui.GetDlgItem(hwnd, 21)
                    def verified():
                        return (ours() and tree and owner(tree) == child.pid and
                                win32gui.GetParent(tree) == hwnd and user.GetAncestor(tree, 2) == hwnd
                                and win32gui.GetDlgItem(hwnd, 21) == tree
                                and win32gui.IsWindowVisible(tree) and win32gui.IsWindowEnabled(tree))
                    if not verified():
                        return 'unsafe'
                    target = View(hwnd).api.ElementFromHandle(tree)
                    if (not target or target.CurrentProcessId != child.pid
                            or (int(target.CurrentNativeWindowHandle) & 0xffffffff) != tree
                            or target.CurrentControlType != U.UIA_TreeControlTypeId
                            or target.CurrentIsPassword or not target.CurrentIsKeyboardFocusable
                            or target.CurrentIsOffscreen or not target.CurrentIsEnabled or not verified()):
                        return 'unsafe'
                    status = eligible()
                    if status:
                        return status
                    target.SetFocus()
                    return 'requested'
                root = View(hwnd).api.ElementFromHandle(hwnd)
                if (not root or root.CurrentProcessId != child.pid
                        or (int(root.CurrentNativeWindowHandle) & 0xffffffff) != hwnd
                        or root.CurrentIsPassword or not root.CurrentIsEnabled or root.CurrentIsOffscreen):
                    return 'unsafe'
                status = eligible()
                if status:
                    return status
                root.SetFocus()
                return 'requested'
            except Exception:
                return 'unavailable'

        report = ready_foreground(previous, hwnd, user.GetForegroundWindow, ours,
                                  window.valid, request, separate=bool(trial), focus_child=focus_child)
        accepted = report['reason'] == 'ready' and focused()
        latest = None
        if accepted:
            sample = ask('observe')
            latest = sample['activity']
            accepted = bool(focused() and sample['hwnd'] == hwnd and sample['stable']
                            and not sample['events'] and not sample['opened']
                            and latest['foreground'] and latest['active'])
        emit(stage='foreground', ok=accepted, initial=initial['activity'], final=latest, **report)
        require(accepted, 'No fixture foreground')

        def observe():
            require(focused(), 'Lost foreground')
            row = ask('observe')
            verify(row, 'sample', focused())
            return row['opened'], row['events']

        require(focused(), 'No fixture foreground')
        yield token, window, focused, observe
    finally:
        try:
            child.stdin.close()
            try:
                child.wait(3)
            except subprocess.TimeoutExpired:
                child.terminate()
                child.wait(3)
        finally:
            if job:
                job.Close()
            if reader:
                reader.join(2)
            child.stdout.close()
        require(child.returncode == 0 and reader and not reader.is_alive(), 'Child cleanup failed')


def owner_counts(window, gui, user, owner):
    """After-request sample. Do not retain handles, dimensions or text."""
    counts = dict(self_seen=0, unknown_root=0, owned=0, foreign=0, changed=0, direct=0,
                  visible=0, enabled=0, no_activate=0, empty=0, hidden_disabled=0,
                  hidden_disabled_empty=0, hidden_disabled_no_activate=0, hidden_enabled_empty=0)

    def inspect(handle, _):
        if handle == window.hwnd:
            counts['self_seen'] += 1
            return True
        root = user.GetAncestor(handle, 3)
        if not root:
            counts['unknown_root'] += 1
        if root != window.hwnd:
            return True
        counts['owned'] += 1
        if owner(handle) != window.pid:
            counts['foreign'] += 1
            return True
        try:
            direct = gui.GetWindow(handle, 4) == window.hwnd
            visible = bool(gui.IsWindowVisible(handle))
            enabled = bool(gui.IsWindowEnabled(handle))
            style = gui.GetWindowLong(handle, -16)
            no_activate = bool(gui.GetWindowLong(handle, -20) & 0x08000000)
            left, top, right, bottom = gui.GetWindowRect(handle)
            empty = left == right or top == bottom
            if (user.GetAncestor(handle, 3) != window.hwnd or owner(handle) != window.pid
                    or enabled == bool(style & 0x08000000) or visible != bool(style & 0x10000000)):
                counts['changed'] += 1
                return True
        except gui.error:
            counts['changed'] += 1
            return True
        counts['direct'] += direct
        counts['visible'] += visible
        counts['enabled'] += enabled
        counts['no_activate'] += no_activate
        counts['empty'] += empty
        counts['hidden_disabled'] += not visible and not enabled
        counts['hidden_disabled_empty'] += not visible and not enabled and empty
        counts['hidden_disabled_no_activate'] += not visible and not enabled and no_activate
        counts['hidden_enabled_empty'] += not visible and enabled and empty
        return True

    gui.EnumWindows(inspect, None)
    return counts


def exercise(token, window, focused, observe, diagnose):
    import win32gui
    from desk_access import Refused, owner, user
    from desk_actions import Action
    from desk_session import Session, Speech
    from desk_expand import expandable

    faults, notices, expected, codes, scans, reads = [], [], [], [], [], []

    def ownership():
        # A diagnostic from after the request cannot authorize the earlier operation.
        require(focused(), 'Lost foreground during owner diagnostics')
        hwnd = window.hwnd
        h = win32gui.GetWindow(hwnd, 6)
        details = dict(root_owner=user.GetAncestor(hwnd, 3) == hwnd,
                       enabled=bool(win32gui.IsWindowEnabled(hwnd)),
                       lookup='null' if not h else 'self' if h == hwnd else 'another')
        if h and h != hwnd and owner(h) == window.pid:
            details.update(owned=user.GetAncestor(h, 3) == hwnd,
                           visible=bool(win32gui.IsWindowVisible(h)),
                           popup_enabled=bool(win32gui.IsWindowEnabled(h)))
        details['counts'] = owner_counts(window, win32gui, user, owner)
        require(focused(), 'Lost foreground during owner diagnostics')
        return details

    def report(event, value):
        if event == 'fault':
            faults.append(event)
        if event == 'sent':
            notices.append(value)
            if case == 'withdraw':
                session.speech = replace(session.speech, revision=99, words='Отмена')

    session = Session(window, None, None, report=report)

    def trace(frame, event, args):
        if frame.f_code.co_filename.endswith('desk_expand.py'):
            frame.f_trace_lines = False
            if event == 'exception' and len(codes) < 12:
                codes.append([frame.f_lineno, args[0].__name__])
            if frame.f_code.co_name == '_read':
                if event == 'call':
                    reads.append(dict(pre=frame.f_locals['before_send'], start=monotonic()))
                elif event == 'return':
                    sample = reads[-1]
                    sample['ms'] = round((monotonic()-sample.pop('start'))*1000, 1)
                    if args is not None:
                        sample.update(state=args.item.expanded, shown=len(args.shown))
            # Count only the original guard's own comparisons at dispatch.
            # Do not perform additional native calls on the observing thread.
            if event == 'call' and frame.f_code.co_name == '_no_popup':
                scans.append(dict(self_seen=0, unknown_root=0, owned=0))
            if event == 'return' and frame.f_code.co_name == 'inspect' and scans:
                scope = frame.f_locals
                if scope.get('handle') == window.hwnd:
                    scans[-1]['self_seen'] += 1
                elif not scope.get('root'):
                    scans[-1]['unknown_root'] += 1
                elif scope['root'] == window.hwnd:
                    scans[-1]['owned'] += 1
            return trace

    def worker():
        if diagnose:
            sys.settrace(trace)
        try:
            session._observe()
        finally:
            sys.settrace(None)

    observer = Thread(target=worker, daemon=True)
    initial = request = old_reply = None
    opened = False
    try:
        require(observe() == (False, []), 'Wrong initial fixture state')
        observer.start()
        for n, case in enumerate(('decline', 'withdraw', 'expand', 'decline-collapse', 'collapse')):
            op = 'collapse' if opened else 'expand'
            verb = 'Свернуть раздел' if opened else 'Раскрыть'
            start = monotonic()
            while monotonic()-start < 3:
                require(focused() and not session.done.is_set() and observer.is_alive(), 'Scope lost')
                before = session.scene
                if before and before.captured > start:
                    break
                sleep(.01)
            else:
                raise RuntimeError('No fresh observation')
            require(before.window == window and before.title == TITLE+token and not before.private
                    and not before.incomplete, 'Wrong observation')
            rows = [i for i in before.items if i.name == LABEL+token and i.role == 'TreeItem']
            if len(rows) != 1 or not expandable(rows[0], op):
                emit(stage='eligibility', candidates=len(rows),
                     flags=[[i.visible, i.enabled, sorted(i.ops), i.expanded] for i in rows])
                raise RuntimeError('No eligible tree item')
            item = rows[0]
            require(initial in (None, item.uid) and before.unique(item.uid), 'Replaced branch')
            initial = item.uid
            action = Action(op, item)
            bound = session.speech = Speech(n+1, verb+' '+item.name, True)
            sent, notified = session.sent, len(notices)
            codes.clear()
            scans.clear()
            reads.clear()
            outcomes = Queue()

            def current():
                return focused() and not session.done.is_set() and bound.same_input(session.speech)

            def dispatch():
                try:
                    result = session._dispatch(action, before, current)
                    outcomes.put(('ok', result))
                except InterruptedError:
                    outcomes.put(('interrupted', None))
                except Refused as exc:
                    outcomes.put(('declined' if str(exc) == 'Действие отменено' else 'refused', None))
                except Exception as exc:
                    outcomes.put((type(exc).__name__, None))

            request = Thread(target=dispatch, daemon=True)
            request.start()
            while request.is_alive() and not session.prompt and monotonic()-start < 5:
                require(current(), 'Stale request')
                sleep(.01)
            prompt = session.prompt
            require(prompt and prompt[:2] == (window.app, f'{verb} «{item.name}»')
                    and current(), 'Review mismatch')
            if old_reply:
                old_reply(True)
            sleep(.08)
            require(observe() == (opened, expected) and session.prompt is prompt and current()
                    and len(notices) == notified and session.sent == sent, 'Unexpected early effect')
            old_reply = prompt[2]
            replied = monotonic()
            old_reply(not case.startswith('decline'))
            request.join(6)
            reply_ms = round((monotonic()-replied)*1000, 1)
            require(not request.is_alive() and not outcomes.empty(), 'Request timeout')
            reason, result = outcomes.get_nowait()
            success = case in ('expand', 'collapse')
            wanted = 'ok' if success else 'interrupted' if case == 'withdraw' else 'declined'
            if success:
                opened = not opened
                expected.append('branch')
            sleep(.12)
            actual, events = observe()
            wanted_ids = tuple(sorted(i.uid for i in result.scene.items if i.visible and
                                      i.role == 'TreeItem' and i.name in ('North '+token, 'South '+token)
                                      )) if result and opened else ()
            verified = bool(result and result.verified and result.changed
                            and len(wanted_ids) == 2*int(opened) and result.disclosed == wanted_ids
                            and result.scene.by_id(initial).expanded == int(opened))
            attempts = session.sent - sent
            ok = (reason == wanted and verified == success and actual == opened and events == expected
                  and attempts == int(success) and session.prompt is None and not session.done.is_set()
                  and not faults and notices[notified:] == ([op] if success or case == 'withdraw' else []))
            emit(case=case, ok=ok, outcome=reason, attempts=attempts, verified=verified,
                 observed=actual, native_events=events, diagnostics=codes,
                 owner_sample=ownership() if diagnose else None,
                 dispatch_scans=scans, reads=reads, reply_ms=reply_ms, notices=notices[notified:])
            require(ok, 'Unexpected review result')
    finally:
        session.cancel()
        if request and request.ident:
            request.join(3)
        if observer.ident:
            observer.join(3)
        require(not observer.is_alive() and not (request and request.is_alive()), 'Worker still active')
        session.discard()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', required=True, action='store_true')
    parser.add_argument('--installed', action='store_true')
    parser.add_argument('--diagnose', action='store_true')
    parser.add_argument('--focus-child', action='store_true')
    parser.add_argument('--fixture', help=argparse.SUPPRESS)
    args = parser.parse_args()
    trial = os.environ.get('IMPERIO_FIXTURE_DESKTOP')
    if trial:
        import runpy
        probe = runpy.run_path(str(HERE.with_name('separate.py')))
        require(trial.startswith('ImperioLab_') and probe['own_desktop']() == trial
                and probe['input_is_default'](), 'Fixture escaped the test desktop')
    root = runtime_root(args.installed)
    c.windll.user32.SetProcessDpiAwarenessContext(c.c_void_p(-4))
    if args.fixture:
        return fixture(args.fixture)
    hashes = module_hashes(root)
    import win32api, win32event
    lock = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        require(win32api.GetLastError() != 183, 'Another input owner is running')
        emit(source=not args.installed, installed=args.installed, scripted=True, hashes=hashes)
        with owned(focus_child=args.focus_child) as context:
            exercise(*context, args.diagnose)
        require(hashes == module_hashes(root), 'Runtime changed during trial')
    finally:
        lock.Close()
    emit(completed=True)


if __name__ == '__main__':
    raise SystemExit(main())
