"""Control planning and disclosure ownership. Inert providers and synthetic receipts."""
from dataclasses import replace
from pathlib import Path
import sys
from threading import Event
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0,str(Path(__file__).parent))
from expand_checks import Branch, WIN, ROOT, ENTRY, OTHER
from desk_access import Changed, Refused, Window
from desk_actions import Action, Order, Result, execute, require_evidence
from desk_ground import Memory, ground
from desk_intent import context_for, plan
from desk_review import ReviewWatch
from desk_session import Proposal, Session, Speech


class Outline(unittest.TestCase):
    def test_planner_receives_affordances_without_labels(self):
        for state, command in ((False,'expand'),(True,'collapse')):
            view = Branch(state).scene
            context = context_for(view)
            self.assertEqual(context,'outline')
            engine = Mock()
            engine.ask.return_value = '["'+command+'"]'
            orders = plan(engine,'Synthetic',context=context)
            self.assertEqual(orders,(Order(command),))
            self.assertNotIn(ROOT.name,engine.ask.call_args.args[0])
            with patch('desk_ground.resolve',return_value=view.by_id(ROOT.uid)):
                a = ground(engine,None,lambda:True,'Synthetic',orders[0],view,Memory())
                self.assertTrue(a.review)
                self.assertEqual((a.op,a.item.uid),(command,ROOT.uid))
                with self.assertRaises(Refused):
                    ground(engine,None,lambda:True,'Synthetic',Order('expand' if state else 'collapse'),
                           view,Memory())

    def test_no_window_fallback_on_partial_outline_plan(self):
        engine=Mock()
        engine.ask.return_value='["expand","other"]'
        self.assertEqual(plan(engine,'Synthetic',context='outline'),(Order('wait'),))
        engine.ask.assert_called_once()

    def test_new_target_keeps_its_live_parent(self):
        branch=Branch(True)
        frame=branch.scene
        parent=frame.by_id(ROOT.uid)
        action=Action('choose',ENTRY,parent=parent)
        watch=ReviewWatch(branch,frame,frame,action,Event())
        watch.verify(branch,frame)
        branch.entry.parent=branch.other
        with self.assertRaises(Changed):
            watch.verify(branch,frame)
        watch.observe(branch,frame)
        self.assertTrue(watch.revoked.is_set())
        branch.entry.parent=branch.branch
        with self.assertRaises(Changed):
            watch.verify(branch,frame)
        with patch.object(Window,'valid',return_value=True), self.assertRaises(Changed):
            execute(branch,frame,action,lambda:True,lambda:True,approved=True)

    def test_native_fact_cannot_expose_an_offscreen_control(self):
        branch=Branch(True)
        for row in (ENTRY, replace(ENTRY,role='Text', visible=False),
                    replace(ENTRY,role='CheckBox',ops=frozenset({'Toggle','ScrollItem'}))):
            frame=replace(branch.scene,items=(row,))
            with self.assertRaises(Refused):
                require_evidence(frame,row)

    def test_leaf_cannot_release_an_unbound_tail(self):
        for ops in (('expand','check','check'),('expand','expand','select','check'),
                    ('expand','press'),('expand','switch')):
            branch=Branch()
            s=Session(WIN,None,lambda:(None,None))
            s.scene=branch.scene
            s.speech=Speech(1,'Synthetic',True)
            s.draft=Proposal(s.speech,tuple(map(Order,ops)))
            s.release()
            s.flushed.set()
            with patch('desk_session.sequence',side_effect=lambda e,w,c,*a:c), \
                    patch('desk_session.corroborate',return_value=True), \
                    patch.object(s,'_apply') as send:
                s._decide()
            self.assertEqual(s.outcome,'error')
            send.assert_not_called()

    def test_next_step_must_come_from_disclosed_subtree(self):
        for target in (ENTRY,OTHER):
            branch=Branch()
            s=Session(WIN,None,lambda:(None,None))
            s.scene=branch.scene
            s.speech=Speech(1,'Synthetic',True)
            s.draft=Proposal(s.speech,(Order('expand'),Order('select')))
            s.release()
            s.flushed.set()
            seen=[]
            def send(action,before,current):
                self.assertTrue(current())
                seen.append(action)
                if action.op=='expand':
                    branch.change(True)
                    s.scene=branch.scene
                    return Result(branch.scene,disclosed=(ENTRY.uid,))
                return Result(branch.scene)
            with patch('desk_session.ground',side_effect=[Action('expand',ROOT),Action('choose',target)]), \
                    patch('desk_session.corroborate',return_value=True), \
                    patch.object(s,'_apply',side_effect=send):
                s._decide()
            self.assertEqual([a.op for a in seen],['expand','choose'] if target==ENTRY else ['expand'])
            if target == ENTRY:
                self.assertEqual(seen[-1].parent,replace(ROOT,expanded=1))
                self.assertEqual(s.outcome,'done')
            else:
                self.assertEqual(s.outcome,'error')


if __name__=='__main__':
    unittest.main()
