"""After-visit authority and cancellation, using only inert model and UI replies."""
from dataclasses import replace
from unittest.mock import Mock, patch
import unittest

from desk_actions import Action, Order, Result
from desk_access import Item
from desk_session import Proposal, Session, Speech
from desk_intent import POSITION_STATES, visit_goal, visit_question, visit_position
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from threats import WIN, page


class Arrival(unittest.TestCase):
    def test_conflicting_title_vote_cannot_redirect(self):
        from desk_access import Refused
        from desk_ground import verify_visit
        scene = page(0)
        first, second, third = scene.tabs
        tabs = first, replace(second, name='Gallery Fresco'), replace(third, name='Gallery Sculpture')
        engine = Mock()
        verify_visit(engine, 'Visit the gallery of statuary', tabs, tabs[2], lambda: True)
        engine.ask.assert_not_called()
        words = 'Visit the gallery of sculpture'
        for reply in ('0','1','3'):
            engine.ask.return_value = reply
            with self.assertRaises(Refused):
                verify_visit(engine, words, tabs, tabs[1], lambda: True)
        engine.ask.return_value = '2'
        verify_visit(engine, words, tabs, tabs[1], lambda: True)
        with self.assertRaises(InterruptedError):
            verify_visit(engine, words, tabs, tabs[1], lambda: False)

    def test_conflict_prevents_an_early_tab_actuation(self):
        session = Session(WIN, None, None)
        session.scene = page(0)
        session.speech = Speech(2, 'Покажи Море справа')
        order = (Order('tab'),)
        session.draft = Proposal(session.speech, order, Proposal(Speech(1,'Покажи Море'), order))
        with patch.object(session.tabs, 'match', return_value=session.scene.tabs[1]), \
                patch.object(session, '_apply') as send:
            session._preview(session.draft,session.speech,[])
            send.assert_not_called()

    def run_turn(self, answers, *, move='', visible=True, role='Text', private=False, change=False,
                 retitle=None):
        engine = Mock()
        origin = page(0)
        dest = page(1)
        item = Item((90,), role, 'An observation', (20, 200, 145, 300),
                    visible, True, frozenset({'ScrollItem'}))
        dest = replace(dest, items=(*dest.items, item), private=private)
        if retitle is not None:
            dest = replace(dest, items=tuple(
                replace(row,name='Replacement') if row == dest.tabs[retitle] else row
                for row in dest.items))
        session = Session(WIN, None, lambda: (engine, None))
        session.scene = origin
        session._publish('Go to the requested document and examine it', True, 0)
        orders = (Order('tab'), Order(move)) if move else (Order('tab'),)
        session.draft = Proposal(session.speech, orders)
        session.release()
        session.flushed.set()
        effects = []
        replies = iter(answers)

        def ask(prompt, *args, **kwargs):
            self.assertEqual(effects, ['tab'])
            self.assertEqual(session.scene, dest)
            self.assertNotIn(item.name, prompt)
            if change:
                session.scene = page(2)
            return next(replies)

        def bind(*args, **kwargs):
            op = args[4].op
            if op == 'tab':
                return Action('tab', origin.tabs[1])
            self.assertEqual(args[5], dest)
            if op == 'find':
                return Action('reveal', item)
            self.assertEqual(op, move)
            return Action(op, dest.scrollable)

        def apply(action, before, valid):
            self.assertTrue(valid())
            effects.append(action.op)
            session.scene = dest
            if action.op == 'inspect':
                self.assertEqual(action.value, 'visible-only')
            return Result(dest, item.name if action.op in ('inspect','reveal') else '')

        engine.ask.side_effect = ask
        with patch.object(session, '_apply', side_effect=apply), \
                patch.object(session, '_verify_answer') as verify, \
                patch('desk_session.ground', side_effect=bind):
            session._decide()
        self.assertEqual(verify.call_count, int(effects[-1] in ('inspect', 'reveal')))
        return effects, session.outcome

    def test_distance_can_only_withhold(self):
        self.assertEqual(self.run_turn(['Сдвинуть'], move='down'), (['tab','down'], 'done'))
        for answer in ('Остаться', 'Искать', 'Край', 'Перелистнуть'):
            self.assertEqual(self.run_turn([answer], move='down'), (['tab'], 'error'))

    def test_sealed_plan_must_preserve_source_and_alternatives_on_arrival(self):
        for retitle in (1,2):
            with self.subTest(tab=retitle):
                self.assertEqual(self.run_turn(['Сдвинуть'], move='down', retitle=retitle),
                                 (['tab'],'error'))
                self.assertEqual(self.run_turn(['information','Искать'], retitle=retitle),
                                 (['tab'],'error'))

    def test_long_move_requires_exact_distance_and_direction(self):
        for move in ('top','pageup','bottom','pagedown'):
            for answer, predicted in POSITION_STATES.items():
                with self.subTest(move=move,predicted=predicted):
                    expected = (['tab',move],'done') if predicted==move else (['tab'],'error')
                    self.assertEqual(self.run_turn([answer], move=move),expected)

    def test_long_or_short_verdict_cannot_grant_a_later_revision(self):
        from desk_access import Refused
        engine = Mock()
        s = Session(WIN, None, lambda: (engine, None))
        s.scene = page(1)
        next_tab = Order('next')
        speech = Speech(2, 'Visit then go down')
        engine.ask.side_effect = ['достигнута нижняя граница документа','прежнее положение','Остаться']
        s._check_travel(speech, lambda:True, (next_tab,Order('bottom')),1)
        for bound,move in [(speech,'top'),(replace(speech,revision=3),'bottom'),(speech,'down')]:
            with self.assertRaises(Refused):
                s._check_travel(bound, lambda:True, (next_tab,Order(move)),1)
        self.assertEqual(engine.ask.call_count,3)
        s.discard()
        self.assertIsNone(s.checked_position)

    def test_bare_visit_cannot_infer_a_gesture(self):
        self.assertEqual(self.run_turn(['other']), (['tab'], 'done'))

    def test_disputed_information_request_stays_unfinished(self):
        for answer in ('Остаться', 'Сдвинуть', 'Край', 'Перелистнуть'):
            self.assertEqual(self.run_turn(['information',answer]), (['tab'], 'error'))

    def test_only_text_on_verified_page(self):
        self.assertEqual(self.run_turn(['information','Искать']), (['tab','inspect'], 'done'))
        for kw in (dict(change=True), dict(role='Button'), dict(private=True)):
            self.assertEqual(self.run_turn(['information','Искать'], **kw), (['tab'], 'error'))

    def test_offscreen_requires_explicit_evidence(self):
        self.assertEqual(self.run_turn(['information','Искать','NO'], visible=False), (['tab'], 'error'))
        self.assertEqual(self.run_turn(['information','Искать','YES'], visible=False), (['tab','reveal'], 'done'))

    def test_stale_replies_rejected(self):
        engine = Mock()
        for ask, reply in ((visit_goal, 'Край'), (visit_question, 'information'),
                           (visit_position, 'прежнее положение')):
            engine.ask.return_value = reply
            with self.assertRaises(InterruptedError):
                ask(engine, 'New speech', lambda: False)

    def test_withdrawn_question_cannot_display_pending_evidence(self):
        from desk_access import Changed
        s = Session(WIN, None, None)
        after = page(1)
        evidence = Item((90,), 'Text', 'Observation', (20, 200, 145, 300),
                        True, True, frozenset())
        old = Speech(1, 'Show me this fact', True)
        s.speech = Speech(2, 'Just the tab', True)
        s._remember(after, Order('read'), Result(after, evidence.name), Action('inspect', evidence), old)
        with self.assertRaises(Changed):
            s._verify_answer(s.speech)

    def test_preview_cannot_bypass_veto(self):
        engine = Mock()
        engine.ask.return_value = 'Край'
        s = Session(WIN, None, lambda: (engine,None))
        s.scene = page(1)
        ops = Order('tab'), Order('down')
        s.speech = Speech(2, 'Visit then go down')
        s.draft = Proposal(s.speech, ops, Proposal(Speech(1,'Visit then'), ops))
        with patch.object(s, '_apply') as send:
            from desk_access import Refused
            with self.assertRaises(Refused):
                s._preview(s.draft, s.speech, [ops[0]], (page(0), page(0).tabs[1], s.speech))
            with self.assertRaises(Refused):
                s._check_travel(s.speech, lambda: True, (*ops, Order('back')), 1)
            self.assertEqual(engine.ask.call_count, 1)
            send.assert_not_called()


if __name__ == '__main__':
    unittest.main()
