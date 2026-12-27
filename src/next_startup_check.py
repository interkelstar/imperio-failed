"""Exercise the actual Qt host with a synthetic source, never microphone input."""
from pathlib import Path
import sys
import time
from threading import Event, Thread
from unittest.mock import patch

import psutil


_SERVERS = (Path.home()/'.cache/lemonade/bin/flm/npu/flm.exe',
            Path(__file__).resolve().parents[1]/'.local/next-decision/bin/flm.exe')


def _flm_port(child, parent):
    """Only recognize this host's own installed loopback-only model server."""
    try:
        if (child.name().lower() != 'flm.exe' or child.ppid() != parent.pid or
                Path(child.exe()) not in _SERVERS):
            return None
        args = child.cmdline()
        if args[1] == 'serve' and args[args.index('--host')+1] == '127.0.0.1':
            return int(args[args.index('--port')+1])
    except (IndexError, ValueError, psutil.NoSuchProcess):
        pass
    return None


class NetworkCheck:
    """TCP process-tree sampling. In-process runs also guard Python socket calls."""

    def __init__(self, host):
        self.host = host
        self.stop = Event()
        self.watch = Thread(target=self.monitor, daemon=True)
        self.stats = dict(samples=0, remote=0, listeners=0, local=0, denied=0,
                          flm_listeners=0, flm_connections=0, flm_loading=0)
        self.failure = None

    def audit(self, event, args):
        if self.stop.is_set() or event not in ('socket.connect', 'socket.getaddrinfo', 'socket.sendto',
                                               'socket.gethostbyname', 'socket.gethostbyaddr'):
            return
        if event in ('socket.connect', 'socket.getaddrinfo'):
            address = args[1] if event == 'socket.connect' else args[:2]
            if isinstance(address, tuple) and address[0] == '127.0.0.1' and type(address[1]) is int:
                for child in self.host.children():
                    if _flm_port(child, self.host) != address[1]:
                        continue
                    if any(c.status == 'LISTEN' and tuple(c.laddr) == address
                           for c in child.net_connections('tcp')):
                        return
                    # Engine retries during server startup. Do not send even a
                    # health probe until the expected child owns the listener.
                    self.stats['flm_loading'] += 1
                    raise ConnectionRefusedError('Local engine not listening yet')
        self.stats['denied'] += 1
        raise OSError('Network disabled for the Python acceptance test')

    def monitor(self):
        verified = {}
        try:
            while not self.stop.is_set() and self.host.is_running():
                children = self.host.children(recursive=True)
                ports = set()
                for proc in [*children, self.host]:
                    try:
                        port = verified.get(proc)
                        if port is None:
                            port = _flm_port(proc, self.host)
                            if port:
                                verified[proc] = port
                        connections = proc.net_connections('tcp')
                    except psutil.NoSuchProcess:
                        continue
                    self.stats['samples'] += 1
                    if port and any(c.status == 'LISTEN' and tuple(c.laddr) == ('127.0.0.1', port)
                                    for c in connections):
                        ports.add(port)
                    for con in connections:
                        server = port in ports and tuple(con.laddr) == ('127.0.0.1', port)
                        if con.status == 'LISTEN':
                            self.stats['flm_listeners' if server else 'listeners'] += 1
                            if not server:
                                print('Unrecognized listener', proc.pid, con.laddr, port, flush=True)
                        if con.raddr:
                            if con.raddr.ip not in ('127.0.0.1', '::1'):
                                self.stats['remote'] += 1
                            elif server or (proc.pid == self.host.pid and con.raddr.ip == '127.0.0.1'
                                            and con.raddr.port in ports):
                                self.stats['flm_connections'] += 1
                            else:
                                self.stats['local'] += 1
                self.stop.wait(.08)
        except psutil.NoSuchProcess:
            if self.host.is_running():
                self.failure = 'Process enumeration interrupted'
        except Exception as exc:
            self.failure = type(exc).__name__

    def __enter__(self):
        if self.host.pid == psutil.Process().pid:
            sys.addaudithook(self.audit)
        self.watch.start()
        return self

    def __exit__(self, kind, value, tb):
        self.stop.set()
        self.watch.join()
        print('TCP samples and Python audit', self.stats, flush=True)
        if kind is None:
            assert not self.failure, self.failure
            assert self.stats['samples'] > 10
            assert not any(self.stats[k] for k in ('remote', 'listeners', 'local', 'denied'))


def smoke():
    import pywin32_bootstrap
    import win32api
    import win32event
    mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        if win32api.GetLastError() == 183:
            raise RuntimeError('Another Imperio instance owns the input')
        started = time.monotonic()
        with NetworkCheck(psutil.Process()):
            _exercise(started)
    finally:
        mutex.Close()


