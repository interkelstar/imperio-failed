"""A reported fact must be attributed and grounded on both acoustic readings."""
from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))
from retitle import WIN, ARRIVAL, NOTICE, OTHER, change
from desk_session import Session, Proposal, Speech
from desk_actions import Action, Order, Result


class CurrentFact(unittest.TestCase):
    def run_example(self, *, op='read', punctuation='', alternate='', other=NOTICE,
                    purpose=True, title=True, proof=True, owner=True, swap=None,
                    caution=False, control=True, passive=True, withdrawn=False,
                    quote=False, reported=False, candidate=NOTICE, scope=False,
                    pair=False, unified=True, refine=False):
        s = Session(WIN, None, lambda: (None, None))
        raw = ('Скажи время начала' if caution else 'Сообщи мне время начала')+punctuation
        s.speech = Speech(1, raw, True, alternate=alternate, revised=bool(alternate), quoted=quote)
        if refine:
            s.speech = Speech()
            s._publish(raw.removesuffix('?'),True,0,refinement=raw)
            self.assertTrue(s.speech.revised and s.speech.question_mark_only)
        s.draft = Proposal(s.speech, (Order('find'),Order('read')) if pair else (Order(op),))
        s.scene = ARRIVAL
        s.release()
        s.flushed.set()
        checks, displays, queries = [], [], []

        def observe(name, accepted):
            def decide(engine, words, *args, **kwargs):
                checks.append((name, words))
                return accepted
            return decide

        def resolve(engine, retrieval, valid, words, order, before, *args, **kwargs):
            self.assertTrue(valid())
            self.assertEqual(before, ARRIVAL)
            queries.append(words)
            if words == alternate and swap:
                swap(s)
            return Action('inspect' if order.op=='read' else 'reveal',
                          candidate if words==raw else other)

        def display(action, before, current):
            self.assertTrue(current())
            self.assertEqual(action.op, 'inspect')
            self.assertEqual(action.value, 'visible-only')
            self.assertEqual(action.item, NOTICE)
            displays.append(action)
            return Result(before, NOTICE.name, changed=False)

        with ExitStack() as stack:
            stack.enter_context(patch.object(s, '_dispatch', side_effect=display))
            stack.enter_context(patch.object(s, '_verify_answer'))
            stack.enter_context(patch('desk_session.ground', side_effect=resolve))
            for name, result in dict(corroborate=control, reported=reported, passive_request=passive,
                                     requests_evidence=purpose, research_scope=scope,
                                     source_permits=title, line_permits=proof,
                                     inquiry_conflict=not owner, attribution_conflict=False,
                                     single_evidence=unified, withdrawal_conflict=withdrawn).items():
                stack.enter_context(patch('desk_session.'+name, side_effect=observe(name, result)))
            s._decide()
        return s.outcome, queries, checks, displays

    def test_joint_question_cannot_bypass_the_single_read_contract(self):
        for punctuation in ('','?'):
            for name in ('purpose','title','proof','owner','unified'):
                outcome, _, _, displays = self.run_example(pair=True,punctuation=punctuation,**{name:False})
                self.assertEqual((outcome,displays),('error',[]))
            result, _, checks, displays = self.run_example(pair=True,punctuation=punctuation)
            self.assertEqual((result,len(displays)),('done',1))
            self.assertIn('inquiry_conflict',[name for name,_ in checks])

    def test_question_punctuation_keeps_all_constraints_and_never_grants_input(self):
        for kwargs in ({},dict(owner=False),dict(withdrawn=True),dict(candidate=OTHER)):
            result, _, _, displays = self.run_example(
                punctuation='?',caution=True,control=False,refine=True,**kwargs)
            self.assertEqual((result,len(displays)),('error',0) if kwargs else ('done',1))
        for final in ('Earlier words?', 'New word?', 'Same words!', 'Same words. Why?'):
            s=Session(WIN,None,None)
            s._publish('Same words',True,0,refinement=final)
            self.assertFalse(s.speech.question_mark_only)

    def test_exact_punctuation_in_the_listener_preserves_real_edits(self):
        # _listen joins the optional earlier segment with one space,
        # including on the first segment. The second decoder does not.
        for primary, final, same in (
                (' First reading','First reading?',True),
                (' First reading.','First reading?',True),
                (' First reading','First, reading?',False),
                (' First reading','First edition?',False),
                (' Earlier. First reading','First reading?',False),
                (' One reading','«One reading?»',False),
                (' First reading?','First reading',False)):
            with self.subTest(primary=primary,final=final):
                s=Session(WIN,None,None)
                s._publish(primary,True,0,refinement=final)
                self.assertEqual(s.speech.question_mark_only,same)

    def test_unpunctuated_read_cannot_skip_a_denial(self):
        for name in ('purpose','title','proof','owner'):
            with self.subTest(name=name):
                outcome, _, _, displays = self.run_example(**{name:False})
                self.assertEqual((outcome, displays), ('error', []))

    def test_visible_read_has_same_proof_with_or_without_question_mark(self):
        for end in ('', '.', '?'):
            with self.subTest(punctuation=end):
                result, queries, checks, displays = self.run_example(punctuation=end)
                self.assertEqual((result,len(displays)), ('done',1))
                for name in ('requests_evidence','source_permits','line_permits','inquiry_conflict'):
                    self.assertIn((name,queries[0]),checks)

    def test_whole_answer_must_survive_both_readings(self):
        for end in ('', '?'):
            for op in ('read','find'):
                for rival in (OTHER, replace(NOTICE, uid=(171,))):
                    with self.subTest(op=op, punctuation=end, uid=rival.uid):
                        result, queries, _, displays = self.run_example(
                            op=op, punctuation=end, alternate='Адрес точки выдачи', other=rival)
                        self.assertEqual((result, displays),('error',[]))

    def test_fresh_matching_evidence_is_passive(self):
        for op in ('find','read'):
            with self.subTest(op=op):
                result, queries, checks, displays = self.run_example(
                    op=op, punctuation='?', alternate='Когда начинают?')
                self.assertEqual((result, len(displays)), ('done',1))
                self.assertEqual(queries,['Сообщи мне время начала?', 'Когда начинают?'])
                for word in queries:
                    self.assertIn(('line_permits',word),checks)
                    self.assertIn(('inquiry_conflict',word),checks)

    def test_second_lookup_cannot_hide_a_document_change_or_cancellation(self):
        for swap in (lambda s:s.cancel(), lambda s:setattr(s,'scene',change(ARRIVAL,-2,name='Other'))):
            with self.subTest(swap=swap):
                outcome, _, _, displays = self.run_example(
                    punctuation='?', alternate='Когда начинают?', swap=swap)
                self.assertNotEqual(outcome, 'done')
                self.assertFalse(displays)

    def test_explicit_cautioned_question_does_not_require_control(self):
        for op in ('read','find'):
            outcome, _, checks, displays = self.run_example(
                punctuation='?', caution=True, control=False, op=op)
            self.assertEqual((outcome,len(displays)),('done',1))
            names = [name for name, _ in checks]
            self.assertNotIn('corroborate',names)
            self.assertNotIn('attribution_conflict',names)
            for name in ('reported','withdrawal_conflict','passive_request','requests_evidence',
                         'research_scope','source_permits','line_permits','inquiry_conflict'):
                self.assertIn(name,names)

    def test_cautioned_question_can_never_reveal_or_retry(self):
        for op in ('read','find'):
            for params in (dict(candidate=OTHER), dict(candidate=replace(NOTICE,role='Button')),
                           dict(candidate=replace(NOTICE,complete_name=False)), dict(purpose=False),
                           dict(candidate=replace(NOTICE,uid=(888,))), dict(scope=True), dict(title=False),
                           dict(proof=False), dict(reported=True), dict(passive=False), dict(owner=False),
                           dict(withdrawn=True), dict(quote=True,control=False),
                           dict(alternate='Other request',control=False)):
                with self.subTest(op=op, params=params):
                    outcome, _, _, displays = self.run_example(
                        punctuation='?', caution=True, op=op, **params)
                    self.assertEqual((outcome,displays),('error',[]))


if __name__ == '__main__':
    unittest.main()
