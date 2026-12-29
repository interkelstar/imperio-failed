"""Inert tab identity and stale-work tests with no model or browser."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

from desk_access import Refused, Item, Scene, Window
from desk_actions import Order
from desk_ground import Memory, bind_tabs
from desk_session import Proposal, Session, Speech

sys.path.insert(0,str(Path(__file__).parent))
from retitle import ORIGIN, UPDATED, change

WIN = Window(42, 14, 'chrome.exe', 'Chrome_WidgetWin_1')
TABS = tuple(Item((i,), 'TabItem', name, (90*i, 1, 90*i+85, 32),
                  True, True, frozenset({'SelectionItem'}), selected=i == 0)
             for i, name in enumerate(('Home', 'North', 'South')))
INITIAL = Scene(WIN, 'Home', TABS, 0.)
ARRIVED = replace(INITIAL, title='South', items=tuple(
    replace(t, selected=t == TABS[2]) for t in TABS))
STEPS = (Order('tab'), Order('bottom'), Order('tab'))


class OrderTests(unittest.TestCase):
    def stage(self, response='[3,2]', current=lambda: True, scene=INITIAL, steps=STEPS):
        engine = Mock()
        engine.ask.return_value = response
        return bind_tabs(engine, current, 'Compare two topics', steps, scene, Memory())

    def test_one_target_per_step_and_exact_identity(self):
        plan = self.stage()
        self.assertEqual(plan.target(INITIAL, 0), TABS[2])
        self.assertEqual(plan.target(ARRIVED, 2), ARRIVED.items[1])
        with self.assertRaises(Refused):
            plan.target(ARRIVED, 1)
        with self.assertRaises(Refused):
            self.stage('[3,0]').target(ARRIVED, 2)

    def test_trust_boundary(self):
        for response in ['["1",2]', '[0,4]', '[true,1]', '[1]', '[1,2,3]', '{}', '[-1,1]']:
            with self.subTest(response=response), self.assertRaises(Refused):
                self.stage(response)
        self.assertIsNone(self.stage(steps=STEPS[:2]))
        self.assertIsNone(self.stage(steps=(*STEPS, Order('switch'))))
        with self.assertRaises(InterruptedError):
            self.stage(current=lambda: False)
        flag = [True]
        plan = self.stage(current=lambda: flag[0])
        flag[0] = False
        with self.assertRaises(InterruptedError):
            plan.target(INITIAL, 0)

    def test_mismatch_discards_remaining_choices(self):
        def modify(**fields):
            return replace(ARRIVED, items=(ARRIVED.items[0], replace(ARRIVED.items[1], **fields),
                                           ARRIVED.items[2]))
        for source in [INITIAL, modify(uid=(9,)), modify(name='East'),
                       modify(name='South'), modify(visible=False), modify(enabled=False),
                       modify(complete_name=False), replace(ARRIVED, private=True),
                       replace(ARRIVED, incomplete=True), replace(ARRIVED, window=replace(WIN, pid=15))]:
            with self.subTest(source=source), self.assertRaises(Refused):
                self.stage().target(source, 2)

    def test_partial_assignment_is_known_before_first_visit(self):
        for reply in ('[3,0]', '[0,3]', '[0,0]'):
            with self.subTest(reply=reply), self.assertRaises(Refused):
                self.stage(reply).target(INITIAL, 0)

    def paired(self, other, *, stop=False, steps=('tab','tab')):
        engine = Mock()
        s = Session(WIN, None, lambda: (engine, None))
        s.scene = INITIAL
        s._publish('One acoustic reading', True, 0, refinement='Second acoustic reading')
        self.assertTrue(s.speech.alternate)
        s.draft = Proposal(s.speech, tuple(map(Order,steps)))
        s.release()
        s.flushed.set()
        calls = []
        def answer(prompt, *args, **kwargs):
            self.assertTrue(kwargs['current']())
            calls.append(prompt)
            if 'Bind the SelectTab' in prompt:
                if s.speech.alternate in prompt:
                    if stop:
                        s.cancel()
                    return '[3,2]' if other=='repair' else other
                return '[3,2]'
            if 'Available tools:' in prompt:
                self.assertIn(s.speech.alternate,prompt)
                if other=='one':
                    return '["SelectTab"]'
                if len(steps)>2 and other!='omit':
                    return '["SelectTab","SelectTab","Find","Read"]'
                return '["SelectTab","SelectTab"]'
            raise AssertionError('Unexpected model request')
        engine.ask.side_effect = answer
        def distinguish(engine, words, commands, current):
            if words==s.speech.alternate and other=='repair':
                return commands[1:]
            return commands
        with patch('desk_session.sequence',side_effect=distinguish), \
                patch.object(s,'_apply',side_effect=Refused('boundary')) as submit:
            s._decide()
        return [v.args[0].item.uid for v in submit.call_args_list],calls

    def test_second_reading_disputes_later_target_or_count(self):
        for other in ('[3,0]','[3,1]','[2,3]','one','repair'):
            with self.subTest(other=other):
                self.assertEqual(self.paired(other)[0],[])

    def test_second_reading_confirms_entire_order_before_first_visit(self):
        sends,calls = self.paired('[3,2]')
        self.assertEqual(sends, [TABS[2].uid])
        self.assertEqual(sum('Bind the SelectTab' in c for c in calls),2)

    def test_retraction_during_second_binding(self):
        self.assertEqual(self.paired('[3,2]',stop=True)[0],[])

    def test_joint_display_never_changes_the_required_spoken_sequence(self):
        steps = ('tab','tab','find','read')
        self.assertEqual(self.paired('[3,2]',steps=steps)[0],[TABS[2].uid])
        self.assertEqual(self.paired('omit',steps=steps)[0],[])

    def refresh(self, *, frame=UPDATED, received=UPDATED, votes=('[2,3]','[2,3]'),
                latest=None, after=None, fresh=lambda: True, **changes):
        steps = (Order('tab'),)*2
        original = self.stage('[2,3]', scene=ORIGIN, steps=steps)
        s = Session(ORIGIN.window, None, None)
        s.anchor = UPDATED.window,UPDATED.selected.uid,UPDATED.documents[0].uid
        s.scene = frame if latest is None else latest
        requests = []
        engine = Mock()
        def reply(prompt, *args, **kwargs):
            requests.append(prompt)
            if after is not None:
                s.scene = after
            return votes[len(requests)-1]
        engine.ask.side_effect = reply
        speech = replace(Speech(4,'Original',True,alternate='Other'),**changes)
        plan,catalog = s._refresh_ordered_tabs(
            engine,original,ORIGIN,received,frame,steps,1,speech,Memory(),fresh)
        self.assertEqual(plan.moves,original.moves)
        self.assertEqual(catalog.selected,ORIGIN.selected)
        self.assertEqual(plan.target(frame,1),frame.tabs[2])
        self.assertEqual(len(requests),2)
        for request in requests:
            self.assertIn(ORIGIN.selected.name+' (active)',request)
            self.assertIn(UPDATED.selected.name,request)

    def test_arrival_rebinds_every_destination_from_original_position(self):
        self.refresh()
        for votes in (('[2,3]','[2,1]'),('[2,1]',),('[1,3]',),('[2,0]',)):
            with self.subTest(votes=votes), self.assertRaises(Refused):
                self.refresh(votes=votes)

    def test_arrival_cannot_hide_a_neighbour_change_or_a_second_edit(self):
        for frame in (change(UPDATED,0,name='Another'),change(UPDATED,2,uid=(77,)),
                      change(UPDATED,3,uid=(76,)),change(UPDATED,1,name='Orphan'),
                      replace(UPDATED,duplicates=frozenset({UPDATED.tabs[2].uid})),
                      replace(UPDATED,private=True)):
            with self.assertRaises(Refused):
                self.refresh(received=frame,frame=frame)
        for args in (dict(received=None),dict(after=change(UPDATED,-1,name='Replaced')),
                     dict(latest=change(UPDATED,2,name='Other')),dict(quoted=True),
                     dict(sealed=False),dict(words='Погоди')):
            with self.assertRaises(Refused):
                self.refresh(**args)
        with self.assertRaises(InterruptedError):
            self.refresh(fresh=lambda:False)


if __name__ == '__main__':
    unittest.main()
