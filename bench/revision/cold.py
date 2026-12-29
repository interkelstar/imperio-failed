"""Cold-start races without graphics, native processes, keyboard or microphone."""
from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Lock
from unittest.mock import patch, Mock
import subprocess
import threading
import unittest

import desk_resident as runtime
from desk_intent import PRIME, ATTRIBUTION


class ContextReset(unittest.TestCase):
    def engine(self):
        engine = runtime.Engine.__new__(runtime.Engine)
        engine._guard, engine._lease = Lock(), Lock()
        engine._closed, engine._cancelled = Event(), None
        engine._reader = None
        engine._head = 'Template'
        engine._public, engine._screen, engine._policy = PRIME, True, True
        engine._checks, engine._used = {}, set()
        engine.backend = 'vulkan'
        engine.proc = Mock()
        engine.proc.poll.return_value = None
        engine._baseline, engine._changed, engine._uncertain = None, set(), False
        engine._retry_prime = False
        engine._post = Mock(return_value={'stop': True})
        engine.close = Mock()
        return engine

    def test_retirement_replaces_all_three_contexts(self):
        engine = self.engine()
        engine.forget()
        bodies = [call.args[2] for call in engine._post.call_args_list]
        self.assertEqual({row['id_slot']: row['prompt'] for row in bodies}, {
            1: '.', 0: engine._head+PRIME, 2: engine._head+ATTRIBUTION})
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

    def test_quit_with_speech_interrupted_while_waiting_for_language(self):
        release = Event()
        def finish(_):
            if not release.wait(4):
                raise TimeoutError
        self.language.return_value.prime.side_effect = finish
        self.resident.request(True)
        try:
            self.assertEqual(self.resident.status.get(timeout=3), ('asr',''))
            self.voice.return_value.proc.poll.return_value = 1
            self.resident.interrupt()
        finally:
            release.set()
        self.resident.close()
        self.voice.assert_called_once()
        self.voice.return_value.close.assert_called_once()
        self.language.return_value.close.assert_called_once()
        self.assertTrue(self.resident.status.empty())

    def test_quit_while_dead_speech_process_is_closing(self):
        self.resident.request(False)
        self.assertTrue(self.resident.ready.wait(3))
        child = self.voice.return_value
        child.proc.poll.return_value = 1
        child.close.side_effect = self.resident.interrupt
        self.resident.request(False)
        self.resident.thread.join(3)
        self.assertFalse(self.resident.thread.is_alive())
        self.voice.assert_called_once()
        child.close.assert_called_once()

    def test_failed_language_shutdown_still_closes_speech(self):
        self.resident.request(True)
        self.assertTrue(self.resident.ready.wait(3))
        failure = subprocess.TimeoutExpired('language',5)
        self.language.return_value.close.side_effect = failure
        with patch.object(threading, 'excepthook') as catcher:
            self.resident.close()
        self.voice.return_value.close.assert_called_once()
        self.language.return_value.close.assert_called_once()
        if catcher.called:
            self.assertIs(catcher.call_args.args[0].exc_value, failure)
        else:
            self.assertTrue(self.resident.quit.is_set())

    def test_quit_while_restarting_speech_cannot_publish_new_child(self):
        def finish(**kw):
            self.resident.interrupt()
            return self.voice.return_value
        self.voice.side_effect = finish
        self.resident.request(False)
        self.resident.thread.join(3)
        self.assertFalse(self.resident.thread.is_alive())
        self.voice.return_value.close.assert_called_once()
        self.assertTrue(self.resident.status.empty())

    def test_need_waits_for_every_retirement_even_with_interleaved_load(self):
        pool = self.resident
        pool.request(True)
        self.assertTrue(pool.ready.wait(2))
        engine = self.language.return_value
        entered, release = [Event(), Event()], [Event(), Event()]
        calls = iter(range(2))
        def forget():
            i = next(calls)
            entered[i].set()
            if not release[i].wait(3):
                raise TimeoutError
        engine.forget.side_effect = forget
        with ThreadPoolExecutor(2) as threads:
            try:
                pool.erase()
                self.assertTrue(entered[0].wait(1))
                stop = Event()
                aborted = threads.submit(pool.need, stop.is_set)
                pending = threads.submit(pool.need, lambda: False)
                self.assertFalse(pool.clean.is_set())
                self.assertIsNotNone(pool.worker)
                stop.set()
                with self.assertRaises(InterruptedError):
                    aborted.result(1)
                self.assertFalse(pending.done())
                pool.request(True)
                pool.erase()
                release[0].set()
                self.assertTrue(entered[1].wait(1))
                self.assertTrue(pool.ready.is_set())
                self.assertFalse(pool.clean.is_set())
                with self.assertRaises(TimeoutError):
                    pending.result(.1)
                release[1].set()
                self.assertEqual(pending.result(1), (engine, pool.retrieval))
            finally:
                for event in release:
                    event.set()

    def test_erasure_failure_cannot_return_retired_engine(self):
        pool = self.resident
        pool.request(True)
        self.assertTrue(pool.ready.wait(2))
        self.language.return_value.forget.side_effect = RuntimeError
        pool.erase()
        self.assertTrue(pool.clean.wait(2))
        with self.assertRaises(RuntimeError):
            pool.need(lambda: False)
        self.language.return_value.close.assert_called_once()

    def test_cancelled_need_never_returns_a_ready_engine(self):
        self.resident.request(True)
        self.assertTrue(self.resident.ready.wait(2))
        with self.assertRaises(InterruptedError):
            self.resident.need(lambda: True)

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

    def test_encoder_failure_reaps_both_early_children_without_ready_notification(self):
        language, speech = Event(), Event()
        def loaded(event, child):
            event.set()
            return child
        self.language.side_effect = lambda **kw: loaded(language, self.language.return_value)
        self.voice.side_effect = lambda **kw: loaded(speech, self.voice.return_value)
        def fail():
            if not all(event.wait(1) for event in (speech, language)):
                raise TimeoutError
            raise RuntimeError
        self.encoder.side_effect = fail
        self.resident.request(True)
        self.assertTrue(self.resident.ready.wait(3))
        self.assertTrue(speech.is_set() and language.is_set())
        self.assertIsNone(self.resident.worker)
        self.assertFalse(self.resident.available())
        self.assertEqual(self.resident.status.get_nowait()[0], 'error')
        self.assertTrue(self.resident.status.empty())
        self.language.return_value.close.assert_called_once()
        self.voice.return_value.close.assert_called_once()

    def test_encoder_cannot_be_overtaken_by_early_speech_notification(self):
        entered, release = Event(), Event()
        def pause():
            entered.set()
            if not release.wait(3):
                raise TimeoutError
            return object()
        self.encoder.side_effect = pause
        self.resident.request(True)
        try:
            self.assertTrue(entered.wait(2))
            self.assertIsNone(self.resident.worker)
            self.assertTrue(self.resident.status.empty())
        finally:
            release.set()
        self.assertTrue(self.resident.ready.wait(2))
        self.assertEqual(self.resident.status.get_nowait(), ('asr',''))
        self.assertEqual(self.resident.status.get_nowait()[0], 'ready')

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
