"""Interrupt the installed controller either side of one real UIA selection.

The test parks the caller at a known boundary. This is a cancellation test,
not a measurement of normal interaction latency. Only disposable local pages.
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Event
from time import monotonic as now, sleep
from unittest.mock import patch


def subject(root, folder, pid):
    from imperio_desktop import Host, QApplication, MUTEX, win32api, win32event
    from desk_preferences import Choices
    from desk_keys import F8, ESC
    import desk_session
    import desk_access
    import sounddevice

    assert Path(desk_session.__file__).resolve().is_relative_to(root)
    assert Path(sys.executable).resolve() == root/'bin/Imperio.exe'
    app = QApplication([])
    mutex = win32event.CreateMutex(None, False, MUTEX)
    if win32api.GetLastError() == 183:
        raise RuntimeError('Another input owner')
    target = desk_access.Window.active()
    assert target.pid == pid and target.browser
    clip = (folder/'input.raw').read_bytes()
    issued, attempted, parked, resume = Event(), Event(), Event(), Event()
    execute = desk_session.execute
    snapshot = desk_access.Access.snapshot
    effects = []
    def pause():
        parked.set()
        if not resume.wait(2):
            raise TimeoutError('Missing test cancellation')
    def guarded(access, before, action, *args, **kwargs):
        if before.window != target or action.op not in ('tab', 'bottom'):
            raise RuntimeError('Out of scope')
        def dispatch():
            effects.append(action.op)
            issued.set()
            observed()
            if phase == 'before':
                pause()
        observed = kwargs['issued']
        kwargs['issued'] = dispatch
        entering = kwargs['attempting']
        def attempt():
            entering()
            attempted.set()
        kwargs['attempting'] = attempt
        return execute(access, before, action, *args, **kwargs)
    def watch(self, window, *args, **kwargs):
        # A fresh strip snapshot now separates the issued notification
        # from Select. Only the first read after attempting is post-input.
        if not parked.is_set() and (
                phase == 'recheck' and issued.is_set() and not attempted.is_set()
                or phase == 'after' and attempted.is_set()):
            pause()
        return snapshot(self, window, *args, **kwargs)
    def source(session):
        start = now()
        for i in range(0, len(clip), 1280):
            if session.released.is_set():
                break
            session.feed(clip[i:i+1280])
            sleep(max(0., start+(i+1280)/32000-now()))
    def spin(condition, seconds):
        end = now()+seconds
        while not condition():
            if now() > end or not target.valid():
                raise RuntimeError('Timeout or lost fixture')
            app.processEvents()
            sleep(.006)
    phase = ''
    with patch.object(sounddevice, 'RawInputStream', side_effect=AssertionError) as mic, \
            patch.object(desk_session, 'execute', guarded), \
            patch.object(desk_access.Access, 'snapshot', watch), \
            patch('desk_ground.inventory', return_value=[]):
        host = Host(app, source=source, native=False, prefs=Choices(activation='hold'))
        try:
            spin(lambda: host.panel.state == 'ready', 60)
            for phase in ('before', 'recheck', 'after'):
                effects.clear()
                for event in (issued, attempted, parked, resume):
                    event.clear()
                (folder/phase).touch()
                host.panel.key(F8, True)
                session = host.session
                assert session
                spin(lambda: parked.is_set() or not host.capture.is_alive(), 15)
                host.panel.key(F8, False)
                spin(parked.is_set, 12)
                t = now()
                host.panel.key(ESC, True)
                elapsed = round(1000*(now()-t), 2)
                assert session.done.is_set() and session.released.is_set()
                resume.set()
                host.panel.key(ESC, False)
                spin(lambda: not host.session and not host.draining, 8)
                until = now()+.75
                spin(lambda: now() >= until, 2)
                assert effects == ['tab'] and not mic.called
                assert attempted.is_set() == (phase=='after')
                (folder/(phase+'.json')).write_text(json.dumps([effects, elapsed, session.sent]))
        finally:
            resume.set()
            host.close()
            mutex.Close()


def run(root):
    from check_desktop_browser import Browser
    from check_desktop_flow import sound
    data = sound('Перейди на соседнюю вкладку справа и прокрути до конца')
    with tempfile.TemporaryDirectory(prefix='ImperioInterrupt-') as name, Browser() as browser:
        folder = Path(name)
        (folder/'input.raw').write_bytes(data)
        argv = [root/'bin/Imperio.exe', '-I', '-B', '-X', 'utf8', Path(__file__).resolve(),
                '--subject', root, folder, str(browser.pid)]
        start, seen, first = now(), [], browser.title()
        assert first.startswith(browser.names[0])
        p = subprocess.Popen(argv, cwd=folder)
        try:
            while p.poll() is None:
                title = browser.title()
                if not seen or seen[-1][1] != title:
                    seen.append(('after' if (folder/'after').exists() else 'before', title))
                if now()-start > 120:
                    raise TimeoutError
                sleep(.01)
            print('Observed', seen)
            assert p.returncode == 0
            for phase in ('before', 'recheck', 'after'):
                print('At boundary, Esc callback ms', phase, (folder/(phase+'.json')).read_text())
            assert all(t == first for k, t in seen if k == 'before')
            assert len(seen) == 2 and seen[-1][0] == 'after'
            assert browser.title() == seen[-1][1] and seen[-1][1].startswith(browser.names[1]+' · 0/')
        finally:
            if p.poll() is None:
                p.terminate()
                p.wait(8)


if __name__ == '__main__':
    if sys.argv[1] == '--subject':
        subject(Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4]))
    else:
        run(Path(sys.argv[1]).resolve(strict=True))
