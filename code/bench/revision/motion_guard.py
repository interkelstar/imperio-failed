"""Prove a source disagreement cannot change pages or grant scrolling."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch
import numpy as np

sys.path.insert(0,str(Path(__file__).parent))
from threats import page
from desk_actions import Action, Order, Result, relevant
from desk_access import Refused
from desk_session import Proposal, Session, Speech


class Motion(unittest.TestCase):
    def setUp(self):
        self.engine = Mock()
        self.engine.ask.return_value = 'OTHER'
        self.original = page(0)
        self.encoder = Mock()
        self.encoder.scores.return_value = np.zeros(3)
        self.encoder.comparison.encode.return_value = np.zeros((4,2))
        self.s = Session(self.original.window, None, lambda: (self.engine,self.encoder))
        self.s.scene = self.original
        self.s.speech = Speech(1,'Earlier input')
        self.ready = True

    def test_motion_conflicts_may_drop_steps_but_never_supply_a_new_one(self):
        from desk_intent import remaining_motion, VIEW_STATES
        orders = (Order('up'),Order('bottom'))
        for count in ('one','none','several','bad'):
            for view,op in (*VIEW_STATES.items(), ('invalid',None)):
                self.engine.ask.side_effect = [count,view,'YES','CONTROL']
                reduced = remaining_motion(self.engine,'synthetic',orders,lambda:True,interrupted=False)
                expected = ()
                if count=='one' and op=='bottom':
                    expected = orders[-1:]
                if count=='several' and view=='без изменений':
                    expected = orders
                self.assertEqual(reduced,expected)
        for order in [Order('tab'),Order('back'),Order('wait')]:
            self.engine.ask.side_effect = AssertionError
            self.assertFalse(remaining_motion(self.engine,'synthetic',(order,*orders),
                                              lambda:True,interrupted=False))

    def test_dropped_prefix_requires_its_own_corroboration_and_freshness(self):
        from desk_intent import remaining_motion
        orders = (Order('top'),Order('down'))
        for veto in (['NO'],['YES','OTHER']):
            self.engine.ask.side_effect = ['one','немного ниже',*veto]
            self.assertFalse(remaining_motion(self.engine,'synthetic',orders,
                                              lambda:True,interrupted=True))
        for position in range(3):
            self.engine.ask.side_effect = ['one','немного ниже','YES','CONTROL']
            with self.assertRaises(InterruptedError):
                remaining_motion(self.engine,'synthetic',orders,
                                 Mock(side_effect=[True]*position+[False]),interrupted=False)

    def test_corrected_movement_is_rechecked_against_the_current_document(self):
        self.s._publish('Прокрути… нет, в другую сторону', True, 0)
        orders = (Order('bottom'),Order('up'))
        self.s.draft = Proposal(self.s.speech,orders)
        self.s.release()
        self.s.flushed.set()
        self.engine.ask.side_effect = ['нет','YES','CONTROL','one','немного выше',
                                       'YES','CONTROL','OTHER']
        with patch.object(self.s,'_apply') as act:
            self.s._decide()
            act.assert_not_called()
        self.assertEqual(self.engine.ask.call_count,8)
        self.assertEqual(self.engine.ask.call_args.kwargs['slot'],4)
        self.assertEqual(self.s.outcome,'error')

    def test_multi_motion_preview_must_wait_for_reconciliation(self):
        orders = (Order('bottom'),Order('up'))
        self.s.speech = Speech(2,'Earlier input continues')
        self.s.draft = Proposal(self.s.speech,orders,Proposal(Speech(1,'Earlier input'),orders))
        with patch.object(self.s,'_apply') as act:
            for completed in ([],[orders[0]]):
                self.s._preview(self.s.draft,self.s.speech,completed)
            act.assert_not_called()
        self.engine.ask.assert_not_called()

    def test_partial_motion_revoked_if_second_arrives_during_source_check(self):
        order = (Order('down'),)
        prior = Proposal(self.s.speech, order)
        self.s.speech = Speech(2, 'Earlier input continues')
        self.s.draft = Proposal(self.s.speech, order, prior, False)
        def extend(*args, **kwargs):
            self.s.draft = replace(self.s.draft, orders=(*order, Order('up')))
        with patch.object(self.s,'_check_source',side_effect=extend) as check, \
                patch.object(self.s,'_apply', side_effect=AssertionError('issued revoked motion')):
            self.s._preview(self.s.draft,self.s.speech,[])
        check.assert_called_once()

    def test_partial_motion_revoked_inside_dispatch_preflight(self):
        order = (Order('down'),)
        prior = Proposal(self.s.speech, order)
        self.s.speech = Speech(2, 'Earlier input continues')
        self.s.draft = Proposal(self.s.speech, order, prior, False)
        def inspect(action, scene, valid):
            self.assertTrue(valid())
            self.s.draft = replace(self.s.draft, orders=(*order, Order('bottom')), complete=True)
            self.assertFalse(valid())
            raise InterruptedError
        with patch.object(self.s,'_check_source'), \
                patch.object(self.s,'_apply',side_effect=inspect) as act, \
                self.assertRaises(InterruptedError):
            self.s._preview(self.s.draft,self.s.speech,[])
        act.assert_called_once()

    def test_partial_motion_revoked_on_repetition(self):
        order = (Order('down'),)
        prior = Proposal(self.s.speech, order)
        self.s.speech = Speech(2, 'Earlier input continues')
        self.s.draft = Proposal(self.s.speech, order, prior, False)
        def extend(*args, **kwargs):
            self.s.draft = replace(self.s.draft, orders=(*order, Order('repeat')))
        with patch.object(self.s,'_check_source',side_effect=extend) as check, \
                patch.object(self.s,'_apply', side_effect=AssertionError('issued revoked motion')):
            self.s._preview(self.s.draft,self.s.speech,[])
        check.assert_called_once()

    def final(self, *steps):
        self.s._publish('Earlier input continues',True,0)
        self.s.draft = Proposal(self.s.speech,tuple(map(Order,steps)))
        self.s.release()
        self.s.flushed.set()

    def test_repeat_cannot_bypass_whole_turn_report_check(self):
        for steps in [('down','repeat'),('repeat','up'),('repeat','repeat')]:
            with self.subTest(steps=steps):
                self.setUp()
                self.s.memory.last = 'down'
                self.final(*steps)
                with patch.object(self.s,'_reported',return_value=True) as outer, \
                        patch.object(self.s,'_apply',side_effect=AssertionError('movement')):
                    self.s._decide()
                outer.assert_called_once()
                self.assertEqual(self.s.outcome,'error')

    def test_repeated_visit_cannot_bypass_endpoint_check(self):
        self.s.memory.last = 'next'
        self.final('repeat','bottom')
        effects = []
        def apply(action, before, valid):
            effects.append(action.op)
            self.s.scene = page(1)
            return Result(self.s.scene)
        with patch('desk_session.visit_position',return_value='top') as end, \
                patch.object(self.s,'_apply',side_effect=apply):
            self.s._decide()
        self.assertEqual(effects,['tab'])
        end.assert_called_once()
        self.assertEqual(self.s.outcome,'error')

    def test_only_known_repeatable_navigation_survives(self):
        from desk_session import expand_repetitions
        from desk_ground import ground
        repeat = Order('repeat')
        for op in ('down','up','next','previous','pageup','pagedown','top','bottom'):
            step = Order(op)
            self.assertEqual(expand_repetitions((repeat,repeat),(step,)),(step,step))
            self.assertEqual(expand_repetitions((step,repeat),()),(step,step))
        for history in ((),(Order('open'),),(Order('tab'),),(Order('back'),)):
            with self.assertRaises(Refused):
                expand_repetitions((repeat,),history)
        self.s.memory.last = 'down'
        with self.assertRaises(Refused):
            ground(None,None,lambda:True,'',repeat,self.s.scene,self.s.memory)

    def test_repetition_at_turn_onset_uses_verified_history(self):
        self.s.memory.last = 'next'
        self.final('repeat')
        def land(*args, **kwargs):
            self.s.scene = page(1)
            return Result(self.s.scene)
        with patch.object(self.s,'_apply',side_effect=land) as apply:
            self.s._decide()
        self.assertEqual(apply.call_args.args[0],Action('tab',page(0).tabs[1]))
        self.assertEqual(self.s.outcome,'done')

    def test_repetition_cannot_cross_stop(self):
        self.s.memory.last = 'next'
        self.final('stop','repeat')
        with patch.object(self.s,'_apply',side_effect=AssertionError('unexpected repeat')):
            self.s._decide()
        self.assertEqual(self.s.outcome,'error')

    def test_corrected_view_cannot_reverse_or_expand_a_movement(self):
        from desk_intent import narrow_motion, VIEW_STATES
        travel = dict(down=1,pagedown=2,bottom=3,up=-1,pageup=-2,top=-3)
        for proposed,a in travel.items():
            for label,op in (*VIEW_STATES.items(), ('invalid',None)):
                self.engine.ask.return_value = label
                result = narrow_motion(self.engine,'Synthetic input',proposed,lambda:True)
                b = travel.get(op,0)
                self.assertEqual(result, Order(op) if a*b>0 and abs(b)<=abs(a) else None)
        with self.assertRaises(InterruptedError):
            narrow_motion(self.engine,'Synthetic input','bottom',lambda:False)

    def test_reduced_motion_needs_new_speech_agreement_and_source(self):
        for accepted in (False,True):
            self.setUp()
            self.s._publish('Прокрути… нет, немного',True,0)
            self.s.draft = Proposal(self.s.speech, (Order('bottom'),))
            self.s.release()
            self.s.flushed.set()
            self.engine.ask.return_value = 'немного ниже'
            with patch('desk_session.reported',return_value=False), \
                    patch('desk_session.corroborate',return_value=accepted) as check, \
                    patch.object(self.s,'_check_source',side_effect=Refused('Unavailable')) as source, \
                    patch.object(self.s,'_apply') as act:
                self.s._decide()
                act.assert_not_called()
                self.assertEqual(check.call_args.args[2],(Order('down'),))
                self.assertEqual(source.call_count,int(accepted))
                self.assertEqual(self.s.outcome,'error')

    def test_denial_neither_dispatches_nor_selects_on_preview(self):
        steps = (Order('down'),)
        prior = Proposal(self.s.speech, steps)
        self.s.speech = Speech(2,'Earlier input continued')
        self.s.draft = Proposal(self.s.speech, steps, prior)
        with patch.object(self.s,'_apply') as act, self.assertRaises(Refused):
            self.s._preview(self.s.draft, self.s.speech, [])
        act.assert_not_called()
        self.assertEqual(self.s.sent,0)
        self.engine.ask.assert_called_once()

    def test_denial_does_not_dispatch_or_claim_completion(self):
        for result in ('OTHER','', 'unknown'):
            self.setUp()
            self.engine.ask.return_value = result
            self.s._publish('One final instruction',True,0)
            self.s.draft = Proposal(self.s.speech, (Order('bottom'),))
            self.s.release()
            self.s.flushed.set()
            with patch.object(self.s,'_apply') as act:
                self.s._decide()
                act.assert_not_called()
            self.assertEqual(self.s.outcome, 'error')
            self.assertEqual(self.s.feedback, '')
            self.assertEqual(self.s.sent, 0)
            self.assertEqual(self.s.scene, self.original)

    def test_no_reuse_across_revisions_or_epoch_changes(self):
        self.engine.ask.return_value = 'HERE'
        before = self.s.speech
        self.s._check_source(self.original,before,lambda:True)
        self.s._check_source(self.original,before,lambda:True)
        self.engine.ask.assert_called_once()
        self.engine.ask.return_value = 'OTHER'
        for change in (dict(epoch=2),dict(turn=3),dict(words='New wording')):
            with self.assertRaises(Refused):
                self.s._check_source(self.original,replace(before,**change),lambda:True)
        self.assertEqual(self.engine.ask.call_count,4)

    def test_late_answer_is_not_retained(self):
        self.engine.ask.return_value = 'HERE'
        with self.assertRaises(InterruptedError):
            self.s._check_source(self.original,self.s.speech,lambda:False)
        self.assertIsNone(self.s.checked_source)

    def test_returning_words_cannot_restore_source_or_catalog_permits(self):
        first = self.s.speech
        for update in (dict(revision=3), dict(sealed=True,revision=2),
                       dict(revision=2,words=first.words+'.')):
            for failed in ('scope', 'catalog'):
                self.setUp()
                with patch('desk_session.scroll_here', side_effect=[True,failed != 'scope']) as scope, \
                        patch('desk_session.rival_source', side_effect=[False,True]) as catalog:
                    self.s._check_source(self.original, first, lambda:True)
                    late = replace(first, **update)
                    self.assertEqual(first.key, late.key)
                    with self.assertRaises(Refused):
                        self.s._check_source(self.original, late, lambda:True)
                    self.assertEqual(scope.call_count, 2)
                    self.assertEqual(catalog.call_count, 1 + (failed == 'catalog'))
                    with self.assertRaises(Refused):
                        self.s._check_source(self.original, first, lambda:True)
                    self.assertEqual(scope.call_count, 2)

    def test_skipped_replacement_separates_positive_witnesses(self):
        s = self.s
        first = Proposal(s.speech, (Order('down'),))
        s._publish(first.source.words+' partial',False,0)
        growing = s.speech
        self.assertEqual(first.source.chain, growing.chain)
        s._publish('Something else',False,0)
        s._publish(growing.words,False,0)
        self.assertNotEqual(first.source.chain, s.speech.chain)
        s.draft = Proposal(s.speech,first.orders,first)
        with patch.object(s,'_check_source') as check, patch.object(s,'_apply') as act:
            s._preview(s.draft,s.speech,[])
            check.assert_not_called()
            act.assert_not_called()

    def test_conflicting_title_is_a_veto_only(self):
        self.encoder.scores.return_value = np.array([.76,.94,.71])
        self.engine.ask.side_effect = ['HERE', 'VETO']
        self.s._publish('The destination in question',True,0)
        self.s.draft = Proposal(self.s.speech, (Order('down'),))
        self.s.release()
        self.s.flushed.set()
        with patch.object(self.s,'_apply') as act:
            self.s._decide()
            act.assert_not_called()
        self.assertEqual(self.s.outcome, 'error')
        self.assertEqual(self.engine.ask.call_count,2)
        self.assertEqual(self.engine.ask.call_args.kwargs['slot'],1)
        self.assertFalse(self.s.checked_source[1])

    def test_title_revision_requires_another_check(self):
        self.engine.ask.side_effect = ['HERE','SILENT','0','VETO']
        self.encoder.comparison.encode.return_value = np.array([[1.,0.],[0.,1.],[1.,0.],[0.,1.]])
        before = self.original
        self.s._check_source(before,self.s.speech,lambda:True)
        self.s._check_source(before,self.s.speech,lambda:True)
        self.assertEqual(self.engine.ask.call_count,3)
        changed = replace(before,items=(before.items[0],replace(before.items[1],name='Updated'),
                                        *before.items[2:]))
        with self.assertRaises(Refused):
            self.s._check_source(changed,self.s.speech,lambda:True)
        self.assertEqual(self.engine.ask.call_count,4)
        checked = Action('down',before.scrollable,'source-check')
        self.assertNotEqual(relevant(before,checked),relevant(changed,checked))

    def test_conflicting_destination_is_only_a_veto(self):
        for answer in ('2','X','untrusted'):
            with self.subTest(answer=answer):
                self.setUp()
                self.engine.ask.side_effect = ['HERE','SILENT',answer]
                self.encoder.comparison.encode.return_value = np.array([[1.,0.],[0.,1.],[1.,0.],[0.,1.]])
                self.encoder.scores.return_value = np.array([.81,.84,.83])
                self.s._publish('The destination in question',True,0)
                self.s.draft = Proposal(self.s.speech, (Order('down'),))
                self.s.release()
                self.s.flushed.set()
                with patch.object(self.s,'_apply') as act:
                    self.s._decide()
                    act.assert_not_called()
                self.assertEqual(self.s.outcome, 'error')
                self.assertFalse(self.s.checked_source[1])
                self.assertEqual(self.s.sent,0)

    def test_new_words_during_catalog_check_discard_the_verdict(self):
        self.encoder.scores.return_value = np.array([.76,.94,.71])
        def answer(*args,**kwargs):
            if kwargs['slot']==1:
                self.ready = False
                return 'VETO'
            return 'HERE'
        self.engine.ask.side_effect = answer
        with self.assertRaises(InterruptedError):
            self.s._check_source(self.original,self.s.speech,lambda:self.ready)
        self.assertIsNone(self.s.checked_strip)
        self.assertTrue(self.s.checked_source[1])

    def test_partial_refusal_survives_plan_extension_and_flush(self):
        steps = (Order('down'),)
        prior = Proposal(self.s.speech, steps)
        self.s.speech = Speech(2, 'Earlier input continued')
        self.s.draft = Proposal(self.s.speech, steps, prior, False)
        with patch.object(self.s, '_apply', side_effect=Refused('Unexpected send')) as act:
            with self.assertRaises(Refused):
                self.s._preview(self.s.draft, self.s.speech, [])
            extended = (*steps, Order('find'))
            self.s.draft = Proposal(self.s.speech, extended, prior)
            with self.assertRaises(Refused):
                self.s._preview(self.s.draft, self.s.speech, [])
            self.s._publish('Earlier input continued.', True, 0)
            self.s.draft = Proposal(self.s.speech, extended, prior)
            self.s.release()
            self.s.flushed.set()
            self.s._decide()
            act.assert_not_called()
        self.assertEqual(self.s.outcome, 'error')
        self.engine.ask.assert_called_once()

    def test_repeated_motion_cannot_bypass_source(self):
        self.s.memory.last = 'down'
        self.s._publish('One final instruction', True, 0)
        self.s.draft = Proposal(self.s.speech, (Order('repeat'),))
        self.s.release()
        self.s.flushed.set()
        with patch.object(self.s, '_apply', side_effect=Refused('Unexpected send')) as act:
            self.s._decide()
            act.assert_not_called()
        self.engine.ask.assert_called_once()
        self.assertEqual(self.s.outcome, 'error')


if __name__ == '__main__':
    unittest.main()
