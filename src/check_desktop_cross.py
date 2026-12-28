"""Independent cross-window check from recorded synthetic PCM and packaged modules."""
from contextlib import ExitStack
from pathlib import Path
import tempfile
import sys
import subprocess
from time import sleep, monotonic
from unittest.mock import patch


def subject(folder, root, browser):
    import importlib.util
    import pywin32_bootstrap
    import win32gui
    import win32api
    import win32event
    from desk_access import Window, owner, Refused, clean
    import desk_session
    import desk_windows
    from next_giga import Worker
    from desk_intent import PRIME
    from desk_engine import Engine
    import desk_resident
    from next_relevance import Retrieval
    assert Path(desk_session.__file__).resolve().is_relative_to(root)
    with ExitStack() as stack:
        lock = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
        stack.callback(lock.Close)
        assert win32api.GetLastError() != 183
        if desk_windows.candidates('calculatorapp.exe'):
            raise RuntimeError('Calculator already in use')
        chrome = Window.active()
        assert chrome.browser and chrome.pid == int(browser)
        approved = {chrome}
        def inventory():
            return [(w, clean(win32gui.GetWindowText(w.hwnd), 112)) for w in approved
                    if owner(w.hwnd) == w.pid]
        original = desk_session.execute
        def scoped(access, scene, action, *a, **k):
            if (scene.window not in approved or not (
                    action.op == 'switch' and action.window in approved
                    or action.op == 'launch' and action.value == 'Calculator'
                    or action.op in ('maximize', 'restore', 'minimize') and scene.window == chrome)):
                raise Refused('Monitor denied out-of-scope operation')
            result = original(access, scene, action, *a, **k)
            if action.op == 'launch' and desk_windows.hosts(result.scene.window, 'calculatorapp.exe'):
                approved.add(result.scene.window)
            if result.scene.window not in approved:
                raise Refused('Unexpected foreground')
            return result
        stack.enter_context(patch('desk_ground.inventory', inventory))
        stack.enter_context(patch('desk_windows.inventory', inventory))
        stack.enter_context(patch.object(desk_session, 'execute', scoped))
        worker = Worker(desktop=True)
        stack.callback(worker.close)
        e = stack.enter_context(Engine())
        e.prime(PRIME)
        r = getattr(desk_resident, 'screen_models', Retrieval)()
        memory = None
        # Use the same verified shell fixture as the standalone Explorer
        # test. Explicit path only, without adding development modules to
        # the private interpreter's path.
        probe = Path(__file__).resolve().parents[1]/'bench/explorer/check.py'
        spec = importlib.util.spec_from_file_location('folder_fixture', probe)
        fixture = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixture)
        outcomes = []
        def speak(index):
            nonlocal memory
            data = (folder/f'{index}.raw').read_bytes()
            def report(name, value):
                if name in ('sent', 'observed', 'fault', 'plan'):
                    print(name, value, flush=True)
            window = Window.active()
            assert window in approved
            s = desk_session.Session(window, worker, lambda: (e, r), memory=memory, report=report)
            t = monotonic()
            s.begin()
            try:
                for i in range(0, len(data), 1280):
                    s.feed(data[i:i+1280])
                    sleep(max(0, t+(i+1280)/32000-monotonic()))
                s.release()
                assert s.done.wait(timeout=31)
                print('case', index, s.speech.words, s.outcome, s.message, flush=True)
                outcomes.append((s.outcome, s.sent, s.count))
                memory = s.memory
            finally:
                s.cancel()
                s.join()
                e.forget()
        folder_path, _, state = stack.enter_context(fixture.fixture())
        directory, _, verify = stack.enter_context(fixture.explorer(folder_path, state, source=chrome))
        verify()
        try:
            approved.add(directory)
            # Set up the task, only via the two approved test handles.
            from desk_access import Access
            for attempt in range(4):
                if chrome.valid():
                    break
                assert directory.valid()
                desk_windows.try_focus(Access(), chrome, directory, lambda: True)
                for _ in range(12):
                    if chrome.valid():
                        break
                    sleep(.05)
            assert chrome.valid()
            speak(0)
            minimized = bool(win32gui.IsIconic(chrome.hwnd))
            print('Observed minimized', minimized, flush=True)
            assert minimized
            if desk_windows.candidates('calculatorapp.exe') & approved:
                calculator = Window.active() in desk_windows.candidates('calculatorapp.exe') & approved
                print('Observed Calculator foreground', calculator, flush=True)
                assert calculator
                speak(1)
                print('Observed Chrome foreground', chrome.valid(), flush=True)
            if chrome.valid():
                speak(2)
                maximized = win32gui.GetWindowPlacement(chrome.hwnd)[1] == 3
                print('Observed maximized', maximized, flush=True)
                assert maximized
            assert outcomes == [('done', 2, 2), ('done', 1, 1), ('done', 1, 1)], outcomes
        finally:
            for w in desk_windows.candidates('calculatorapp.exe') & approved:
                win32gui.PostMessage(w.hwnd, 0x10, 0, 0)
            sleep(.35)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--subject']:
        subject(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
    else:
        from check_desktop_browser import Browser
        from check_desktop_flow import sound
        root = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix='ImperioBridge-') as name:
            for n, text in enumerate(('Убери пока это окно на панель задач и открой калькулятор',
                                      'Переключись в окно Google Chrome', 'Разверни на весь экран')):
                (Path(name)/f'{n}.raw').write_bytes(sound(text))
            with Browser() as b:
                subprocess.run([root/'.local/py/python.exe', '-I', '-B', '-X', 'utf8',
                                str(Path(__file__).resolve()), '--subject', name, root, str(b.pid)],
                               check=True, timeout=160)
