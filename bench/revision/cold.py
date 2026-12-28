"""Cold-start races without graphics, native processes, keyboard or microphone."""
from contextlib import ExitStack
from threading import Event, Lock
from unittest.mock import patch, Mock
import unittest

import desk_resident as runtime
from desk_intent import PRIME, SCOPE_PRIME


class ContextReset(unittest.TestCase):
    def engine(self):
        engine = runtime.Engine.__new__(runtime.Engine)
        engine._guard, engine._lease = Lock(), Lock()
        engine._closed, engine._cancelled = Event(), None
        engine._reader = None
        engine._head = 'Template'
        engine._public, engine._screen, engine._policy = PRIME, True, True
        engine._post = Mock(return_value={'stop': True})
        engine.close = Mock()
        return engine

    def test_retirement_replaces_all_three_contexts(self):
        engine = self.engine()
        engine.forget()
        bodies = [call.args[2] for call in engine._post.call_args_list]
        self.assertEqual({row['id_slot']: row['prompt'] for row in bodies}, {
            1: '.', 0: engine._head+PRIME, 2: engine._head+SCOPE_PRIME})
        self.assertEqual(len(bodies), 3)
        self.assertFalse(engine._screen)
        engine.close.assert_not_called()

    def test_failed_policy_clear_closes_the_worker(self):
        engine = self.engine()
        engine._post.side_effect = [{'stop': True}, {'stop': True}, {'truncated': True}]
        with self.assertRaises(RuntimeError):
            engine.forget()
        engine.close.assert_called_once()

    def test_two_slot_mode_never_uses_an_unallocated_context(self):
        engine = self.engine()
        engine._policy = False
        engine.forget()
        self.assertEqual([call.args[2]['id_slot'] for call in engine._post.call_args_list], [1, 0])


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
