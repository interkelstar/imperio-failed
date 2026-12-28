"""First public prefill fallback with inert processes, transport and jobs."""
from concurrent.futures import ThreadPoolExecutor
import http.client
from threading import Event
from unittest.mock import Mock, patch
import unittest

import desk_engine as runtime
from desk_intent import PRIME, SCROLL_SOURCE


class Inert(runtime.Engine):
    def _listening(self):
        return True

    def _connect(self, timeout):
        endpoint = Mock()
        endpoint.getresponse.return_value.status = 401
        return endpoint

    def _post(self, method, path, body=None, timeout=5):
        if path == '/health':
            return {'status': 'ok'}
        if path == '/apply-template':
            return {'prompt': self.backend+':'+body['messages'][0]['content']+'.'}
        if path == '/tokenize':
            return {'tokens': [1]*100}
        if path != '/completion':
            raise AssertionError(path)
        self.sent.append((self.backend, body['id_slot'], body['prompt']))
        if self.failure:
            return self.failure(body['id_slot'])
        return {'stop': True}

    def _receive(self, body, epoch, replies, abandon):
        self.sent.append((self.backend, body['id_slot'], body['prompt']))
        replies.put('HERE')
        replies.put({})


class PrimeFailure(unittest.TestCase):
    def setUp(self):
        self.children = []
        self.exit_on_launch = False

        def launch(args, **kw):
            self.assertEqual(runtime.Path(args[0]),runtime.SERVER)
            self.assertEqual(args[1:3],['serve','--model'])
            self.assertIn('--offline',args)
            if self.children:
                previous = self.children[-1]
                previous.wait.assert_called()
                previous.job.Close.assert_called_once()
            child = Mock()
            child.slots = int(args[args.index('--parallel')+1])
            self.assertEqual(int(args[args.index('--ctx-size')+1]),14336 if child.slots == 15 else 8192)
            self.assertEqual('--kv-unified' in args,child.slots == 15)
            if child.slots == 15:
                self.assertEqual(args[args.index('--kv-unified-per-slot')+1],'4096')
                self.assertEqual(args[args.index('--ubatch-size')+1],'128')
            child.poll.return_value = 1 if self.exit_on_launch and not self.children else None
            child.terminate.side_effect = lambda: setattr(child.poll, 'return_value', 1)
            self.children.append(child)
            return child

        self.enterContext(patch.object(runtime.Path, 'is_file', return_value=True))
        sock = self.enterContext(patch.object(runtime.socket, 'socket'))
        sock.return_value.__enter__.return_value.getsockname.return_value = ('127.0.0.1', 42)
        self.enterContext(patch.object(runtime.subprocess, 'Popen', side_effect=launch))
        self.enterContext(patch.object(runtime, 'keep_child_local', side_effect=lambda p: p.job))

    def engine(self, *args, **kw):
        engine = Inert(*args, **kw)
        self.addCleanup(engine.close)
        engine.sent, engine.failure = [], None
        return engine

    def crash(self, slot):
        self.children[-1].poll.return_value = 1
        raise http.client.RemoteDisconnected()

    def fake_clock(self, tick=None):
        pauses = []

        def advance(duration):
            self.assertGreater(duration, 0)
            self.assertLessEqual(duration, .02)
            pauses.append(duration)
            self.assertLessEqual(len(pauses), 102)
            if tick:
                tick(len(pauses))

        self.enterContext(patch.object(runtime, 'monotonic', lambda: sum(pauses)))
        self.enterContext(patch.object(runtime, 'sleep', advance))
        return pauses

    def test_disconnect_precedes_process_signal(self):
        engine = self.engine()
        child = engine.proc

        def signal(step):
            if step == 6:
                child.poll.return_value = 1

        pauses = self.fake_clock(signal)
        engine.failure = Mock(side_effect=[ConnectionResetError(10054, 'reset'), {'stop': True}])
        engine.prime(PRIME)
        self.assertEqual(len(pauses), 6)
        child.terminate.assert_not_called()
        self.assertEqual([p.slots for p in self.children], [15, 15])
        self.assertEqual(engine.sent[-1], ('cpu', 0, 'cpu:'+PRIME))

    def test_cancel_during_exit_check_aborts_fallback(self):
        engine = self.engine()
        pauses = self.fake_clock(lambda step: engine.cancel())
        engine.failure = Mock(side_effect=http.client.IncompleteRead(b''))
        with self.assertRaises(InterruptedError):
            engine.prime(PRIME)
        self.assertEqual(len(pauses), 1)
        self.assertEqual(len(self.children), 1)
        self.assertTrue(engine._closed.is_set())

    def test_exit_during_last_public_context_restarts_with_cpu_template(self):
        engine = self.engine()
        engine.failure = lambda slot: self.crash(slot) if slot == 14 else {'stop': True}
        engine.prime(PRIME)
        self.assertEqual([p.slots for p in self.children], [15, 15])
        self.assertEqual([s for _, s, _ in engine.sent], [0, *range(2, 15), 0])
        self.assertEqual(engine.sent[-1], ('cpu', 0, 'cpu:'+PRIME))
        self.assertEqual(engine._checks, engine._check_prefixes())
        self.assertEqual(engine._used, set())
        engine.ask(SCROLL_SOURCE+'synthetic', slot=4)
        self.assertEqual(engine.sent[-1][1], 4)
        engine.forget()
        self.assertEqual([s for _, s, _ in engine.sent[-3:]], [0, 2, 4])

    def test_waiting_request_uses_new_layout_once(self):
        engine = self.engine()
        entered, waiting = Event(), Event()

        def crash(slot):
            if engine.backend == 'cpu':
                return {'stop': True}
            entered.set()
            self.assertTrue(waiting.wait(2))
            self.crash(slot)

        def current():
            waiting.set()
            return True

        engine.failure = crash
        with ThreadPoolExecutor(1) as pool:
            prime = pool.submit(engine.prime, PRIME)
            self.assertTrue(entered.wait(2))
            engine.ask(SCROLL_SOURCE+'synthetic', current=current, slot=4)
            prime.result(2)
        self.assertEqual([s for _, s, _ in engine.sent], [0, 0, 4])

    def test_exit_after_last_reply_is_still_seen(self):
        engine = self.engine()

        def finish(slot):
            if slot == 14:
                engine.proc.poll.return_value = 1
            return {'stop': True}

        engine.failure = finish
        engine.prime(PRIME)
        self.assertEqual([p.slots for p in self.children], [15, 15])
        self.assertEqual(engine.sent[-1], ('cpu', 0, 'cpu:'+PRIME))

    def test_cold_cpu_waits_for_demand_but_erases_a_previously_used_slot(self):
        for early in (False, True):
            with self.subTest(early=early), self.engine('cpu') as engine:
                if early:
                    engine.ask(SCROLL_SOURCE+'synthetic', slot=4)
                    engine.sent.clear()
                engine.prime(PRIME)
                slots = [slot for _, slot, _ in engine.sent]
                self.assertEqual(slots, [0, *range(2, 15)] if early else [0])
                self.assertNotIn('synthetic', str(engine.sent))
                self.assertFalse(engine._pristine)
                self.assertFalse(engine._used)

    def test_compact_cpu_has_two_slots_and_never_uses_unallocated_cache(self):
        engine = self.engine('cpu', policy_cache=False)
        self.assertEqual(engine.proc.slots, 2)
        engine.prime(PRIME)
        engine.ask(SCROLL_SOURCE+'synthetic', slot=4)
        engine.forget()
        self.assertEqual([slot for _,slot,_ in engine.sent], [0,1,1,0])

    def test_worker_dead_before_prime_is_outside_retry_window(self):
        engine = self.engine()
        engine.proc.poll.return_value = 1
        engine.failure = self.crash
        with self.assertRaises(http.client.RemoteDisconnected):
            engine.prime(PRIME)
        self.assertEqual(len(self.children), 1)

    def check_failed_cpu(self):
        engine = self.engine()
        engine.failure = self.crash
        with self.assertRaises(http.client.RemoteDisconnected):
            engine.prime(PRIME)
        self.assertEqual([p.slots for p in self.children], [15, 15])
        self.assertTrue(engine._closed.is_set())

    def test_no_retry_after_cpu_prefill_failure(self):
        self.check_failed_cpu()

    def test_no_retry_after_prior_startup_fallback(self):
        self.exit_on_launch = True
        self.check_failed_cpu()

    def test_no_retry_after_prior_input_or_reset(self):
        for action in (lambda e: e.ask('synthetic'), lambda e: e.prepare('synthetic'),
                       lambda e: e.prime(PRIME), lambda e: e.prime(''), lambda e: e.forget()):
            with self.subTest(action=action), self.engine() as engine:
                count = len(self.children)
                action(engine)
                engine.failure = self.crash
                with self.assertRaises(http.client.RemoteDisconnected):
                    engine.prime(PRIME)
                self.assertEqual(len(self.children), count)
                self.assertTrue(engine._closed.is_set())

    def test_forget_never_restarts(self):
        engine = self.engine()
        engine.prime(PRIME)
        pauses = self.fake_clock()
        engine.failure = Mock(side_effect=ConnectionResetError())
        with self.assertRaises(ConnectionResetError):
            engine.forget()
        self.assertFalse(pauses)
        self.assertEqual(len(self.children), 1)

    def test_no_retry_for_explicit_backend_or_nonpublic_prefix(self):
        for backend, prefix in [('vulkan', PRIME), ('cpu', PRIME), ('auto', 'other')]:
            with self.subTest(backend=backend), self.engine(backend) as engine:
                count = len(self.children)
                engine.failure = self.crash
                with self.assertRaises(http.client.RemoteDisconnected):
                    engine.prime(prefix)
                self.assertEqual(len(self.children), count)

    def test_http_rejection_even_if_worker_exits(self):
        engine = self.engine()

        def reject(slot):
            engine.proc.poll.return_value = 1
            return engine._request(engine._connect(1), 'POST', '/completion', {})

        engine.failure = reject
        with self.assertRaisesRegex(RuntimeError, 'HTTP 401'):
            engine.prime(PRIME)
        self.assertEqual(len(self.children), 1)

    def test_live_transport_error_never_restarts(self):
        engine = self.engine()
        pauses = self.fake_clock()
        engine.failure = Mock(side_effect=ConnectionResetError())
        with self.assertRaises(ConnectionResetError):
            engine.prime(PRIME)
        self.assertAlmostEqual(sum(pauses), 2)
        self.assertEqual(len(self.children), 1)
        engine.proc.terminate.assert_called_once()

    def test_cancelled_crash_never_restarts(self):
        for external in (True, False):
            stop = Event()
            with self.subTest(external=external), self.engine(cancelled=stop.is_set) as engine:
                count = len(self.children)

                def cancelled(slot):
                    if external:
                        stop.set()
                    else:
                        engine.cancel()
                    self.crash(slot)

                engine.failure = cancelled
                with self.assertRaises((InterruptedError, http.client.RemoteDisconnected)):
                    engine.prime(PRIME)
                self.assertEqual(len(self.children), count)
                self.assertTrue(engine._closed.is_set())


if __name__ == '__main__':
    unittest.main()
