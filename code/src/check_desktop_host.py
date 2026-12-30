"""Exercise the same Qt activation path, models and tools with a generated input device.

The controller owns an isolated browser. The subject can run from a package
without access to Piper, the development runtime, a microphone or saved prefs.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic as clock, sleep


def subject(folder, expected, long, restarts=False):
    from imperio_desktop import Host, QApplication, MUTEX, win32api, win32event
    from desk_preferences import Choices
    from desk_keys import F8, ESC, user
    from desk_access import Window
    import desk_session
    import desk_engine
    import psutil
    from unittest.mock import patch
    from threading import Event
    import sounddevice
    import win32gui

    assert Path(desk_session.__file__).resolve().is_relative_to(expected)
    app = QApplication([])
    mutex = win32event.CreateMutex(None, False, MUTEX)
    if win32api.GetLastError() == 183:
        raise RuntimeError('Another input owner')
    target_pid = int((folder/'owner').read_text())
    target = Window.active()
    assert target.pid == target_pid and target.browser
    events, peaks = [], []
    def report(name, data):
        if name == 'audio':
            peaks.append(data['age_ms'])
        elif name not in ('decoder', 'speech'):
            events.append([name, data])

    class Device:
        def __init__(self):
            self.inputs = []
        def __call__(self, session):
            data = self.inputs.pop(0)
            if isinstance(data, str):
                if data == 'overflow':
                    for _ in range(31):
                        session.feed(bytes(1280))
                else:
                    session.frames.fail(data)
                return
            start = clock()
            for i in range(0, len(data), 1280):
                if session.released.is_set():
                    break
                session.feed(data[i:i+1280])
                sleep(max(0, start+(i+1280)/32000-clock()))
            session.released.wait(5)
    device = Device()
    def safe(access, before, action, *args, **kwargs):
        if before.window != target or action.op not in ('tab', 'up', 'down', 'bottom', 'top', 'new'):
            raise AssertionError('Out of test scope')
        try:
            return execute(access, before, action, *args, **kwargs)
        except desk_session.Refused as exc:
            import traceback
            location = traceback.extract_tb(exc.__traceback__)[-1]
            events.append(['refusal',[action.op,location.name,location.lineno]])
            raise
    execute = desk_session.execute
    asking = Event()
    original_ask = desk_engine.Engine.ask
    def observe_request(engine, *args, **kwargs):
        asking.set()
        try:
            return original_ask(engine, *args, **kwargs)
        finally:
            asking.clear()
    # Discard deliberately erases the panel message before this observer
    # can join a gesture. Capture only synthetic failure information while
    # running this isolated subject. Never instrument an ordinary launch.
    original_end = desk_session.Session._end
    def observe_end(session):
        if session.outcome == 'error':
            events.append(['failure', [session.message, session.speech.words, session.speech.lost_guard,
                                       session.speech.epoch, session.epoch, session.speech.revised]])
        original_end(session)
    path = folder / 'measurements.jsonl'
    def append(label, data):
        with path.open('a', encoding='utf8') as file:
            file.write(json.dumps([label, data], ensure_ascii=False)+'\n')
    def caption():
        if not target.valid():
            raise RuntimeError('Test context lost')
        return win32gui.GetWindowText(target.hwnd)
    def spin(until, timeout=20):
        end = clock()+timeout
        while not until():
            if clock() >= end:
                raise TimeoutError
            app.processEvents()
            sleep(.008)
    def wait(t):
        end = clock()+t
        spin(lambda: clock() >= end)
    start = clock()
    with patch.object(sounddevice, 'RawInputStream', side_effect=AssertionError) as mic, \
         patch.object(desk_engine.Engine, 'ask', observe_request), \
         patch.object(desk_session.Session, '_end', observe_end), \
         patch.object(desk_session, 'execute', safe), \
         patch('desk_ground.inventory', return_value=[]):
        host = Host(app, source=device, native=False, prefs=Choices(activation='hold'), report=report)
        panel = host.panel
        try:
            spin(lambda: panel.state in ('ready', 'error'), 65)
            assert panel.enabled and panel.state == 'ready'
            children = psutil.Process().children(recursive=True)
            append('ready', [round(1000*(clock()-start)), len(children)])
            assert not device.inputs and not events and not host.session
            def activate(index):
                assert target.valid()
                asking.clear()
                data = (folder/f'{index}.raw').read_bytes()
                device.inputs.append(data)
                panel.key(F8, True)
                s = host.session
                assert s
                spin(lambda: not device.inputs)
                return s, len(data)/32000
            def complete(index):
                events.clear()
                peaks.clear()
                s, duration = activate(index)
                wait(duration+.04)
                panel.key(F8, False)
                spin(lambda: not host.session and not host.draining, 34)
                wait(.32)
                append('turn', [index, s.outcome, s.message, round(max(peaks, default=0)), events, caption()])
                assert not s.audio_fault and not any(e[0] == 'fault' for e in events)
            s, _ = activate(0)
            spin(asking.is_set)
            t = clock()
            panel.key(ESC, True)
            assert s.done.is_set() and s.released.is_set()
            append('escape', round((clock()-t)*1000, 2))
            panel.key(ESC, False)
            panel.key(F8, False)
            complete(0)
            complete(1)
            host.models(False)
            spin(lambda: panel.state == 'off')
            assert host.pool.engine is None and not mic.called
            complete(2)
            assert panel.state == 'ready'
            if long:
                # Direct comparisons with the independent window caption, no
                # access to the agent's scene or model for success criteria.
                import re
                def check_scroll(bottom):
                    pos, end = map(int, re.search(r'· (\d+)/(\d+)', caption()).groups())
                    return pos == (end if bottom else 0)
                for code in ('device', 'overflow', 'device_overflow'):
                    before = caption()
                    device.inputs.append(code)
                    panel.key(F8, True)
                    broken = host.session
                    assert broken
                    spin(lambda: broken.done.is_set() and not host.session)
                    panel.key(F8, False)
                    append('fault', [code, broken.audio_fault, before == caption()])
                    assert before == caption() and broken.audio_fault == code
                    complete(1)
                    assert check_scroll(True)
                    complete(3)
                    assert check_scroll(False)
                for _ in range(3):
                    old, _ = activate(0)
                    spin(asking.is_set)
                    panel.key(F8, False)
                    complete(1)
                    assert old.done.is_set() and caption().startswith('Wind shelter') and check_scroll(True)
                    complete(3)
                    assert check_scroll(False)
                # Stop the recognition child and the language worker on
                # separate turns, then use the same UI callbacks as the tray.
                host.pool.worker.interrupt()
                spin(lambda: not panel.enabled and panel.state == 'error')
                panel.toggle_models()
                spin(lambda: panel.enabled and panel.state == 'ready', 60)
                complete(1)
                assert check_scroll(True)
                host.pool.engine.proc.terminate()
                spin(lambda: panel.state == 'error')
                panel.toggle_models()
                spin(lambda: panel.state == 'ready', 60)
                complete(3)
                assert check_scroll(False)
                append('recovery', True)
                if restarts:
                    for i in range(4):
                        complete(1)
                        assert check_scroll(True)
                        host.pool.engine.proc.terminate()
                        spin(lambda: panel.state == 'error')
                        panel.toggle_models()
                        spin(lambda: panel.state == 'ready', 60)
                        complete(3)
                        assert check_scroll(False)
                        append('repeat_recovery', i+1)
            children.extend(psutil.Process().children(recursive=True))
            s, _ = activate(0)
            spin(asking.is_set)
            t = clock()
        finally:
            host.close()
            mutex.Close()
        append('shutdown', [round(1000*(clock()-t)), sum(p.is_running() for p in children), mic.called])
        assert all(not p.is_running() for p in children) and not mic.called


def run(root, gui=False, long=False, restarts=False):
    from check_desktop_browser import Browser
    from check_desktop_flow import sound
    from time import monotonic
    clips = [sound(t) for t in ('переключись на соседнюю вкладку справа', 'прокрути до самого низа',
                                'вернись обратно', 'вернись в начало страницы')]
    with tempfile.TemporaryDirectory(prefix='ImperioHost-') as name, Browser() as browser:
        folder = Path(name)
        (folder/'owner').write_text(str(browser.pid))
        for index, blob in enumerate(clips):
            (folder/f'{index}.raw').write_bytes(blob)
        exe = root/('bin/Imperio.exe' if gui else '.local/py/python.exe')
        p = subprocess.Popen([str(exe), '-I', '-B', '-X', 'utf8', str(Path(__file__).resolve()),
                              '--subject', name, str(root), *(['--long'] if long else []),
                              *(['--restarts'] if restarts else [])], cwd=folder)
        start = monotonic()
        last = ''
        while p.poll() is None:
            v = browser.title()
            if v != last:
                print(round(1000*(monotonic()-start)), v, flush=True)
                last = v
            if monotonic()-start > (680 if restarts else 380 if long else 150):
                p.terminate()
                raise TimeoutError
            sleep(.01)
        if (folder/'measurements.jsonl').is_file():
            print((folder/'measurements.jsonl').read_text(encoding='utf8'))
        assert p.returncode == 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['--subject']:
        subject(Path(sys.argv[2]), Path(sys.argv[3]), '--long' in sys.argv, '--restarts' in sys.argv)
    else:
        root = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
        repeat = '--restarts' in sys.argv
        run(root, (root/'bin/Imperio.exe').is_file(), '--long' in sys.argv or repeat, repeat)
