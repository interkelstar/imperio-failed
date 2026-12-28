"""Scope a page result to the newly selected source, excluding browser decoration."""
from dataclasses import replace
import unittest

from desk_access import Changed, Item, Scene, Window
from desk_actions import Action, Order, Result, relevant
from desk_session import Session


def scene():
    browser = Window(3, 5, 'chrome.exe', 'Chrome_WidgetWin_1')
    def item(num, role, name='', x=0, y=0, selected=False):
        box = (0, 40, 1000, 800) if role == 'Document' else (x, y, x+80, y+20)
        return Item((num,), role, name, box, True, True, frozenset({'SelectionItem'}), selected)
    return Scene(browser, 'Source', (
        item(1,'Button','Toolbar'),
        item(2,'TabItem','North',100,0,True),
        item(3,'TabItem','South',200),
        item(4,'Document','North'),
        item(5,'Text','Current evidence',100,50)), 0.)


def change(before, index, **kwargs):
    rows = list(before.items)
    rows[index] = replace(rows[index], **kwargs)
    return replace(before, items=tuple(rows))


class Documents(unittest.TestCase):
    def setUp(self):
        self.home = scene()
        self.stale = change(change(self.home,1,selected=False),2,selected=True)
        self.ready = change(self.stale,3,uid=(6,),name='South')
        self.session = Session(self.home.window, None, None)
        self.session.memory.remember(self.home, Order('next'), Result(self.stale),
                                     Action('tab', self.stale.selected))

    def test_require_document_after_tab_change(self):
        with self.assertRaises(InterruptedError):
            self.session._document(self.stale, lambda:True, wait=False)
        self.session.scene = self.ready
        self.session.wake.set()
        self.assertIs(self.session._document(self.stale, lambda:True, wait=True), self.ready)

    def test_external_tab_change_before_first_operation_is_not_followed(self):
        s = Session(self.home.window, None, None)
        s._begin_scope(self.home)
        s._scope(self.home)
        for fresh in (self.stale, self.ready, change(self.home,3,uid=(555,))):
            with self.assertRaises(Changed):
                s._scope(fresh)

    def test_follow_up_must_start_on_the_last_verified_page(self):
        s = Session(self.home.window,None,None)
        s._remember(self.home, Order('next'), Result(self.ready), Action('tab', self.ready.selected))
        for start in self.ready, self.home, change(self.ready,3,uid=(777,)):
            current = Session(start.window,None,None,memory=s.memory)
            current._begin_scope(start)
            current._scope(start)
            if start == self.ready:
                self.assertEqual(current.memory.tabs,(self.home.selected.uid,))
                self.assertEqual(current.memory.last,'next')
            else:
                self.assertFalse(current.memory.tabs)
                self.assertFalse(current.memory.last)

    def test_unverified_document_cannot_carry_history_into_a_new_gesture(self):
        # A late load and a further redirect share the same tab. No document
        # identity was available to distinguish them on the previous gesture.
        self.assertIsNone(self.session.memory.page[1])
        for start in (self.stale,self.ready,change(self.ready,3,uid=(777,))):
            s = Session(start.window,None,None,memory=self.session.memory)
            s._begin_scope(start)
            self.assertFalse(s.memory.tabs or s.memory.last or s.memory.previous)
            if start == self.stale:
                with self.assertRaises(InterruptedError):
                    s._document(start, lambda:True, wait=False)
            else:
                self.assertEqual(s.anchor,(start.window,start.selected.uid,start.documents[0].uid))

    def test_user_changed_tab_while_waiting(self):
        self.session.scene = self.home
        self.session.wake.set()
        with self.assertRaises(Changed):
            self.session._document(self.stale, lambda:True, wait=True)

    def test_scroll_retains_document_identity_despite_dynamic_heading(self):
        starting = change(self.ready, 3, scroll=5.8, view=12., ops=frozenset({'Scroll'}))
        action = Action('up', starting.documents[0])
        key = relevant(starting, action)
        retitled = change(change(starting, 3, name='Updated'), 2, name='Updated')
        self.assertEqual(key, relevant(retitled, action))
        for other in (change(starting, 3, uid=(8,)), change(starting, 3, scroll=6.),
                      change(starting, 3, view=7.), change(starting, 2, uid=(10,)),
                      change(starting, 3, visible=False)):
            self.assertNotEqual(key, relevant(other, action))

    def test_scope_and_ordering(self):
        for op in ('reveal','inspect'):
            action = Action(op, self.ready.items[4])
            expected = relevant(self.ready, action)
            self.assertEqual(expected, relevant(change(self.ready,0,name='Updated indicator'), action))
            self.assertNotEqual(expected, relevant(change(self.ready,4,name='New evidence'), action))
            self.assertNotEqual(expected, relevant(self.stale, action))
            self.assertNotEqual(expected, relevant(self.home, action))


if __name__ == '__main__':
    unittest.main()
