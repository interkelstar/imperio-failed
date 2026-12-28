"""Cold-start races without graphics, native processes, keyboard or microphone."""
from contextlib import ExitStack
from threading import Event
from unittest.mock import patch, Mock
import unittest

import desk_resident as runtime


class FirstUse(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.encoder = stack.enter_context(patch.object(runtime, 'screen_models'))
        self.voice = stack.enter_context(patch.object(runtime, 'Worker'))
        self.language = stack.enter_context(patch.object(runtime, 'Engine'))
        for service in (self.voice, self.language):
            service.return_value.proc.poll.return_value = None
        self.resident = runtime.Resident()
        self.addCleanup(self.resident.close)

    def test_idle_speech_only_does_not_start_language(self):
        self.resident.request(False)
        self.assertTrue(self.resident.ready.wait(2))
        self.language.assert_not_called()
        self.assertIsNotNone(self.resident.worker)
        self.assertFalse(self.resident.available())

    def test_failure_after_parallel_prime_closes_unpublished_child(self):
        initialized = Event()
        self.language.return_value.prime.side_effect = lambda _: initialized.set()
        def fail(**kw):
            if not initialized.wait(2):
                raise AssertionError
            raise RuntimeError
        self.voice.side_effect = fail
        self.resident.request(True)
        self.assertTrue(self.resident.ready.wait(3))
        self.assertTrue(initialized.is_set())
        self.assertFalse(self.resident.available())
        self.language.return_value.close.assert_called_once()
        self.assertIsNone(self.resident.worker)

    def test_interrupting_early_loading_joins_both_workers(self):
        received = [Event(), Event()]
        def wait(index, cancelled):
            received[index].set()
            while not cancelled():
                if self.resident.quit.wait(.02):
                    break
            raise InterruptedError
        self.voice.side_effect = lambda *, cancelled, desktop: wait(0, cancelled)
        self.language.side_effect = lambda *, cancelled, backend: wait(1, cancelled)
        self.resident.request(True)
        try:
            self.assertTrue(all(v.wait(2) for v in received))
        finally:
            self.resident.interrupt()
        self.resident.thread.join(2)
        self.assertFalse(self.resident.thread.is_alive())

    def test_failed_prime_keeps_voice_and_retries_only_the_failed_service(self):
        first, second = Mock(), Mock()
        first.prime.side_effect = RuntimeError
        second.proc.poll.return_value = None
        self.language.side_effect = [first, second]
        self.resident.request(True)
        self.assertTrue(self.resident.ready.wait(2))
        first.close.assert_called_once()
        self.assertFalse(self.resident.available())
        self.resident.request(True)
        self.assertTrue(self.resident.ready.wait(2))
        self.assertTrue(self.resident.available())
        self.voice.assert_called_once()
        self.encoder.assert_called_once()
        self.resident.close()
        self.voice.return_value.close.assert_called_once()
        second.close.assert_called_once()


if __name__ == '__main__':
    unittest.main()
