"""Exercise the actual Qt host with a synthetic source, never microphone input."""
import sys
import time
from threading import Event, Thread
from unittest.mock import patch
import ipaddress
import psutil


def smoke():
    started = time.monotonic()
    stop = Event()
    stats = dict(samples=0, remote=0, listeners=0, denied=0)
    endpoints = set()

    def offline(event, args):
        if event in ('socket.connect', 'socket.getaddrinfo', 'socket.sendto'):
            stats['denied'] += 1
            raise OSError('Network disabled for the Python acceptance test')

    def monitor():
        me = psutil.Process()
        while not stop.wait(.08):
            for proc in [me, *me.children(recursive=True)]:
                try:
                    for con in proc.net_connections('tcp'):
                        if con.raddr:
                            addr = ipaddress.ip_address(con.raddr.ip)
                            addr = getattr(addr, 'ipv4_mapped', None) or addr
                            if not addr.is_loopback:
                                stats['remote'] += 1
                                role = [a for a in proc.cmdline() if a.startswith(('--type=', '--utility-sub-type='))]
                                tag = proc.name(), tuple(role), str(addr) if addr.is_global else 'private', con.raddr.port, con.status
                                if tag not in endpoints:
                                    print('Non-loopback', tag, flush=True)
                                    endpoints.add(tag)
                        if con.status == 'LISTEN':
                            stats['listeners'] += 1
                    stats['samples'] += 1
                except psutil.NoSuchProcess:
                    pass

    sys.addaudithook(offline)
    watch = Thread(target=monitor, daemon=True)
    watch.start()
    import next_app
    from next_keys import F8, Choices
    from next_clips import clip
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    pcm = None

    def replay(s):
        start = time.monotonic()
        for i in range(0, len(pcm), 1280):
            if s.released.wait(max(0., start + (i+1280)/32000-time.monotonic())):
                break
            s.feed(pcm[i:i+1280])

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
            pump(lambda: panel.enabled or warning.called, 35)
            assert not warning.called, str(warning.call_args)
            assert host.focused()
            ready = round(1000*(time.monotonic()-started))
            pcm = clip('paused') + bytes(32*480)
            panel.key(F8, True)
            assert host.session
            s = host.session
            pump(lambda: bool(s.words) or s.done.is_set(), 4)
            assert panel.isVisible() and host.focused()
            pump(lambda: not host.capture.is_alive(), 15)
            gesture.return_value = 12000
            panel.key(F8, False)
            pump(lambda: not host.session, 5)
            ops = [a.op for a in s.history]
            print('Qt ready ms', ready, 'focus', host.focused(), 'steps', ops,
                  'state', host.browser.oracle(), 'error', s.error, flush=True)
            assert not s.error and host.focused()
            assert ops == ['new','previous','down','more','stop','nudge-up']
            assert host.browser.observe().y > 0
            assert host.browser.oracle().selected == 0
            pcm = clip('cancel') + bytes(32*600)
            panel.key(F8, True)
            s = host.session
            pump(lambda: host.models.busy.is_set(), 4)
            panel.key(27, True)
            assert s.cancelled.is_set() and host.session is None
            pump(lambda: not host.models.busy.is_set(), 4)
            assert host.browser.oracle().count == 3 and not panel.isVisible()
            print('Synthetic F8, live overlay, release and Esc verified', flush=True)
        finally:
            host.close()
            stop.set()
            watch.join()
            print('TCP sampling and Python network audit', stats, flush=True)
        assert stats['samples'] > 10 and not any(stats[x] for x in ('remote','listeners','denied'))


if __name__ == '__main__':
    smoke()
