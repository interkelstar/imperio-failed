"""One selected document can still contain two plausible answers. No desktop."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))
from retitle import ORIGIN, ARRIVAL, UPDATED, NOTICE, OTHER, WIN, WORDS, ORDERS, change
from desk_actions import Action, Order, Result
from desk_session import Proposal, Session, Speech


class Residual(unittest.TestCase):
    def turn(self, op, *, other=NOTICE, destination=ARRIVAL, alternate='', motion=None,
             during=None, scope=False, verify=True, suffix=(), unified=True, here=False,
             original=None, speaker=(True,True)):
        s = Session(WIN, None, lambda: (None, None))
        s.scene = ARRIVAL if here else ORIGIN
        s.speech = Speech(1, WORDS, True, revised=bool(alternate), alternate=alternate)
        proposed = (Order(op), *suffix) if here else (Order('open' if scope else 'tab'), Order(op), *suffix)
        scoped = proposed if here else (ORDERS[0], *proposed[1:])
        s.draft = Proposal(s.speech, proposed)
        s.release()
        s.flushed.set()
        effects, readings = [], []

        def ground(engine, retrieval, valid, words, order, before, *args, **kwargs):
            self.assertTrue(valid())
            if order.op == 'tab':
                return Action('tab', before.tabs[1])
            if order.op in ('read', 'find'):
                readings.append(words)
                item = NOTICE if words == WORDS else other
                if during and words == alternate:
                    during(s)
                return Action('reveal' if order.op == 'find' else 'inspect', item)
            return Action(op, before.scrollable)

        def apply(action, before, valid):
            self.assertTrue(valid())
            effects.append(action.op)
            if action.op == 'tab':
                s.scene = destination
                return Result(ARRIVAL)
            self.assertEqual(before, destination)
            if action.op in ('reveal', 'inspect'):
                self.assertEqual(action.item, NOTICE)
                return Result(destination, NOTICE.name, changed=False)
            return Result(destination)

        def position(engine, text, valid):
            return motion if text != WORDS else original or op

        with patch.object(s, '_apply', side_effect=apply), patch.object(s, '_verify_answer'), \
                patch.object(s, '_confirm_visit'), patch.object(s, '_reported', return_value=False), \
                patch.object(s, '_visit_probe', return_value=None), \
                patch('desk_session.resolve_scope', return_value=scoped), \
                patch('desk_session.corroborate', return_value=verify), \
                patch('desk_session.single_evidence', return_value=unified), \
                patch('desk_session.requests_evidence',
                      side_effect=lambda e,w,c:speaker[int(w!=WORDS)]), \
                patch('desk_session.research_scope', return_value=False), \
                patch('desk_session.passive_request', return_value=True), \
                patch('desk_session.line_permits', return_value=True), \
                patch('desk_session.source_permits', return_value=True), \
                patch('desk_session.ground', side_effect=ground), \
                patch('desk_session.visit_goal', return_value='partial'), \
                patch('desk_session.visit_position', side_effect=position):
            s._decide()
        return s.outcome, effects, readings

    def test_same_document_is_not_same_fact(self):
        for op in ('read','find'):
            for other in (OTHER, replace(NOTICE, uid=(92,))):
                with self.subTest(op=op, item=other.uid):
                    outcome, effects, _ = self.turn(op, alternate='Other question', other=other)
                    self.assertEqual((outcome, effects), ('error', ['tab']))

    def test_same_exact_fact_across_both_readings(self):
        for op, effect in (('read','inspect'), ('find','reveal')):
            outcome, effects, readings = self.turn(op, alternate='Same question')
            self.assertEqual((outcome, effects), ('done', ['tab', effect]))
            self.assertEqual(readings, [WORDS, 'Same question'])
            self.assertEqual(self.turn(op)[2], [WORDS])

    def test_cancellation_during_second_binding(self):
        for op in ('read','find'):
            outcome, effects, _ = self.turn(op, alternate='Alternative', during=lambda s:s.cancel())
            self.assertNotEqual(outcome, 'done')
            self.assertEqual(effects, ['tab'])

    def test_motion_needs_the_same_destination(self):
        for op in ('bottom','top','pagedown','pageup','down','up'):
            for other in (op,'none','down' if op != 'down' else 'up'):
                with self.subTest(op=op, other=other):
                    result, effects, _ = self.turn(op, alternate='Other motion', motion=other)
                    self.assertEqual(effects, ['tab',op] if op==other else ['tab'])
                    self.assertEqual(result, 'done' if op==other else 'error')
        self.assertEqual(self.turn('up', alternate='Other', motion='up', original='down')[:2],
                         ('error',['tab']))

    def test_self_directed_search_keeps_the_visit_without_extra_input(self):
        for speaker in ((False,True),(True,False),(False,False)):
            for op in ('read','find'):
                outcome, effects, _ = self.turn(op, alternate='Alternative', speaker=speaker)
                self.assertEqual((outcome,effects),('error',['tab']))

    def test_find_and_read_must_share_a_single_proven_answer(self):
        for frame in (ARRIVAL, UPDATED):
            for scope in (False, True):
                for unified in (True, False):
                    with self.subTest(frame=frame.title, scope=scope, unified=unified):
                        result, effects, _ = self.turn('find', destination=frame, scope=scope,
                                                       suffix=(Order('read'),), unified=unified)
                        self.assertEqual(effects, ['tab','reveal'] if unified else ['tab'])
                        self.assertEqual(result, 'done' if unified else 'error')

    def test_refined_speech_must_reprove_new_caption_before_continuation(self):
        for op in ('bottom', 'read'):
            for scope in (False, True):
                result, effects, _ = self.turn(op, alternate='Alternative', destination=UPDATED,
                                               scope=scope, motion=op)
                self.assertEqual((result, effects), ('done', ['tab', 'inspect' if op=='read' else op]))
            for alternate, verify in (('Alternative', False), ('не надо', True)):
                outcome, effects, _ = self.turn(op, alternate=alternate, destination=UPDATED,
                                               verify=verify, motion=op)
                self.assertEqual((outcome, effects), ('error', ['tab']))
            for frame in (change(UPDATED, -2, name='Changed'), change(UPDATED, -1, visible=True)):
                result, effects, _ = self.turn(op, alternate='Alternative', destination=frame, motion=op)
                self.assertEqual((result, effects), ('error', ['tab']))

    def test_local_retrieval_and_display_have_the_same_contract(self):
        for unified, other in ((True, NOTICE), (True, OTHER), (False, NOTICE)):
            result, effects, _ = self.turn('find', alternate='Second request', other=other,
                                           suffix=(Order('read'),), unified=unified, here=True)
            expected = unified and other == NOTICE
            self.assertEqual(result, 'done' if expected else 'error')
            self.assertEqual(effects, ['inspect'] if expected else [])


if __name__ == '__main__':
    unittest.main()
