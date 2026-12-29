"""Inert duplicate-caption controls. No native calls or model loads."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).parent))
from threats import WIN, page
from desk_access import Changed, Item, Refused, Window
from desk_actions import Action, Order, execute, consistent_document
from desk_ground import Memory
from desk_session import Proposal, Session, Speech
from desk_view import ViewWatch, shared_view

START = page(0)
TEXT = Item((22,), 'Text','Delivery on Thursday',(60,80,265,105),True,True,frozenset())
DOC = START.documents[0]
FIRST, OTHER, THIRD = START.tabs
SECOND = replace(OTHER,name=FIRST.name)
SAME = replace(START,items=(FIRST, SECOND, THIRD, DOC, TEXT))
READ = Action('inspect',TEXT,'visible-only',visible_source=TEXT)
REQUEST = Speech(1,'Когда доставка?',True)
PLAN = Proposal(REQUEST,(Order('read'),))


def change(row,**attrs):
    return replace(SAME,items=tuple(replace(i,**attrs) if i == row else i for i in SAME.items))


class Inert:
    def __init__(self):
        self._active = Mock()
        self.api = Mock()
        self.api.CompareElements.side_effect = lambda a,b: a is b
        self.refs = {i.uid:Mock(CurrentIsPassword=False) for i in SAME.items}
        self.view_watch = ViewWatch(self,shared_view(SAME))
        self._latest = SAME
        self.revalidate = Mock()
        self.require_document = Mock()
        self.pattern = Mock()
        self.api.ElementFromPoint.side_effect = lambda pt: self.refs[
            FIRST.uid if pt.y < 40 else TEXT.uid]

    def snapshot(self, window, navigation=False):
        if not navigation:
            self.view_watch.observe(self._latest, self)
        return self._latest


class InitialView(unittest.TestCase):
    def setUp(self):
        for name, options in [
            ('desk_view.matches', dict(return_value=True)),
            ('desk_view.win32gui.WindowFromPoint', dict(return_value=WIN.hwnd)),
            ('desk_access.Window.valid', dict(return_value=True))]:
            self.enterContext(patch(name,**options))
        self.a = Inert()

    def run_action(self, action=READ, valid=lambda:True):
        return execute(self.a,SAME,action,valid,lambda:True,
                       attempting=lambda:self.fail('Unexpected native attempt'))

    def test_only_visible_inspection_and_no_implicit_authority(self):
        self.assertIsNotNone(shared_view(SAME))
        self.assertFalse(consistent_document(SAME))
        self.assertIsNone(Memory().document(SAME))
        for action in (Action('inspect',TEXT,'visible-only'), Action('reveal',TEXT),
                       replace(READ,op='reveal'), replace(READ,after_visit=True),
                       replace(READ,op='bottom',item=DOC), replace(READ,op='new',item=None),
                       replace(READ,op='switch'), replace(READ,visible_source=SECOND)):
            with self.assertRaises(Changed):
                self.run_action(action)
        self.assertFalse(self.a.pattern.called)
        self.assertEqual(self.run_action().detail,TEXT.name)
        self.assertEqual(self.a.api.ElementFromPoint.call_count,2)

    def test_ambiguous_documents_and_incomplete_catalogue(self):
        for scene in (START, change(SECOND,name=FIRST.name+' — old'),
                      change(THIRD,complete_name=False), change(TEXT,complete_name=False),
                      change(FIRST,selected=False), change(DOC,visible=False),
                      replace(SAME,title='Wrong'), replace(SAME,incomplete=True),
                      replace(SAME,private=True), replace(SAME,duplicates={TEXT.uid}),
                      replace(SAME,items=(*SAME.items,replace(DOC,uid=(52,),visible=False)))):
            self.assertIsNone(shared_view(scene))

    def test_view_cannot_return_after_a_change(self):
        for scene in (change(TEXT,name='Other'), change(TEXT,visible=False),
                      change(THIRD,name='Other'), change(DOC,uid=(333,)),
                      change(TEXT,box=(0,0,20,20)), change(FIRST,selected=False)):
            self.a = Inert()
            self.a.view_watch.observe(scene, self.a)
            self.a.view_watch.observe(SAME, self.a)
            with self.assertRaises(Changed):
                self.run_action()

    def test_title_boundaries_and_original_catalog(self):
        tagged = change(FIRST, name=FIRST.name+' - Status')
        self.assertIsNotNone(shared_view(tagged))
        for scene in (change(FIRST, name=FIRST.name+' tomorrow'),
                      replace(SAME, title=DOC.name+' tomorrow - Browser')):
            self.assertIsNone(shared_view(scene))
        uid = SECOND.uid
        original = self.a.refs[uid]
        self.a.refs[uid] = Mock()
        self.a.snapshot(WIN)
        self.a.refs[uid] = original
        with self.assertRaises(Changed):
            self.run_action()

    def test_rebound_provider_and_occlusion(self):
        for target in (FIRST,SECOND,THIRD,DOC,TEXT):
            self.a = Inert()
            self.a.refs[target.uid] = Mock(CurrentIsPassword=False)
            with self.assertRaises(Changed):
                self.run_action()
        self.a = Inert()
        self.a.api.ElementFromPoint.side_effect = lambda p: self.a.refs[SECOND.uid]
        with self.assertRaises(Changed):
            self.run_action()
        self.a = Inert()
        with patch('desk_view.matches',side_effect=[True,False]):
            with self.assertRaises(Changed):
                self.run_action()
        self.a = Inert()
        self.a.require_document.side_effect = Refused()
        with self.assertRaises(Refused):
            self.run_action()

    def test_fresh_unmodified_speech_only(self):
        s = Session(WIN,None,None)
        s.initial_view = shared_view(SAME)
        s.before_answer = Mock()
        def valid(request=REQUEST, orders=PLAN.orders):
            return bool(s._initial_read(SAME,request,PLAN,orders))
        self.assertFalse(valid())
        s.release()
        self.assertFalse(valid())
        s.flushed.set()
        self.assertTrue(valid())
        self.assertFalse(valid(orders=(Order('read'),Order('next'))))
        for more in ((Order('tab'),), (Order('next'),Order('previous')), (Order('down'),)):
            plan = replace(PLAN, orders=PLAN.orders+more)
            self.assertFalse(s._initial_read(SAME,REQUEST,plan,plan.orders))
        for attr in ('quoted','lost_guard','revised','alternate'):
            self.assertFalse(valid(replace(REQUEST,**{attr:True})))
        s.count = 1
        self.assertFalse(valid())

    def test_no_memory_receipt(self):
        s = Session(WIN,None,None)
        s._remember(SAME,Order('read'),self.run_action(),READ,REQUEST)
        self.assertEqual(s.memory,Memory())
        self.assertEqual(s.anchor,(WIN,FIRST.uid,DOC.uid))
        self.assertEqual(s.visible_source,TEXT)
        s.discard()
        self.assertIsNone(s.visible_source)

    def test_retire_original_providers_before_leaving_apartment(self):
        s = Session(WIN, None, None)
        called = []
        def verify():
            called.append(True)
            self.assertFalse(self.a.view_watch.original)
        with patch('desk_session.comtypes.CoInitializeEx'), \
                patch('desk_session.comtypes.CoUninitialize', side_effect=verify), \
                patch('desk_session.Access', return_value=self.a), \
                patch.object(s, '_apartment', side_effect=InterruptedError):
            s._observe()
        self.assertEqual(called, [True])

    def test_reread_before_following_selection(self):
        def issued():
            self.a._latest = change(TEXT,name='New')
        with self.assertRaises(Changed):
            execute(self.a,SAME,Action('tab',THIRD,visible_source=TEXT),
                    lambda:True,lambda:True,issued=issued,
                    attempting=lambda:self.fail('Unexpected selection'))
        self.assertFalse(self.a.pattern.return_value.Select.called)


if __name__ == '__main__':
    unittest.main()
