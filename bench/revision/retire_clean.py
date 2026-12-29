"""Only a confirmed clean public slot on the same live worker can skip a restore."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).parent))
from check_contexts import Inert, PRIME, api


class Retirement(unittest.TestCase):
    def worker(self):
        e=Inert()
        self.addCleanup(e.close)
        e.proc=Mock()
        e.proc.poll.return_value=None
        e.prime(PRIME)
        self.assertEqual([i for i,_ in e.cleared],[0,2,*e._checks])
        e.cleared.clear()
        return e

    def test_completed_and_interrupted_dynamic_slots_are_always_cleared(self):
        for slot,query,physical in [(0,'plan',0),(1,'menu',1),(2,api.ATTRIBUTION,2),
                                    (3,api.AFTER_VISIT,3),(1,api.WITHDRAWAL,5)]:
            for cancel in (False,True):
                with self.subTest(slot=physical,cancel=cancel):
                    e=self.worker()
                    if cancel:
                        with self.assertRaises(InterruptedError):
                            e.ask(query+'synthetic',slot=slot,on_token=lambda _:e.cancel())
                    else:
                        e.ask(query+'synthetic',slot=slot)
                    e.forget()
                    self.assertEqual([i for i,_ in e.cleared],[physical])
                    self.assertNotIn('synthetic',str(e.cleared))
                    self.assertFalse(e._used or e._screen)
                    self.assertEqual(e._reserved,e._static)

    def test_unchanged_worker_with_no_requests_still_proves_liveness(self):
        e=self.worker()
        e.forget()
        self.assertEqual([i for i,_ in e.cleared],[0,2])

    def test_spilled_or_multiple_slots_cannot_be_missed(self):
        e=self.worker()
        e.ask('synthetic')
        e.ask(api.ATTRIBUTION+'synthetic',slot=2)
        for slot,instruction in e._checks.items():
            e.ask(instruction+'я'*1300,slot=slot if slot<=4 else 1)
        self.assertIn(1,e.decoded)
        e.forget()
        self.assertEqual([i for i,_ in e.cleared],[1,0,2,*sorted(set(e.decoded)-{0,1,2})])
        self.assertNotIn('я'*100,str(e.cleared))

    def test_reader_failure_and_worker_replacement_require_all_slots(self):
        for replace in (False, True):
            with self.subTest(replace=replace):
                e=self.worker()
                if replace:
                    e.ask(api.WITHDRAWAL+'synthetic',slot=1)
                    e.proc=Mock()
                    e.proc.poll.return_value=None
                else:
                    def failed(body, epoch, replies, abandon):
                        replies.put(None)
                    e._receive=failed
                    with self.assertRaises(RuntimeError):
                        e.ask('synthetic')
                e.forget()
                self.assertEqual([i for i,_ in e.cleared],[1,0,2,*e._checks])

    def test_clearing_failure_closes_the_worker_without_any_retry(self):
        for slot in (0,1,2):
            e=self.worker()
            e.ask('synthetic',slot=slot)
            e.fail=slot
            with self.assertRaises(RuntimeError):
                e.forget()
            self.assertTrue(e._closed.is_set())
            e.proc.terminate.assert_called_once()
            self.assertEqual([i for i,_ in e.cleared],[slot])


if __name__=='__main__':
    unittest.main()
