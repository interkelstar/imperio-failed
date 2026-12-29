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
             during=None, scope=False, verify=True, suffix=()):
        s = Session(WIN, None, lambda: (None, None))
        s.scene = ORIGIN
        s.speech = Speech(1, WORDS, True, revised=bool(alternate), alternate=alternate)
        proposed = (Order('open' if scope else 'tab'), Order(op), *suffix)
        scoped = (ORDERS[0], *proposed[1:])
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
            return motion if text != WORDS else op

        with patch.object(s, '_apply', side_effect=apply), patch.object(s, '_verify_answer'), \
                patch.object(s, '_confirm_visit'), patch.object(s, '_reported', return_value=False), \
                patch.object(s, '_visit_probe', return_value=None), \
                patch('desk_session.resolve_scope', return_value=scoped), \
                patch('desk_session.corroborate', return_value=verify), \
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


if __name__ == '__main__':
    unittest.main()
