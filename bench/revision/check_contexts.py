"""Local public-prefix restoration. Never open a socket or load a model."""
import unittest

from desk_engine import Engine
from desk_intent import (AFTER_VISIT, PRIME, SCROLL_SOURCE, ATTRIBUTION,
                         attribution_conflict, scroll_here, visit_goal)


class Inert(Engine):
    def _launch(self, executable, weights):
        self._head, self._tail = 'public:', '.'
        self._policy = self._policy and self.backend == 'vulkan'
        self._checks = self._check_prefixes() if self._policy else {}
        self._used = set(self._checks)
        self.fail = None
        self.cleared = []
        self.decoded = []

    def _post(self, method, path, body, timeout):
        self.cleared.append((body['id_slot'], body['prompt']))
        return dict(stop=True,truncated=body['id_slot']==self.fail)

    def _receive(self, body, epoch, replies, abandon):
        self.decoded.append(body['id_slot'])
        if SCROLL_SOURCE in body['prompt']:
            replies.put('HERE')
        else:
            replies.put('Край')
        replies.put({})


class Checks(unittest.TestCase):
    def test_idle_uses_only_public_instructions(self):
        with Inert() as engine:
            engine.prime(PRIME)
            first = [(0,'public:'+PRIME),(2,'public:'+ATTRIBUTION)]
            self.assertEqual(engine.cleared,first+[(3,'public:'+AFTER_VISIT),(4,'public:'+SCROLL_SOURCE)])
            engine.cleared.clear()
            engine.forget()
            self.assertEqual(engine.cleared,first)
            self.assertFalse(engine.decoded)

    def test_speaker_bias_is_isolated_and_the_dynamic_suffix_is_erased(self):
        for backend,slot in [('vulkan',2),('cpu',1)]:
            with self.subTest(backend=backend), Inert(backend) as engine:
                engine.prime(PRIME)
                engine.cleared.clear()
                calls = []
                def collect(body, epoch, replies, abandon):
                    calls.append(body)
                    replies.put('A')
                    replies.put({})
                engine._receive = collect
                self.assertFalse(attribution_conflict(engine,'synthetic speech',lambda:True))
                engine.ask('fresh task',slot=0)
                with self.assertRaises(ValueError):
                    engine.ask('fresh task',slot=0,attribution=True)
                self.assertEqual(len(calls),2)
                self.assertEqual(calls[0]['id_slot'],slot)
                self.assertEqual(calls[0]['logit_bias'],[['A',4.596]])
                self.assertNotIn('logit_bias',calls[1])
                engine.forget()
                self.assertIn(slot,[k for k,_ in engine.cleared])
                self.assertNotIn('synthetic speech',str(engine.cleared))

    def test_withdrawal_bias_cannot_apply_to_attribution_or_screen_content(self):
        from desk_intent import WITHDRAWAL, withdrawal_conflict
        for backend in ('vulkan','cpu'):
            with Inert(backend) as engine:
                engine.prime(PRIME)
                engine.cleared.clear()
                calls = []
                def collect(body, epoch, replies, abandon):
                    calls.append(body)
                    replies.put('B')
                    replies.put({})
                engine._receive = collect
                self.assertFalse(withdrawal_conflict(engine,'synthetic speech',lambda:True))
                engine.ask('fresh task',slot=1)
                for prompt,slot in ((WITHDRAWAL,0),(WITHDRAWAL,2),(ATTRIBUTION,1),('other',1)):
                    with self.assertRaises(ValueError):
                        engine.ask(prompt,1,grammar='root ::= "A" | "B"',slot=slot,withdrawal=True)
                self.assertEqual(len(calls),2)
                self.assertEqual(calls[0]['id_slot'],1)
                self.assertEqual(calls[0]['logit_bias'],[['B',4.596]])
                self.assertNotIn('logit_bias',calls[1])
                engine.forget()
                self.assertIn(1,[k for k,_ in engine.cleared])
                self.assertNotIn('synthetic speech',str(engine.cleared))

    def test_cancelled_check_cannot_survive_reset(self):
        with Inert() as engine:
            engine.prime(PRIME)
            engine.cleared.clear()
            def interrupt(token):
                engine.cancel()
            with self.assertRaises(InterruptedError):
                engine.ask(SCROLL_SOURCE+'synthetic details',slot=4,on_token=interrupt)
            self.assertEqual(engine._used,{4})
            engine.forget()
            self.assertEqual(engine._used,set())
            self.assertEqual([k for k,_ in engine.cleared],[0,2,4])
            self.assertNotIn('synthetic details',str(engine.cleared))

    def test_query_routing_and_unused_cache(self):
        for backend,slots,cleared in [('vulkan',[3,4,1],[1,0,2,3,4]),('cpu',[1,1,1],[1,0])]:
            with self.subTest(backend=backend), Inert(backend) as engine:
                engine.prime(PRIME)
                engine.cleared.clear()
                self.assertEqual(visit_goal(engine,'synthetic details',lambda:True),'edge')
                self.assertTrue(scroll_here(engine,'synthetic details',lambda:True))
                engine.ask('fake screen',slot=1)
                engine.forget()
                self.assertEqual(engine.decoded,slots)
                self.assertEqual([k for k,_ in engine.cleared],cleared)
                self.assertNotIn('synthetic details',str(engine.cleared))
                self.assertNotIn('fake screen',str(engine.cleared))

    def test_unknown_prefix_does_not_displace_a_cache(self):
        with Inert() as engine:
            for slot in (3,4,5):
                with self.assertRaises(ValueError):
                    engine.ask('foreign data',slot=slot)
            self.assertFalse(engine.decoded)

    def test_failed_reset_terminates_the_engine(self):
        with Inert() as engine:
            engine.prime(PRIME)
            visit_goal(engine,'synthetic details',lambda:True)
            engine.fail=3
            with self.assertRaises(RuntimeError):
                engine.forget()
            self.assertTrue(engine._closed.is_set())
            with self.assertRaises(InterruptedError):
                engine.ask('later')


if __name__=='__main__':
    unittest.main()
