"""Cold import and process lifetime checks without GUI, devices or models."""
import gc
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Thread
from unittest.mock import Mock, patch


def cold_import():
    """Recreate concurrent collection, refusing the known unsafe import."""
    refused = Event()

    def audit(event, args):
        if event == 'import' and args[0] in ('perception', 'win32ui'):
            refused.set()
            raise ImportError('Unexpected Alpha capture dependency')

    sys.addaudithook(audit)
    import comtypes
    from next_browser import ScopeError, _read_strip

    started = Event()
    proceed = Event()

    def load():
        comtypes.CoInitializeEx(0)
        try:
            started.set()
            assert proceed.wait(3)
            # An impossible PID and a null HWND stop before reading any window.
            for _ in range(32):
                try:
                    _read_strip(0, -1, None)
                except ScopeError:
                    continue
                raise AssertionError('Unexpected scope')
        finally:
            comtypes.CoUninitialize()

    assert 'next_uia' not in sys.modules
    gc.set_threshold(60, 4, 8)
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(load)
        assert started.wait(3)
        proceed.set()
        while not future.done():
            gc.collect(1)
            time.sleep(0)
        future.result()
    gc.collect()
    assert 'next_uia' in sys.modules and not refused.is_set()
    assert not {'perception', 'win32ui'}.intersection(sys.modules)


class ColdStart(unittest.TestCase):
    def test_collection_during_first_strip_import(self):
        for _ in range(3):
            subprocess.run([sys.executable, '-X', 'dev', '-X', 'faulthandler', '-X', 'utf8',
                            __file__, '--cold'], check=True, timeout=15,
                           creationflags=subprocess.CREATE_NO_WINDOW)


class LoaderLifetime(unittest.TestCase):
    def setUp(self):
        import next_app

        self.module = next_app
        self.enterContext(patch.dict(sys.modules, audio=Mock()))
        self.enterContext(patch.object(next_app, 'Panel'))
        self.enterContext(patch.object(next_app, 'QTimer'))
        self.browser = self.enterContext(patch.object(next_app, 'Browser'))
        self.models = self.enterContext(patch.object(next_app, 'Models'))

    def test_browser_failure_closes_models_and_only_reports_error_type(self):
        self.browser.side_effect = ValueError('do not transfer native references')
        host = self.module.Host(Mock())
        self.addCleanup(host.close)
        host.loader.join(5)
        self.assertEqual(host.ready.get_nowait(), 'ValueError')
        self.models.return_value.close.assert_called_once()

    def test_shutdown_during_load_skips_browser(self):
        started = Event()
        models = Mock()

        def loading(**kwargs):
            started.set()
            self.assertTrue(host.closing.wait(5))
            return models

        # Publish the host to the loader before allowing the constructor to run.
        published = Event()
        self.models.side_effect = lambda **kw: published.wait(5) and loading(**kw)
        host = self.module.Host(Mock())
        published.set()
        self.addCleanup(host.close)
        self.assertTrue(started.wait(5))
        host.close()
        self.assertFalse(host.loader.is_alive())
        self.browser.assert_not_called()
        models.close.assert_called_once()

    def test_close_joins_replaced_and_active_sessions_before_targets(self):
        host = self.module.Host(Mock())
        self.addCleanup(host.close)
        host.loader.join(5)
        host.refresh()
        order = []
        captures = []
        self.browser.return_value.close.side_effect = lambda: order.append('browser')
        self.models.return_value.close.side_effect = lambda: order.append('models')
        self.enterContext(patch.object(self.module, 'record',
                                      side_effect=lambda s: s.cancelled.wait(5)))
        for i in range(2):
            session = Mock(cancelled=Event())
            session.cancel.side_effect = session.cancelled.set
            session.join.side_effect = lambda index=i: order.append(index)
            with patch.object(self.module, 'Session', return_value=session):
                self.assertTrue(host.start())
            captures.append(host.capture)
        host.close()
        host.close()
        self.assertEqual(order, [0, 1, 'browser', 'models'])
        self.assertTrue(all(not t.is_alive() for t in captures))
        self.assertFalse(host.start())

    def test_host_exit_unblocks_decoder_during_replacement(self):
        from next_giga import Worker

        # A real pipe, with no reply after readiness. The child's own exit
        # bounds the failure case if the host ever joins before interrupting.
        spawn = subprocess.Popen
        program = "import time; print('ready', flush=True); time.sleep(6)"
        with patch('next_giga.subprocess.Popen',
                   side_effect=lambda cmd, **kw: spawn([sys.executable, '-c', program], **kw)):
            worker = Worker()
        self.addCleanup(worker.close)
        self.models.return_value.worker = worker
        self.models.return_value.planner = None
        self.models.return_value.close.side_effect = worker.close
        self.enterContext(patch.object(self.module, 'record',
                                      side_effect=lambda s: s.cancelled.wait(8)))
        host = self.module.Host(Mock())
        self.addCleanup(host.close)
        host.loader.join(5)
        host.refresh()
        reading, returned = Event(), Event()
        read = worker.proc.stdout.readline

        def watch_read(limit):
            reading.set()
            try:
                return read(limit)
            finally:
                returned.set()

        with patch.object(worker.proc.stdout, 'readline', watch_read):
            self.assertTrue(host.start())
            first, capture = host.session, host.capture
            self.assertTrue(reading.wait(2))
            self.assertFalse(returned.wait(.05))
            self.assertTrue(host.start())
            second = host.session
            self.assertTrue(first.cancelled.is_set() and first.running)
            self.assertIsNone(worker.proc.poll())
            started = time.monotonic()
            host.close()
            self.assertLess(time.monotonic() - started, 3)
        self.assertTrue(returned.is_set() and second.cancelled.is_set())
        self.assertFalse(first.running or second.running or capture.is_alive() or host.capture.is_alive())
        self.assertTrue(worker.proc.stdin.closed and worker.proc.stdout.closed)
        self.assertIsNotNone(worker.proc.poll())
        self.assertIsNone(worker.job)


class SpeechLifetime(unittest.TestCase):
    def start(self, greeting):
        from next_giga import Worker

        spawn = subprocess.Popen

        def inert(command, **kwargs):
            program = f'import time; print({greeting!r}, flush=True); time.sleep(12)'
            self.child = spawn([sys.executable, '-c', program], **kwargs)
            return self.child

        with patch('next_giga.subprocess.Popen', side_effect=inert):
            return Worker()

    def verify_closed(self):
        self.assertIsNotNone(self.child.poll())
        self.assertTrue(self.child.stdin.closed and self.child.stdout.closed)

    def test_startup_error_closes_child_and_pipes(self):
        with self.assertRaises(RuntimeError):
            self.start('failed')
        self.verify_closed()

    def test_close_interrupts_pending_read_and_releases_job(self):
        worker = self.start('ready')
        self.addCleanup(worker.close)
        reading = Event()
        stopped = Event()

        def exchange():
            with worker.lock:
                reading.set()
                try:
                    worker.exchange(-1)
                except (OSError, RuntimeError):
                    stopped.set()

        pending = Thread(target=exchange)
        pending.start()
        self.assertTrue(reading.wait(3))
        worker.close()
        pending.join(3)
        self.assertTrue(stopped.is_set() and not pending.is_alive())
        self.assertIsNone(worker.job)
        self.verify_closed()


if __name__ == '__main__':
    if sys.argv[1:] == ['--cold']:
        cold_import()
    else:
        unittest.main()
