"""Final audio has priority over interim model calls after capture stops."""
from threading import Event, Thread
import time
import unittest
from unittest.mock import patch

from desk_access import Scene,Window
from desk_actions import Order
from desk_session import Session,Proposal


class ReleaseWork(unittest.TestCase):
    def setUp(self):
        win = Window(3,5,'scratch.exe','Panel')
        s = self.s = Session(win,None,lambda:(None,None))
        s.scene = Scene(win,'Panel',(),time.monotonic())
        self.entered = Event()
        self.calls = []
        self.end = Event()

    def schedule(self,propose):
        s = self.s
        def ask(engine,words,history,current,show,**kwargs):
            self.calls.append(words)
            return propose(words,current,show)
        self.enterContext(patch('desk_session.plan',ask))
        def report(kind,data):
            if kind=='plan':
                self.end.set()
        s.report = report
        self.worker = Thread(target=s._infer)
        self.worker.start()
        self.addCleanup(self.finish)

    def finish(self):
        self.s.cancel()
        self.worker.join(2)
        self.assertFalse(self.worker.is_alive())

    def final(self,words):
        s = self.s
        self.end.clear()
        s._publish(words,True,0)
        s.flushed.set()
        self.assertTrue(self.end.wait(1))
        until = time.monotonic()+1
        while time.monotonic() < until and not (
                s.draft and s.draft.complete and s.draft.source==s.speech):
            time.sleep(.005)
        self.finish()
        self.assertEqual(self.calls[-1],words)
        self.assertTrue(s.draft and s.draft.complete and s.draft.source==s.speech)
        self.assertIsNone(s.draft.prior)
        self.assertEqual(s.sent,0)

    def test_intermediate_publications_inside_flush_cannot_start_a_new_prefill(self):
        self.s.release()
        self.s._publish('Partial text',False,0)
        def plan(*args):
            self.entered.set()
            return (Order('wait'),)
        self.schedule(plan)
        self.assertFalse(self.entered.wait(.12))
        self.s._publish('Second partial',False,0)
        self.assertFalse(self.entered.wait(.09))
        self.final('The full statement')
        self.assertEqual(self.calls,['The full statement'])

    def test_release_interrupts_in_flight_work_even_before_the_latest_revision(self):
        retired = Event()
        def plan(words,current,show):
            if len(self.calls)==1:
                show((Order('down'),))
                self.entered.set()
                until = time.monotonic()+1
                while current() and time.monotonic()<until:
                    time.sleep(.005)
                if not current():
                    retired.set()
                raise InterruptedError
            return (Order('wait'),)
        self.s._publish('A request',False,0)
        self.schedule(plan)
        self.assertTrue(self.entered.wait(1))
        self.s.release()
        self.assertTrue(retired.wait(1))
        self.final('A request')
        self.assertEqual(len(self.calls),2)

    def test_a_skipped_revision_cannot_preserve_a_witness(self):
        self.s._publish('First reading',False,0)
        self.schedule(lambda *args:(Order('down'),))
        self.assertTrue(self.end.wait(1))
        self.s.release()
        self.s._publish('First reading but wait',False,0)
        time.sleep(.1)
        self.final('First reading with a different end')
        self.assertEqual(len(self.calls),2)

    def test_missing_lexical_finish_does_not_spin_or_execute(self):
        s = self.s
        s._publish('Only a guess',False,0)
        s.draft = Proposal(s.speech,(Order('down'),))
        s.release()
        s.flushed.set()
        s.wake.set()
        worker = Thread(target=s._decide)
        worker.start()
        try:
            self.assertTrue(s.done.wait(.4))
            self.assertEqual((s.outcome,s.sent),('error',0))
        finally:
            s.cancel()
            worker.join(1)


if __name__=='__main__':
    unittest.main()
