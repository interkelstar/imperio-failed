"""Rebind a named visit on inert UIA observations. No desktop, PCM or models."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

from desk_access import Changed, Item, Refused, Window
from desk_actions import Action, Order, Result, execute
from desk_ground import Memory
from desk_session import Proposal, Session, Speech

sys.path.insert(0, str(Path(__file__).parent))
from threats import WIN, page


def rename(scene, title):
    rows = tuple(replace(i, name=title) if i in (scene.selected, scene.documents[0]) else i
                 for i in scene.items)
    return replace(scene, items=rows, title=title+' — Browser')


def change(scene, index, **fields):
    rows = list(scene.items)
    rows[index] = replace(rows[index], **fields)
    return replace(scene, items=tuple(rows))


ORIGIN = page(0)
NOTICE = Item((88,), 'Text', 'The desk opens at seven', (25, 100, 450, 160),
              True, True, frozenset({'ScrollItem'}))
OTHER = replace(NOTICE, uid=(89,), name='No delivery on Sunday', visible=False)
ARRIVAL = rename(replace(page(1), items=(*page(1).items, NOTICE, OTHER)), 'Город')
UPDATED = rename(ARRIVAL, 'Город — служба доставки')
WORDS = 'Зайди на вкладку Город и найди часы работы'
ORDERS = Order('tab'), Order('find')


class Retitle(unittest.TestCase):
    def test_speech_disagreement_never_turns_a_pending_answer_into_success(self):
        bound = Speech(1,WORDS,True,alternate='Second hypothesis')
        for votes,goals,eligible,expected in (
                ((True,True),(),False,None),
                ((False,True),(),True,None),
                ((True,False),(),True,None),
                ((True,True),('answer','none'),True,None),
                ((True,True),('answer','answer'),True,True),
                ((False,False),(),False,False)):
            session = Session(WIN,None,None)
            with patch('desk_session.visit_question', side_effect=votes), \
                    patch('desk_session.visit_goal', side_effect=goals):
                def check():
                    return session._question_after_selection(None,bound,lambda:True,eligible)
                if expected is None:
                    with self.assertRaises(Refused):
                        check()
                else:
                    self.assertIs(check(),expected)
        with self.assertRaises(InterruptedError):
            session._question_after_selection(None,bound,lambda:False,True)

    def test_empty_utterance_cannot_act_and_an_acoustic_onset_gets_feedback(self):
        for onset in (False,True):
            s = Session(WIN,None,lambda: self.fail('No inference on an empty result'))
            s.epoch = int(onset)
            s.release()
            s.flushed.set()
            s._decide()
            self.assertEqual((s.outcome,s.sent), ('error' if onset else 'idle',0))
            self.assertEqual(bool(s.message),onset)

    def test_browser_pane_mirrors_window_and_selected_annotation_appears(self):
        def shell(scene):
            root = Item((70,), 'Pane', scene.title, (0,0,800,720), True, True, frozenset())
            return replace(scene, items=(root,*scene.items))
        origin = shell(ARRIVAL)
        changed = shell(UPDATED)
        tagged = change(changed,2,name='Current «'+UPDATED.selected.name+'» in a group')
        for latest in (changed,tagged):
            with self.subTest(label=latest.selected.name):
                result, _ = self.turn(op='down',arrival=origin,updated=latest,replies=('2','2','2'))
                self.assertEqual(result,'done')
        for invalid in (
                change(tagged,0,name=ARRIVAL.title), change(tagged,0,uid=(71,)),
                change(tagged,0,role='Button'), change(tagged,0,visible=False),
                change(tagged,0,box=(0,35,800,720)), change(tagged,0,complete_name=False),
                change(tagged,0,name=tagged.title+' — different'),
                change(tagged,2,name=UPDATED.selected.name+' other'),
                change(tagged,-1,visible=True), change(tagged,3,name='New tab')):
            with self.subTest(pane=invalid.items[0].name):
                self.assertEqual(self.turn(op='down',arrival=origin,updated=invalid,
                                           replies=('2',))[0],'error')
        # A wrapper that was already present cannot disappear or change.
        original_tag = change(origin,2,name='Earlier «'+ARRIVAL.selected.name+'»')
        for other in (changed,tagged):
            s = Session(WIN, None, None)
            self.assertFalse(s._mirrored_frame(s._named_source(original_tag),s._named_source(other),other))

    def test_only_the_document_caption_can_change_inside_a_frame(self):
        def annotate(scene, tail=' stable'):
            return replace(scene, items=tuple(
                replace(i,name='Note «'+i.name+'»'+tail) if i is scene.selected else i
                for i in scene.items))
        frame = Session._named_source
        self.assertEqual(frame(annotate(ARRIVAL))[1],frame(annotate(UPDATED))[1])
        self.assertNotEqual(frame(annotate(ARRIVAL))[1],frame(annotate(UPDATED,' altered'))[1])
        self.assertNotEqual(frame(annotate(ARRIVAL))[1],frame(UPDATED)[1])

    def turn(self, *, change_at=1, drift_at=None, replies=(), op='find', veto=False,
             arrival=ARRIVAL, updated=UPDATED, pending=None, scope=None, revised=False):
        engine = Mock()
        s = Session(WIN, None, lambda: (engine, None))
        s.scene = ORIGIN
        s._publish(WORDS if op != 'down' else 'Перейди на Город и прокрути немного вниз', True, 0)
        s.speech = replace(s.speech, revised=revised)
        first = Order(scope) if scope else ORDERS[0]
        s.draft = Proposal(s.speech, ORDERS[:1] if op == 'supplement' else (first, Order(op)))
        s.release()
        s.flushed.set()
        prompts, effects = [], []
        answers = iter(replies)

        def answer(prompt, *args, **kwargs):
            prompts.append(prompt)
            # At the first call the selection is still pending. Later the
            # scene posted by the UIA apartment can advance during retrieval.
            if change_at != 1 and len(prompts) == change_at:
                s.scene = updated
            if len(prompts) == drift_at:
                s.scene = change(updated, -1, name='Changed after the last observation')
            return next(answers)

        def apply(action, before, valid):
            self.assertTrue(valid())
            effects.append(action)
            if len(effects) == 1:
                self.assertEqual(action, Action('tab', ORIGIN.tabs[1]))
                self.assertEqual(before, ORIGIN)
                s.scene = updated if change_at == 1 else pending or arrival
                return Result(arrival)
            self.assertEqual(len(effects), 2)
            self.assertEqual(before, updated)
            self.assertEqual(s.scene, before)
            if op == 'down':
                self.assertEqual(action, Action('down', updated.documents[0], 'arrival-check'))
                return Result(updated)
            self.assertEqual(action, Action('reveal' if op == 'find' else 'inspect', NOTICE,
                                            'visible-only' if op == 'supplement' else '', after_visit=True))
            return Result(updated, NOTICE.name, changed=False)

        def goal(*args):
            if change_at == 0:
                s.scene = updated
            return 'answer' if op == 'supplement' else 'partial'

        engine.ask.side_effect = answer
        with patch.object(s, '_apply', side_effect=apply), patch.object(s, '_verify_answer'), \
                patch('desk_session.tail_conflict', return_value=veto), \
                patch('desk_session.visit_question', return_value=True), \
                patch('desk_session.visit_goal', side_effect=goal):
            s._decide()
        self.assertEqual(len(prompts), len(replies))
        self.assertEqual([a.op for a in effects].count('tab'), 1)
        self.assertEqual(len(effects), 2 if s.outcome == 'done' else 1)
        self.assertNotIn(UPDATED.selected.name, repr(s.memory))
        s.discard()
        self.assertIsNone(s.arrival)
        return s.outcome, prompts

    def test_new_catalog_and_two_independent_source_votes(self):
        for op in ('read', 'find', 'supplement'):
            with self.subTest(op=op):
                result, prompts = self.turn(op=op, replies=('2','2','2','1','yes'))
                self.assertEqual(result, 'done')
                self.assertNotIn(UPDATED.selected.name, prompts[0])
                for prompt in prompts[1:3]:
                    self.assertIn(WORDS, prompt)
                    for tab in UPDATED.tabs:
                        self.assertIn(tab.name, prompt)
                self.assertIn(ORIGIN.selected.name+' (active)', prompts[1])
                self.assertNotIn(UPDATED.selected.name+' (active)', prompts[1])
                self.assertIn(UPDATED.documents[0].name, prompts[3])

    def test_scoped_navigation_must_reprove_both_catalogs(self):
        for scope in ('switch', 'open'):
            for revised, final, expected in ((False,'2','done'),(False,'1','error'),(True,None,'error')):
                with self.subTest(scope=scope,revised=revised,final=final), \
                        patch('desk_session.resolve_scope', return_value=(Order('tab'), Order('down'))), \
                        patch('desk_session.reported', return_value=False) as report, \
                        patch('desk_session.corroborate', return_value=True) as check:
                    votes = ('2','2','2',final) if final else ('2','2')
                    result, prompts = self.turn(scope=scope, op='down', revised=revised, replies=votes)
                    check.assert_called_once()
                    report.assert_called_once()
                    self.assertEqual(result, expected)
                    self.assertNotIn(UPDATED.selected.name, prompts[1])
                    if not revised:
                        self.assertIn(UPDATED.selected.name, prompts[3])
                        self.assertIn('"1": {"name": "'+ORIGIN.selected.name+'", "active": true', prompts[3])

    def test_retrieval_cannot_reuse_old_title_or_switch_passages(self):
        for passage, expected in (('1','done'), ('2','error')):
            with self.subTest(passage=passage):
                outcome, prompts = self.turn(change_at=2, replies=('2','1','yes','2','2',passage,'yes'))
                self.assertEqual(outcome, expected)
                self.assertNotIn(UPDATED.selected.name, prompts[1])
                self.assertIn(UPDATED.selected.name, prompts[-2])

    def test_movement_uses_full_arrival_preflight(self):
        for when in (0, 1):
            self.assertEqual(self.turn(op='down', change_at=when, replies=('2','2','2'))[0], 'done')
        intermediate = change(ARRIVAL, -1, name='Provisional page')
        self.assertEqual(self.turn(op='down', change_at=0, pending=intermediate,
                                   replies=('2',))[0], 'error')

    def test_browser_navigation_signal_survives_same_document_identity_and_text(self):
        button = Item((35,), 'Button', 'Back', (0, 30, 25, 39), True, False, frozenset({'Invoke'}))
        arrival = replace(ARRIVAL, items=(button, *ARRIVAL.items))
        updated = replace(UPDATED, items=(replace(button, enabled=True), *UPDATED.items))
        self.assertEqual(arrival.body, updated.body)
        self.assertEqual(self.turn(arrival=arrival, updated=updated, replies=('2',))[0], 'error')

    def test_veto_and_disagreement_never_redirect(self):
        # A conflicting first choice can itself get a second opinion.
        # Even two votes for that new location cannot redirect the plan.
        for replies in (('2','0'), ('2','3','3'), ('2','2','0'), ('2','2','1')):
            with self.subTest(replies=replies):
                self.assertEqual(self.turn(replies=replies)[0], 'error')
        self.assertEqual(self.turn(replies=('2','2'), veto=True)[0], 'error')

    def test_drift_during_either_vote_or_final_binding(self):
        for when in (2, 3, 5):
            with self.subTest(when=when):
                replies = ('2','2','2','1','yes')[:when]
                self.assertEqual(self.turn(drift_at=when, replies=replies)[0], 'error')

    def test_missing_original_receipt_blocks_rebinding(self):
        for invalid in (UPDATED, change(ARRIVAL, 0, name='Replacement'),
                        change(ARRIVAL, 3, uid=ORIGIN.documents[0].uid),
                        change(ARRIVAL, 3, complete_name=False), replace(ARRIVAL, title='Loading'),
                        replace(ARRIVAL, items=ARRIVAL.tabs)):
            with self.subTest(original=invalid):
                self.assertEqual(self.turn(arrival=invalid, replies=('2',))[0], 'error')

    def test_same_id_cannot_hide_navigation_or_reflow(self):
        for invalid in (
                replace(UPDATED, private=True), replace(UPDATED, incomplete=True),
                replace(UPDATED, title='Different host'), change(UPDATED, 0, name='Unrelated'),
                change(UPDATED, 2, name=UPDATED.selected.name), change(UPDATED, 1, uid=(221,)),
                change(UPDATED, 3, name='Unrelated'), change(UPDATED, 3, uid=(531,)),
                change(UPDATED, 3, view=52.), change(UPDATED, -1, name='New text'),
                change(UPDATED, -1, enabled=False), change(UPDATED, -1, visible=True),
                change(UPDATED, -1, uid=NOTICE.uid), change(UPDATED, -1, complete_name=False),
                replace(UPDATED, items=(*UPDATED.items, replace(NOTICE, uid=(123,))))):
            with self.subTest(updated=invalid):
                self.assertEqual(self.turn(updated=invalid, replies=('2',))[0], 'error')

    def test_revised_speech_and_revocation(self):
        s = Session(WIN, None, lambda: self.fail('No inference after revocation'))
        bound = Speech(1, WORDS, True)
        s.scene = UPDATED
        target = ORIGIN.tabs[1]
        s._remember(ORIGIN, ORDERS[0], Result(ARRIVAL), Action('tab', target), bound)
        for speech, current, error in ((replace(bound, revision=2), True, Changed),
                                       (bound, False, InterruptedError)):
            with self.subTest(current=current), self.assertRaises(error):
                s._visit_strip((ORIGIN, target, speech), UPDATED, ORDERS, [ORDERS[0]], speech,
                               False, lambda: current, Memory())

    def test_one_more_change_at_dispatch_never_sends(self):
        for action in (Action('down', UPDATED.scrollable, 'arrival-check'),
                       Action('reveal', OTHER, after_visit=True)):
            for frame in (rename(UPDATED, 'Other date'), change(UPDATED, -2, name='Unexpected')):
                access = Mock()
                access.snapshot.return_value = frame
                with patch.object(Window, 'valid', return_value=True), self.assertRaises(Changed):
                    execute(access, UPDATED, action, lambda: True, lambda: True)
                access.snapshot.assert_called_once_with(WIN)
                access.pattern.assert_not_called()


if __name__ == '__main__':
    unittest.main()
