"""Retain the complete choice of evidence through painting and deferred delivery."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).parent))
from document import scene, change
from desk_access import Changed, Refused, Window
from desk_actions import Action, Order, Result, execute, require_evidence
from desk_ground import Memory, ground
from desk_session import Proposal, Reading, Session


def additional(s):
    extra = replace(s.items[4], uid=(19,), name='Another value applies on holidays')
    return replace(s, items=s.items+(extra,))


class Answers(unittest.TestCase):
    def setUp(self):
        self.base = change(scene(),4,ops=frozenset({'ScrollItem'}))
        self.base = change(additional(self.base),5,name='Consult a timetable')
        self.answer = self.base.items[4]
        self.changed = change(self.base,5,name='A correction to the original value')
        self.native = replace(self.base,window=replace(self.base.window,app='fixture.exe'))

    def test_incomplete_is_never_an_answer(self):
        for start in self.base, self.native:
            with self.assertRaises(Refused):
                require_evidence(replace(start,incomplete=True), self.answer)

    def passive(self, text='How high is it?', *, accept=True, here=True, named=False,
                command='inspect', start=None, ops=('wait',), attribution='A',
                source=True, proof=True, alternative=None):
        access = Mock()
        start = start or self.base
        access.snapshot.return_value = start
        engine = Mock()
        engine.ask.return_value = attribution
        s = Session(start.window, None, lambda: (engine, None))
        s.scene = start
        s._publish(text,True,0,refinement=alternative)
        s.release()
        s.flushed.set()
        s.draft = Proposal(s.speech,tuple(map(Order, ops)))
        with patch.object(s,'_submit',side_effect=lambda f,*args:f(access)), \
                patch.object(Window,'valid',return_value=True), \
                patch('desk_session.passive_request',return_value=here), \
                patch('desk_session.source_permits', side_effect=source if isinstance(source,list) else None,
                      return_value=source), \
                patch('desk_session.line_permits', side_effect=proof if isinstance(proof,list) else None,
                      return_value=proof), \
                patch('desk_session.research_scope',return_value=named), \
                patch('desk_session.requests_evidence',return_value=accept), \
                patch('desk_session.ground',return_value=Action(command,start.items[4])):
            s._decide()
        self.assertEqual(s.sent,0)
        access.pattern.assert_not_called()
        return s

    def test_passive_answer_undergoes_both_freshness_checks(self):
        s = self.passive()
        self.assertEqual((s.outcome,s.detail),('done',self.answer.name))
        self.assertEqual(s.count,1)
        self.assertTrue(s.answer)

    def test_passive_request_can_be_a_statement_but_still_needs_both_evidence_checks(self):
        s = self.passive(text='I need the exact height')
        self.assertEqual((s.outcome,s.detail),('done',self.answer.name))
        for kwargs in (dict(source=False),dict(proof=False),dict(source=[True,False]),
                       dict(proof=[True,False])):
            s = self.passive(text='I need the height', alternative='I need the price', **kwargs)
            self.assertEqual((s.outcome,s.detail,s.count),('error','',0))
            self.assertFalse(s.answer)

    def test_title_verdict_is_blind_to_the_apparent_answer(self):
        from desk_intent import source_permits, line_permits, passive_request
        engine = Mock()
        engine.ask.return_value = 'A'
        self.assertTrue(passive_request(engine,'Show the cost',lambda:True))
        self.assertNotIn('Source',engine.ask.call_args.args[0])
        self.assertTrue(source_permits(engine,'Show the cost','Source',lambda:True))
        self.assertNotIn('Amount',engine.ask.call_args.args[0])
        self.assertTrue(line_permits(engine,'Show the cost','Source','Amount',lambda:True))
        self.assertIn('Amount',engine.ask.call_args.args[0])
        for reply in ('B','','AB','a','A '):
            engine.ask.return_value = reply
            self.assertFalse(passive_request(engine,'Show the cost',lambda:True))
            self.assertFalse(source_permits(engine,'Show the cost','Source',lambda:True))
            self.assertFalse(line_permits(engine,'Show the cost','Source','Amount',lambda:True))

    def test_explicit_read_must_check_source_even_on_a_single_tab(self):
        only = replace(self.base,items=tuple(v for i,v in enumerate(self.base.items) if i!=2))
        self.assertEqual(len(only.tabs),1)
        for op in ('read','find'):
            for kwargs in (dict(source=False),dict(proof=False),dict(named=True),
                           dict(proof=[True,False],alternative='What is the price?')):
                s = self.passive(ops=(op,),start=only,**kwargs)
                self.assertEqual((s.outcome,s.detail,s.count),('error','',0))
                self.assertFalse(s.answer)

    def test_passive_read_needs_the_speakers_own_request(self):
        for reply in ('B', '', 'AB'):
            s = self.passive(attribution=reply)
            self.assertEqual((s.outcome,s.detail,s.count),('error','',0))
            self.assertFalse(s.answer)
            self.assertIn('Уточни',s.message)

    def test_declarative_lookup_still_checks_the_named_source(self):
        for op in ('read', 'find'):
            for other, vote in ((None, False), ('I need the other price', [True,False])):
                with self.subTest(op=op, alternative=other):
                    s = self.passive(text='Show the price from the brochure', ops=(op,),
                                     alternative=other, source=vote)
                    self.assertEqual((s.outcome,s.detail,s.count),('error','',0))
                    self.assertEqual(s.message,'Уточни источник')

    def test_narrow_visible_lookup_only_after_original_checks(self):
        for op in ('inspect','reveal'):
            for after in (False,True):
                with self.subTest(op=op, after_visit=after):
                    s = Session(self.base.window,None,lambda:(Mock(),None))
                    s._publish('Show me the terms',True,0)
                    with patch.object(s,'_dispatch') as submit, \
                            patch('desk_session.inquiry_conflict') as inquiry, \
                            patch('desk_session.attribution_conflict',return_value=False) as direct, \
                            patch('desk_session.withdrawal_conflict',return_value=False) as withdrawn:
                        s._apply(Action(op,self.answer,after_visit=after),self.base,lambda:True)
                        direct.assert_called_once()
                        withdrawn.assert_called_once()
                        inquiry.assert_not_called()
                        submit.assert_called_once()
                        limited = submit.call_args.args[0]
                        self.assertEqual(limited,Action('inspect',self.answer,'visible-only',after_visit=after))
                        access = Mock()
                        access.snapshot.return_value = change(self.base,4,visible=False)
                        with patch.object(Window,'valid',return_value=True), self.assertRaises(Changed):
                            execute(access,self.base,limited,lambda:True,lambda:True)
                        access.pattern.assert_not_called()

    def test_lookup_cannot_change_purpose_to_escape_a_withdrawal(self):
        s = Session(self.base.window,None,lambda:(Mock(),None))
        s._publish('I changed my mind',True,0)
        with patch.object(s,'_dispatch') as submit, \
                patch('desk_session.inquiry_conflict') as inquiry, \
                patch('desk_session.attribution_conflict',return_value=False), \
                patch('desk_session.withdrawal_conflict',return_value=True), self.assertRaises(Refused):
            s._apply(Action('reveal',self.answer),self.base,lambda:True)
        submit.assert_not_called()
        inquiry.assert_not_called()

    def test_direct_visible_fact_cannot_turn_into_scroll_permission(self):
        for op in ('read','find'):
            with self.subTest(op=op), patch('desk_session.inquiry_conflict', return_value=False) as read, \
                    patch('desk_session.attribution_conflict', return_value=True) as motion:
                s = self.passive(ops=(op,), command='reveal')
                self.assertEqual((s.outcome,s.detail),('done',self.answer.name))
                read.assert_called_once()
                motion.assert_not_called()
                hidden = change(self.base,4,visible=False)
                s = self.passive(ops=(op,), command='reveal', start=hidden)
                self.assertEqual((s.outcome,s.count),('error',0))
                read.assert_called_once()
                if op=='find':
                    motion.assert_called_once()
                else:
                    motion.assert_not_called()

    def intermediate(self, *, change_after=False, host=True, abort=False):
        source = self.base
        access = Mock()
        access.snapshot.return_value = source
        s = Session(source.window, None, lambda: (Mock(),None))
        s.scene = source
        s._publish('Find and proceed',True,0)
        s.release()
        s.flushed.set()
        s.draft = Proposal(s.speech,(Order('read'),Order('next')))
        order = []
        def verify(work, current):
            order.append('verify')
            return work(access)
        def apply(action, before, current):
            order.append(action.op)
            return Result(source,self.answer.name,False) if action.op=='inspect' else Result(source)
        if host:
            s.before_answer = lambda session: order.append('arm')
        def tick(session, transfer, event):
            if event is transfer.read:
                order.append('read')
                if abort:
                    session.cancel()
                if change_after:
                    access.snapshot.return_value = self.changed
            else:
                self.assertTrue(transfer.verified.is_set())
                order.append('clear')
            event.set()
        with patch.object(s,'_submit',side_effect=verify),patch.object(s,'_apply',side_effect=apply), \
                patch.object(s,'_wait_display',side_effect=lambda t,e:tick(s,t,e)), \
                patch('desk_session.research_scope',return_value=False), \
                patch('desk_session.source_permits',return_value=True), \
                patch.object(Window,'valid',return_value=True), \
                patch('desk_session.ground',side_effect=[Action('inspect',self.answer),
                                                         Action('tab',source.tabs[1])]):
            s._decide()
        return s, order

    def test_present_and_validate_before_leaving_the_source(self):
        s, order = self.intermediate()
        self.assertEqual(order,['inspect','arm','verify','read','verify','clear','tab'])
        self.assertEqual(s.outcome,'done')
        self.assertFalse(s.answer)
        self.assertFalse(s.detail)

    def test_no_following_action_without_current_presentation(self):
        for kwargs in (dict(host=False),dict(change_after=True),dict(abort=True)):
            with self.subTest(kwargs=kwargs):
                s, order = self.intermediate(**kwargs)
                self.assertNotIn('tab',order)
                self.assertNotEqual(s.outcome,'done')

    def test_existing_observer_invalidates_a_reading_on_evidence_edit(self):
        from queue import Empty
        s = Session(self.base.window,None,None)
        s.scene = self.base
        s.detail = self.answer.name
        s._remember(self.base,Order('read'),Result(self.base,s.detail),Action('inspect',self.answer))
        s.intermediate = Reading(s.answer)
        access = Mock()
        access.snapshot.side_effect = [self.base,self.changed]
        with patch.object(s.jobs,'get',side_effect=[Empty,Empty,AssertionError('continued')]), \
                self.assertRaises(Changed):
            s._apartment(access)
        self.assertEqual(access.snapshot.call_count,2)
        self.assertFalse(s.intermediate.hidden.is_set())

    def test_passive_question_cannot_authorize_motion_or_cancel_a_constraint(self):
        for kwargs in (dict(accept=False), dict(here=False), dict(named=True),
                       dict(command='tab'), dict(command='reveal'), dict(start=self.native),
                       dict(start=change(self.base,4,visible=False)), dict(start=replace(self.base,private=True)),
                       dict(start=change(self.base,4,role='Button')), dict(text='A question',here=False),
                       dict(text='«Question?»'), dict(text='Не надо?'), dict(ops=('stop','wait'))):
            with self.subTest(kwargs=kwargs):
                s = self.passive(**kwargs)
                self.assertEqual((s.outcome,s.count),('error',0))

    def test_passive_binding_cannot_dispatch_scroll_into_view(self):
        access = Mock()
        start = change(self.base,4,visible=False)
        access.snapshot.return_value = start
        with patch.object(Window,'valid',return_value=True), self.assertRaises(Changed):
            execute(access,start,Action('inspect',start.items[4],'visible-only'),lambda:True,lambda:True)
        access.pattern.assert_not_called()

    def test_no_answer_from_an_incomplete_catalog(self):
        engine = Mock()
        with self.assertRaises(Refused):
            ground(engine,None,lambda:True,'Some fact',Order('find'),
                   replace(self.native,incomplete=True),Memory())
        engine.ask.assert_not_called()

    def test_control_labels_also_require_support(self):
        for start in self.base, self.native:
            for role in 'Hyperlink','Button','ListItem','Text':
                with self.subTest(browser=start.window.browser, role=role):
                    page = change(start,4,role=role,name='Opening hours')
                    row = page.items[4]
                    resolved = (row,None) if page.window.browser else row
                    engine = Mock()
                    eligible = page.window.browser or role == 'Text'
                    # A positive model answer must not rescue a native control.
                    engine.ask.return_value = 'no' if eligible else 'yes'
                    with patch('desk_ground.resolve',return_value=resolved), self.assertRaises(Refused):
                        ground(engine,None,lambda:True,'What time does it open?',Order('find'),
                               page,Memory())
                    self.assertEqual(engine.ask.call_count,int(eligible))

    def test_post_scroll_rechecks_the_rest_of_the_page(self):
        start = change(self.base,4,visible=False)
        for last in additional(self.base), self.changed, replace(self.base,items=self.base.items[:-1]):
            access = Mock()
            access.snapshot.side_effect = [start,start,self.base,last]
            with patch.object(Window,'valid',return_value=True), self.assertRaises(Changed):
                execute(access,start,Action('reveal',start.items[4]),lambda:True,lambda:True)
            access.pattern.return_value.ScrollIntoView.assert_called_once()

    def test_native_reveal_never_scrolls_for_hidden_evidence(self):
        start = change(self.native,4,visible=False)
        for op in ('reveal','inspect'):
            access = Mock()
            access.snapshot.return_value = start
            with patch.object(Window,'valid',return_value=True), self.assertRaises(Refused):
                execute(access,start,Action(op,start.items[4]),lambda:True,lambda:True)
            access.pattern.assert_not_called()

    def test_visible_native_reveal_still_checks_ancestry(self):
        access = Mock()
        access.snapshot.return_value = self.native
        with patch.object(Window,'valid',return_value=True):
            result = execute(access,self.native,Action('reveal',self.answer),lambda:True,lambda:True)
            access.require_document.assert_called_once_with(self.native,self.answer)
            access.require_document.side_effect = Changed
            with self.assertRaises(Changed):
                execute(access,self.native,Action('inspect',self.answer),lambda:True,lambda:True)
        self.assertEqual(result.detail,self.answer.name)
        self.assertFalse(result.changed)
        access.pattern.assert_not_called()

    def test_provider_cannot_reveal_after_a_competitor_appears(self):
        start = change(self.base,4,visible=False)
        for latest in (change(start,2,name='Replaced'), additional(start), change(start,5,name='Correction')):
            access = Mock()
            access.snapshot.side_effect = [start,latest]
            step = Action('reveal',start.items[4],after_visit=True)
            attempt = Mock()
            with patch.object(Window,'valid',return_value=True), self.assertRaises(Changed):
                execute(access,start,step,lambda:True,lambda:True,attempting=attempt)
            attempt.assert_not_called()
            access.pattern.return_value.ScrollIntoView.assert_not_called()

    def test_release_preserves_the_evidence_set(self):
        for start in self.base, self.native:
            s = Session(start.window, None, None)
            s.scene = start
            s._publish('When?',True,0)
            s.release()
            s.flushed.set()
            s.detail = self.answer.name
            s._remember(start,Order('read'),Result(start,s.detail),Action('inspect',self.answer))
            access = Mock()
            def submit(check, valid):
                return check(access)
            with patch.object(s,'_submit',side_effect=submit), patch.object(Window,'valid',return_value=True):
                access.snapshot.return_value = start
                s._verify_answer(s.speech)
                for other in (change(start,5,name='Different fact'), additional(start),
                              replace(start,items=start.items[:-1]),change(start,5,role='Button')):
                    access.snapshot.return_value = other
                    with self.assertRaises(Changed):
                        s._verify_answer(s.speech)


if __name__ == '__main__':
    unittest.main()
