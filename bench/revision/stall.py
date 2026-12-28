"""Use real Windows pipes and inert children. No models, devices or application host."""
import json
from pathlib import Path
import struct
import subprocess
import sys
from threading import Event, Thread
from time import monotonic, sleep
import unittest
from unittest.mock import patch


def inert(mode):
    source = sys.stdin.buffer
    print('ready', flush=True)
    if mode == 'write':
        Event().wait(45)
        return
    while header := source.read(4):
        size, = struct.unpack('<i', header)
        kind = 'reset' if size < 0 else 'feed' if size else 'finish'
        if size > 0:
            source.read(size)
        if mode == kind:
            Event().wait(45)
            return
        if mode in ('slow', 'next'):
            sleep(.12)
        reply = [0, 'reset' if size < 0 else '']
        if mode != 'next':
            reply.extend((0, 0))
        print(json.dumps(reply), flush=True)


def child(mode):
    from next_giga import Worker
    launch = subprocess.Popen
    def replace_process(command, **kwargs):
        return launch([sys.executable, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(),
                       '--child', mode], **kwargs)
    with patch('next_giga.subprocess.Popen', side_effect=replace_process):
        return Worker(desktop=mode != 'next')


class Recovery(unittest.TestCase):
    def worker(self, mode):
        worker = child(mode)
        self.addCleanup(worker.close)
        return worker

    def test_stalled_feed_releases_lock_without_replay(self):
        from next_giga import DESKTOP_EXCHANGE_TIMEOUT
        worker = self.worker('feed')
        sibling = self.worker('healthy')
        reported = []
        started = monotonic()
        with self.assertRaises(TimeoutError):
            with worker.decoding(Event(), lambda _, row: reported.append(row['kind'])) as fresh:
                fresh().feed(bytes(1280))
        elapsed = monotonic()-started
        self.assertGreaterEqual(elapsed, DESKTOP_EXCHANGE_TIMEOUT-.05)
        self.assertLess(elapsed, DESKTOP_EXCHANGE_TIMEOUT+2)
        self.assertEqual(reported, ['reset'])
        self.assertIsNotNone(worker.proc.poll())
        self.assertTrue(worker.lock.acquire(timeout=.5))
        worker.lock.release()
        self.assertIsNone(sibling.proc.poll())
        with self.assertRaises(RuntimeError):
            worker.exchange(-1)
        worker.close()
        self.assertFalse(worker._monitor.is_alive())
        replacement = self.worker('healthy')
        with replacement.decoding(Event()) as fresh:
            stream = fresh()
            self.assertEqual(stream.feed(bytes(1280)), '')
            self.assertEqual(stream.feed(None), '')

    def test_stalled_write_reset_and_finish_are_bounded(self):
        self.enterContext(patch('next_giga.DESKTOP_EXCHANGE_TIMEOUT', .35))
        for mode, size in (('write', 1 << 20), ('reset', -1), ('finish', 0)):
            with self.subTest(mode=mode):
                worker = self.worker(mode)
                started = monotonic()
                with self.assertRaises(TimeoutError):
                    worker.exchange(size, bytes(max(size, 0)))
                self.assertLess(monotonic()-started, 3)
                self.assertIsNotNone(worker.proc.poll())
                worker.close()
                self.assertFalse(worker._monitor.is_alive())

    def test_idle_wait_and_stale_deadline_do_not_kill_new_requests(self):
        self.enterContext(patch('next_giga.DESKTOP_EXCHANGE_TIMEOUT', .35))
        worker = self.worker('slow')
        monitor = worker._monitor
        for _ in range(5):
            self.assertEqual(worker.exchange(-1), ('reset', 0, 0))
            self.assertIs(worker._monitor, monitor)
        sleep(.45)
        self.assertIsNone(worker.proc.poll())
        self.assertIsNone(worker._deadline)
        self.assertEqual(worker.exchange(0), ('', 0, 0))

    def test_close_releases_an_active_reader_without_waiting_for_timeout(self):
        with patch('next_giga.DESKTOP_EXCHANGE_TIMEOUT', 8):
            worker = self.worker('reset')
            outcome = []
            def read():
                try:
                    with worker.decoding(Event()) as fresh:
                        fresh()
                except (RuntimeError, OSError) as exc:
                    outcome.append(type(exc))
            reader = Thread(target=read)
            reader.start()
            for _ in range(100):
                if worker._deadline is not None:
                    break
                sleep(.01)
            self.assertIsNotNone(worker._deadline)
            started = monotonic()
            worker.close()
            reader.join(1)
            self.assertLess(monotonic()-started, 3)
            self.assertFalse(reader.is_alive() or worker._monitor.is_alive())
            self.assertEqual(len(outcome), 1)
            self.assertNotEqual(outcome[0], TimeoutError)

    def test_historical_next_has_no_desktop_limit(self):
        with patch('next_giga.DESKTOP_EXCHANGE_TIMEOUT', .02):
            worker = self.worker('next')
            self.assertIsNone(worker._monitor)
            self.assertEqual(worker.exchange(-1), 'reset')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--child']:
        inert(sys.argv[2])
    else:
        unittest.main()
