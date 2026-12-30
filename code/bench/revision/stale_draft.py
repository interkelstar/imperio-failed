"""Inert regression for b2112. Run only the inference loop, without a desktop."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


import desk_session as api
from desk_access import Scene, Window


def check_runtime():
    exe = Path(sys.executable).resolve(strict=True)
    root = exe.parents[2]
    if not (sys.flags.isolated and sys.flags.utf8_mode and sys.dont_write_bytecode
            and root in (Path(__file__).resolve().parents[2],
                         Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio')
            and exe==root/'.local/py/python.exe' and sys.path
            and all(p and Path(p).resolve().is_relative_to(root) for p in sys.path)):
        raise RuntimeError('Use the isolated development or installed interpreter')
    for name in ('desk_session','desk_intent','desk_actions','desk_access'):
        module = sys.modules[name]
        path = root/'src'/(name+'.py')
        if not (Path(module.__file__).resolve(strict=True)==path
                and Path(module.__spec__.origin).resolve(strict=True)==path):
            raise RuntimeError('Unexpected runtime module '+name)


class Observed(api.Session):
    """Keep the live input at each store, even if the next draft overwrites it."""
    @property
    def draft(self):
        return self._value

    @draft.setter
    def draft(self, value):
        self._value = value
        if value is not None:
            self.stores.append((value,self.speech))


class StaleDraft(unittest.TestCase):
    def setUp(self):
        window = Window(0,0,'chrome.exe','Chrome_WidgetWin_1')
        session = self.session = Observed(window,None,lambda:(self,object()))
        session.scene = Scene(window,'Synthetic',(),0.)
        session.stores = []
        session.level = .5
        self.wakes = []
        self.denied = set()
        self.calls = 0

    def update(self, words, *, final=False):
        s = self.session
        # Speech and release have their own legitimate consumer notifications.
        with patch.object(s.wake,'set',lambda:None):
            if final:
                s.release()
            s._publish(words,final,s.epoch,formed=len(words))
            if final:
                s.flushed.set()
        return s.speech

    def ask(self, prompt, limit, *, on_token, **kwargs):
        # Use the real browser tool grammar and partial-token parser.
        self.calls += 1
        return self.reply(self.calls,on_token)

    def drive(self, reply, between=None):
        s = self.session
        self.reply = reply
        ticks = iter((1,2))

        def wait(timeout):
            turn = next(ticks,None)
            if turn is None:
                s.done.set()
                return False
            if turn==2 and between:
                between()
            return True

        def wake():
            self.wakes.append((s.draft,s.speech))

        with (patch.object(s.intent,'wait',wait), patch.object(s.wake,'set',wake),
              patch.object(api,'indirect',lambda _,text:text in self.denied)):
            s._infer()
        self.assertEqual((s.sent,s.count,s.jobs.empty()),(0,0,True))
        return s.stores

    def assert_current(self):
        for kind,events in (('store',self.session.stores),('wake',self.wakes)):
            with self.subTest(event=kind):
                self.assertTrue(events)
                for draft,live in events:
                    self.assertIsNotNone(draft)
                    self.assertTrue(draft.source.same_input(live),
                                    (draft.orders,draft.source.revision,live.revision))

    def test_partial_open_after_reported_prefix_grew_never_reaches_consumer(self):
        # b2112 published OPEN from revision 3 during revision 4. Recreate
        # the interleaving with a clean extension and a fresh speech veto.
        self.update('Excode')
        self.update('Excode S')
        old = self.update('Excode Server')
        latest = old.words+'s recalled the story'
        self.denied.add(latest)

        def reply(n,emit):
            self.assertEqual(n,1)
            fresh = self.update(latest)
            self.assertEqual((old.revision,fresh.revision),(3,4))
            self.assertEqual(old.chain,fresh.chain)
            emit('["OpenA')
            return '["OpenApp"]'

        stores = self.drive(reply)
        self.assertEqual(self.calls,1)
        self.assertTrue(stores[-1][0].indirect and stores[-1][0].complete)
        self.assertEqual(stores[-1][0].orders,())
        self.assertIsNone(stores[-1][0].prior)
        self.assert_current()

    def check_extension(self, words, name, op, partial):
        first = self.update(words)

        def reply(n,emit):
            if n==1:
                second = self.update(words+' for the next paragraph')
                self.assertEqual(first.chain,second.chain)
            if partial or n==2:
                emit('["'+name+'"')
            return '["'+name+'"]'

        stores = self.drive(reply)
        self.assertEqual(self.calls,2)
        self.assert_current()
        current = [p for p,_ in stores if p.source.same_input(self.session.speech)]
        self.assertTrue(any(not p.complete for p in current))
        self.assertTrue(current[-1].complete)
        for proposal in current:
            self.assertEqual(proposal.orders,(api.Order(op),))
            self.assertIsNotNone(proposal.prior)
            self.assertTrue(proposal.prior.source.same_input(first))
            self.assertEqual(proposal.prior.orders,proposal.orders)

    def test_late_partial_down_is_only_a_private_witness(self):
        self.check_extension('Scroll down','ScrollDown','down',True)

    def test_late_complete_next_is_only_a_private_witness(self):
        self.check_extension('Move one tab right','RightOneTab','next',False)

    def test_same_normalized_key_cannot_publish_across_a_full_stop(self):
        old = self.update('Scroll down')

        def reply(n,emit):
            if n==1:
                fresh = self.update(old.words+'.')
                self.assertEqual(old.key,fresh.key)
                self.assertFalse(old.same_input(fresh))
            emit('["ScrollDown"')
            return '["ScrollDown"]'

        self.drive(reply)
        self.assertEqual(self.calls,2)
        self.assert_current()
        self.assertIsNone(self.session.draft.prior)

    def check_discontinuity(self,first,second):
        self.update(first)

        def reply(n,emit):
            if n==1:
                self.update(second)
            emit('["ScrollDown"')
            return '["ScrollDown"]'

        self.drive(reply)
        self.assertEqual(self.calls,2)
        self.assert_current()
        self.assertIsNone(self.session.draft.prior)

    def test_rewrite_breaks_the_witness_even_when_the_tool_agrees(self):
        self.check_discontinuity('Scroll down a little','Move this document down')

    def test_new_caution_breaks_the_witness_even_on_a_prefix_extension(self):
        self.check_discontinuity('Листни вниз','Листни вниз но не до конца')

    def test_lost_guard_at_flush_drops_inflight_work(self):
        self.update('Пожалуйста не открывай редактор')

        def reply(n,emit):
            fresh = self.update('Пожалуйста открывай редактор',final=True)
            self.assertTrue(fresh.lost_guard)
            emit('["OpenA')
            return '["OpenApp"]'

        self.drive(reply)
        self.assertEqual(self.calls,1)
        self.assertEqual(self.session.stores,[])
        self.assertEqual(self.wakes,[])

    def test_timely_complete_result_can_finish_identical(self):
        old = self.update('Scroll down please')
        stores = self.drive(lambda n,emit:'["ScrollDown"]',
                            lambda:self.update(old.words,final=True))
        self.assertEqual(self.calls,1)
        self.assert_current()
        self.assertTrue(stores[0][0].source.same_input(old))
        final = stores[-1][0]
        self.assertTrue(final.complete and final.source.sealed)
        self.assertEqual(final.orders,(api.Order('down'),))
        self.assertIsNone(final.prior)


if __name__=='__main__':
    check_runtime()
    unittest.main()
