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