def _exercise(started):
    import next_app
    from next_keys import F8, Choices
    from next_clips import phrase
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    pcm = b''

    def replay(s):
        data = pcm
        start = time.monotonic()
        for i in range(0, len(data), 1280):
            end = min(i+1280, len(data))
            if s.released.wait(max(0., start + end/32000-time.monotonic())):
                break
            s.feed(data[i:end])

    def pump(until, timeout):
        deadline = time.monotonic()+timeout
        while not until():
            assert time.monotonic() < deadline, 'Qt timeout'
            app.processEvents()
            time.sleep(.007)

    with (patch.object(next_app, 'record', replay),
          patch('next_ui.Choices.load', return_value=Choices()),
          patch('next_ui.user.GetAsyncKeyState', return_value=0x8000),
          patch('next_ui.user.GetMessageTime', return_value=1000) as gesture,
          patch('next_app.QMessageBox.warning') as warning):
        host = next_app.Host(app)
        panel = host.panel
        # The real native registration must succeed. Disconnect before
        # dispatching synthetic gestures so no physical key can run a test.
        app.removeNativeEventFilter(panel.raw)
        try:
            pump(lambda: panel.enabled or warning.called, 75)
            assert not warning.called, str(warning.call_args)
            assert host.focused() and host.models.worker and host.models.planner
            children = (host.models.worker.proc, host.models.planner.engine.proc, host.browser._pipe.proc)
            assert all(child.poll() is None for child in children)
            assert 'win32ui' not in sys.modules and 'next_uia' in sys.modules
            print('Qt ready ms', round(1000*(time.monotonic()-started)), flush=True)
            pump(lambda: host.browser.oracle().max_y, 3)
            initial = host.browser.oracle()
            assert (initial.selected, initial.count, initial.y) == (0, 2, 0), initial
            for step, (tap, text) in enumerate(((False, 'Покажи, как взять собаку в поезд'),
                                                (False, 'Переключись на другую вкладку'),
                                                (True, 'Прокрути страницу в самый низ'))):
                pcm = phrase(text) + bytes(32*480)
                gesture.return_value += 1000
                panel.key(F8, True)
                s = host.session
                assert s and panel.isVisible() and panel.phase == 'listen'
                if tap:
                    gesture.return_value += 80
                    panel.key(F8, False)
                    assert not s.released.is_set()
                pump(lambda: bool(panel.words) or s.done.is_set(), 8)
                assert panel.words and s.words and panel.phase == 'listen' and host.focused()
                pump(lambda: not host.capture.is_alive(), 10)
                gesture.return_value += len(pcm)//32
                if tap:
                    panel.key(F8, True)
                panel.key(F8, False)
                assert s.released.is_set()
                pump(lambda: host.session is None, 18)
                settled = time.monotonic() + .6
                pump(lambda: time.monotonic() >= settled, 1)
                state = host.browser.oracle()
                ops = [a.op for a in s.history]
                print('Tap' if tap else 'Hold', s.words, ops, s.status, s.notice, s.error,
                      'tab', state.selected, 'y', state.y, 'max', state.max_y, flush=True)
                assert not s.error and not s.cancelled.is_set() and host.focused()
                assert state.count == 2
                if step == 0:
                    assert ops == ['select', 'reveal'] and state.selected == 1
                    assert state.y and 'Правила проезда с животными' in state.visible
                elif tap:
                    assert ops == ['bottom'] and state.selected == 0
                    assert state.max_y and abs(state.max_y - state.y) <= 1
                    assert state.percent is None or state.percent >= 99.9
                else:
                    assert ops == ['select'] and state.selected == 0 and state.y == 0

            pump(lambda: not host.models.busy.is_set(), 8)
            pcm = phrase('Покажи, как взять собаку в поезд') + bytes(32*850)
            gesture.return_value += 1000
            panel.key(F8, True)
            s = host.session
            assert s
            pump(lambda: host.models.busy.is_set(), 8)
            panel.key(27, True)
            assert s.cancelled.is_set() and host.session is None and not panel.isVisible()
            panel.key(F8, False)
            pump(lambda: not host.models.busy.is_set() and not host.capture.is_alive(), 16)
            settled = time.monotonic() + .6
            pump(lambda: time.monotonic() >= settled, 1)
            final = host.browser.oracle()
            assert (final.selected, final.count, final.y) == (state.selected, state.count, state.y)
            print('Synthetic F8, live overlay, release and Esc verified', flush=True)
        finally:
            host.close()
        assert all(child.poll() is not None for child in children)
        assert not (host.loader.is_alive() or host.capture.is_alive() or s.running or host.draining)
        assert 'win32ui' not in sys.modules
        print('Next UIA isolation, worker shutdown and three child exits verified', flush=True)


if __name__ == '__main__':
    smoke()
