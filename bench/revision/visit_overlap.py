"""Cross the send/observe boundary without concurrent language or authority."""
from dataclasses import replace
from pathlib import Path
from queue import Queue
from threading import Event, Thread, current_thread
import sys
import time
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).parent))
from threats import WIN,page
from desk_actions import Action,Order,Result
from desk_access import Refused
import desk_session as d


class Overlap(unittest.TestCase):
    def setUp(self):
        self.engine = Mock()
        self.s = d.Session(WIN,None,lambda:(self.engine,None))
        self.s.scene = self.before = page(0)
        self.s._publish('Visit and continue',True,0)
        self.bound = self.s.speech
        self.s.release()
        self.s.flushed.set()
        self.action = Action('tab',self.before.tabs[1])
        self.enterContext(patch.object(d.Window,'valid',return_value=True))
        self.enterContext(patch('desk_session.attribution_conflict',return_value=False))
        self.enterContext(patch('desk_session.withdrawal_conflict',return_value=False))

    def probe(self,first='next',tail='bottom',**kwargs):
        commands = (Order(first),)+((Order(tail),) if tail else ())
        draft = d.Proposal(self.bound,commands)
        return self.s._visit_probe(self.bound,replace(draft,**kwargs),commands,self.before,self.action)

    def test_only_exact_released_plan_before_first_selection(self):
        self.assertIs(self.probe().check,d.visit_position)
        self.assertIs(self.probe(tail='up').check,d.visit_goal)
        self.assertIs(self.probe(first='tab',tail='').check,d.visit_question)
        for kwargs in (dict(complete=False),dict(source=replace(self.bound,revision=20)),
                       dict(orders=(Order('previous'),)),dict(first='tab'),
                       dict(first='back'),dict(tail='read')):
            self.assertIsNone(self.probe(**kwargs))
        self.s.flushed.clear()
        self.assertIsNone(self.probe())
        self.s.flushed.set()
        self.s.released.clear()
        self.assertIsNone(self.probe())

    def test_identity_change_and_model_failure_do_not_repeat(self):
        for fail in (True,False):
            check = Mock(side_effect=[ValueError()] if fail else ['answer'])
            probe = d.VisitProbe(self.bound,check)
            probe.prepare(None,lambda:True)
            probe.prepare(None,lambda:True)
            with self.assertRaises(d.Refused):
                probe.read(replace(self.bound,revision=7),check,lambda:True)
            with self.assertRaises(d.Refused):
                probe.read(self.bound,d.visit_goal,lambda:True)
            with self.assertRaises(InterruptedError):
                probe.read(self.bound,check,lambda:False)
            if fail:
                with self.assertRaises(d.Refused):
                    probe.read(self.bound,check,lambda:True)
            self.assertEqual(check.call_count,1)

    def test_negative_vote_and_alternate_survive_early_computation(self):
        bound = replace(self.bound,alternate='Second reading')
        with patch.object(d,'visit_question',side_effect=[False,True]) as check:
            probe = d.VisitProbe(bound,check)
            probe.prepare(None,lambda:True)
            with self.assertRaises(d.Refused):
                self.s._question_after_selection(None,bound,lambda:True,True,probe)
            self.assertEqual([v.args[1] for v in check.call_args_list],[bound.words,bound.alternate])

    def drive(self,reply,*,issued=True,verified=True,wrong_strip=False):
        s = self.s
        s.draft = d.Proposal(s.speech,(Order('next'),Order('bottom')))
        called = []
        decision = current_thread()
        started,asked = Event(),Event()
        log = Queue()
        after = page(1)
        if wrong_strip:
            after = replace(after,items=tuple(replace(item,name='Other') if item.uid==(2,)
                                               else item for item in after.items))

        def vote(engine,words,valid):
            log.put(('check',current_thread()==decision,started.is_set(),valid()))
            asked.set()
            if isinstance(reply,Exception):
                raise reply
            return reply

        def execute(access,before,action,valid,active,*,attempting,**kwargs):
            called.append(action.op)
            if action.op=='tab':
                time.sleep(.045)
                if issued:
                    started.set()
                    attempting()
                    log.put(('overlap',asked.wait(.7)))
                else:
                    log.put(('noop',asked.is_set()))
                return Result(after,changed=issued,verified=verified)
            log.put(('second',s.count))
            return Result(after)

        reader = Thread(target=s._apartment,args=(Mock(snapshot=Mock(return_value=after)),))
        with patch.object(d,'execute',execute), patch.object(d,'visit_position',side_effect=vote) as check, \
                patch.object(d,'ground',side_effect=[self.action,Action('bottom',after.documents[0])]):
            reader.start()
            try:
                s._decide()
            finally:
                s.cancel()
                reader.join(2)
            self.assertFalse(reader.is_alive())
            self.assertEqual(check.call_count,1)
        self.assertIsNone(s._on_attempt)
        events = []
        while not log.empty():
            events.append(log.get())
        self.assertIn(('check',True,issued,True),events)
        self.assertIn(('overlap',True) if issued else ('noop',False),events)
        return called,events

    def test_prepared_result_cannot_advance_before_receipt(self):
        calls,events = self.drive('bottom')
        self.assertEqual(calls,['tab','bottom'])
        self.assertIn(('second',1),events)
        self.assertEqual(self.s.outcome,'done')

    def test_ui_failure_interrupts_vote_and_preserves_original_error(self):
        for outcome in (None,Refused('Provider refused'),Result(self.before,verified=False)):
            with self.subTest(outcome=outcome):
                s = d.Session(WIN,None,None)
                started = Event()
                attempted = Event()
                interrupted = Event()
                def vote(current):
                    started.set()
                    until = time.monotonic()+1
                    while current() and time.monotonic()<until:
                        time.sleep(.005)
                    if not current():
                        interrupted.set()
                def respond():
                    _,reply = s.jobs.get(timeout=1)
                    attempted.set()
                    started.wait(.5)
                    reply.put(outcome)
                worker = Thread(target=respond)
                worker.start()
                s._on_attempt = vote
                try:
                    if isinstance(outcome,Result):
                        self.assertIs(s._submit(None,lambda:True,attempted),outcome)
                    else:
                        with self.assertRaises(InterruptedError):
                            s._submit(None,lambda:True,attempted)
                        self.assertTrue(s.done.is_set())
                        if outcome is not None:
                            self.assertEqual(s.message,'Provider refused')
                    self.assertTrue(started.is_set() and interrupted.is_set())
                finally:
                    worker.join(2)
                    s.cancel()

    def test_unverified_selection_even_with_positive_vote(self):
        self.assertEqual(self.drive('bottom',verified=False)[0],['tab'])
        self.assertNotEqual(self.s.outcome,'done')

    def test_changed_strip_stops_even_with_positive_vote(self):
        self.assertEqual(self.drive('bottom',wrong_strip=True)[0],['tab'])
        self.assertEqual(self.s.outcome,'error')

    def test_failed_probe_does_not_hide_first_effect_or_retry(self):
        self.assertEqual(self.drive(ValueError())[0],['tab'])
        self.assertEqual((self.s.count,self.s.outcome),(1,'error'))

    def test_negative_verdict_is_preserved(self):
        self.assertEqual(self.drive('top')[0],['tab'])
        self.assertEqual(self.s.outcome,'error')

    def test_no_attempt_keeps_serial_order(self):
        self.assertEqual(self.drive('top',issued=False)[0],['tab'])


if __name__=='__main__':
    unittest.main()
