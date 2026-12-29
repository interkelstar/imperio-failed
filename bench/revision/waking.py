"""Only explicit fresh speech-first wake may defer a public Vulkan prefill."""
from contextlib import ExitStack
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).parent))
from check_contexts import Inert, PRIME, api


class Priming(unittest.TestCase):
    def fresh(self):
        e = Inert()
        self.addCleanup(e.close)
        e.proc = Mock()
        e.proc.poll.return_value = None
        e._pristine = True
        e._reserve_public()
        return e

    def test_only_three_public_writes_but_thirteen_reservations(self):
        e = self.fresh()
        e.prime(PRIME, waking=True)
        self.assertEqual(e.cleared,[(0,e._head+PRIME),(2,e._head+api.ATTRIBUTION),
                                    (5,e._head+api.WITHDRAWAL)])
        self.assertEqual(set(e._reserved),set(range(2,15)))
        self.assertEqual(len(e.measured),13)
        self.assertIs(e.proc,e._baseline)
        self.assertFalse(e._used or e._changed or e._screen or e._pristine)
        e.cleared.clear()
        e.forget()
        self.assertEqual([i for i,_ in e.cleared],[0,2])

    def test_initial_boot_and_uncertain_state_get_full_priming(self):
        for change in ({}, {'_epoch':1}, {'_screen':True}, {'_changed':{0}},
                       {'_used':{3}}, {'_uncertain':True}, {'_public':'other'},
                       {'_baseline':object()}, {'_pristine':False}):
            with self.subTest(change=change):
                e = self.fresh()
                vars(e).update(change)
                e.prime(PRIME, waking=bool(change))
                self.assertEqual([i for i,_ in e.cleared][-14:], [0,2,*e._checks])

    def test_unrecognized_layout_cannot_shorten_the_reset(self):
        e = self.fresh()
        e._checks[5] = api.ATTRIBUTION
        e.prime(PRIME, waking=True)
        self.assertEqual([i for i,_ in e.cleared],[0,2,*e._checks])

    def test_first_dynamic_write_and_cancel_restore_the_full_public_slot(self):
        for cancel in (False,True):
            for slot in range(3,15):
                with self.subTest(slot=slot,cancel=cancel):
                    e = self.fresh()
                    e.prime(PRIME, waking=True)
                    e.cleared.clear()
                    text = e._checks[slot]+'synthetic'
                    ask = lambda: e.ask(text,slot=1 if slot>=5 else slot,
                                        on_token=lambda _:cancel and e.cancel())
                    if cancel:
                        with self.assertRaises(InterruptedError):
                            ask()
                    else:
                        ask()
                    self.assertEqual(e.decoded,[slot])
                    e.forget()
                    self.assertEqual(e.cleared,[(slot,e._head+e._checks[slot])])
                    self.assertEqual(e._reserved,e._static)

    def test_partial_initial_failure_closes_the_worker(self):
        e = self.fresh()
        e.fail = 5
        with self.assertRaises(RuntimeError):
            e.prime(PRIME,waking=True)
        self.assertTrue(e._closed.is_set())
        e.proc.terminate.assert_called_once()


class Wake(unittest.TestCase):
    def setUp(self):
        import desk_resident as runtime
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(runtime,'screen_models'))
        self.voice = stack.enter_context(patch.object(runtime,'Worker'))
        self.engine = stack.enter_context(patch.object(runtime,'Engine'))
        self.engine.return_value.backend = 'vulkan'
        for service in (self.voice,self.engine):
            service.return_value.proc.poll.return_value = None
        self.resident = runtime.Resident()
        self.addCleanup(self.resident.close)

    def wait(self, active, **kwargs):
        self.resident.request(active, **kwargs)
        self.assertTrue(self.resident.ready.wait(3))
        self.assertEqual(self.resident.available(),active)

    def test_even_an_explicit_wake_cannot_shorten_initial_parallel_boot(self):
        self.wait(True,waking=True)
        self.engine.return_value.prime.assert_called_once_with(PRIME)

    def test_speech_only_startup_and_user_wake(self):
        self.wait(False)
        self.engine.assert_not_called()
        self.wait(True,waking=True)
        self.engine.return_value.prime.assert_called_once_with(PRIME,waking=True)
        self.voice.assert_called_once()

    def test_settings_load_keeps_full_startup(self):
        self.wait(False)
        self.wait(True)
        self.engine.return_value.prime.assert_called_once_with(PRIME)

    def test_auto_fallback_to_cpu_keeps_original_prime_call(self):
        self.engine.return_value.backend = 'cpu'
        self.wait(False)
        self.wait(True,waking=True)
        self.engine.return_value.prime.assert_called_once_with(PRIME)

    def test_worker_recovery_during_wake_takes_the_full_path(self):
        self.wait(False)
        old = self.resident.worker
        old.proc.poll.return_value = 1
        replacement = Mock()
        replacement.proc.poll.return_value = None
        self.voice.return_value = replacement
        self.wait(True,waking=True)
        self.assertIs(self.resident.worker,replacement)
        old.close.assert_called_once()
        self.engine.return_value.prime.assert_called_once_with(PRIME)

    def test_standby_does_not_change_subsequent_backend_switch(self):
        self.wait(True)
        self.wait(False)
        self.engine.return_value.prime.reset_mock()
        self.wait(True,waking=True,backend='cpu')
        self.engine.return_value.prime.assert_called_once_with(PRIME)


if __name__ == '__main__':
    unittest.main()
