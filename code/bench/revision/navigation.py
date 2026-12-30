"""Verify the navigation-only view of a fresh provider cache without accessing Windows."""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from desk_access import Access, Window, U, PROPS, Refused
from desk_actions import Action, relevant


def row(key, role, top=0, left=0, height=28, width=100, **values):
    props = {PROPS['RuntimeId']: (key,), **{PROPS[n]:v for n,v in values.items()}}
    return SimpleNamespace(
        CachedName='Name '+str(key), CachedIsPassword=False,
        CachedControlType=getattr(U,'UIA_'+role+'ControlTypeId'),
        CachedIsEnabled=True, CachedIsOffscreen=False, GetCachedPropertyValue=props.get,
        CachedBoundingRectangle=SimpleNamespace(top=top, left=left, right=left+width, bottom=top+height))


class Navigation(unittest.TestCase):
    def setUp(self):
        self.rows = [
            row(1, 'TabItem', IsSelectionItemPatternAvailable=True, SelectionItemIsSelected=True),
            row(2, 'TabItem', left=120, IsSelectionItemPatternAvailable=True),
            row(3, 'Document', top=40, height=600, width=900, IsScrollPatternAvailable=True,
                ScrollVerticallyScrollable=True, ScrollVerticalScrollPercent=25., ScrollVerticalViewSize=6.),
            row(4, 'Text', top=60),
            row(5, 'Pane', top=40, height=350, width=120, IsScrollPatternAvailable=True,
                ScrollVerticallyScrollable=True, ScrollVerticalScrollPercent=21., ScrollVerticalViewSize=12.),
            row(6, 'Button', IsInvokePatternAvailable=True)]
        self.win = Window(3, 5, 'chrome.exe', 'Chrome_WidgetWin_1')
        self.enterContext(patch.object(Window, 'valid', return_value=True))
        self.enterContext(patch('desk_access.win32gui.GetWindowText', return_value='Window'))
        self.access = Access.__new__(Access)
        self.access.refs = {}
        self.access.cache = self.access.filter = self.access.password = object()
        self.access.edit = self.access.edit_structure = self.access.browser_edits = object()
        self.access.api = Mock()
        root = self.access.api.ElementFromHandle.return_value
        root.CurrentIsPassword = False
        root.FindFirst.return_value = None
        root.FindAllBuildCache.side_effect = lambda scope, condition, request: (
            SimpleNamespace(Length=0) if condition is self.access.edit else
            SimpleNamespace(Length=len(self.rows), GetElement=self.rows.__getitem__))

    def test_equivalent_authority(self):
        full = self.access.snapshot(self.win)
        nav = self.access.snapshot(self.win, navigation=True)
        for prop in ('surface','scrollable','tabs','documents','selected','private','incomplete'):
            self.assertEqual(getattr(nav,prop), getattr(full,prop))
        self.assertEqual(len(nav.items), 4)
        self.assertEqual(len(full.items), 6)
        for action in (Action('tab', full.tabs[1]), Action('up', full.scrollable)):
            self.assertEqual(relevant(full, action), relevant(nav, action))

    def test_skipped_sibling_cannot_hide_a_duplicate(self):
        for offset in (0, 5):
            self.rows[offset] = row(2, 'Text')
            self.access.snapshot(self.win, navigation=True)
            self.assertNotIn((2,), self.access.refs)

    def test_password_in_skipped_text_aborts(self):
        self.rows[3].CachedIsPassword = True
        with self.assertRaises(Refused):
            self.access.snapshot(self.win, navigation=True)

    def test_malformed_native_title_never_reaches_a_scene(self):
        for title in ('Test\x00ing', '\ud800'):
            with patch('desk_access.win32gui.GetWindowText', return_value=title):
                for navigation in (True, False):
                    with self.assertRaises(Refused):
                        self.access.snapshot(self.win,navigation=navigation)


if __name__ == '__main__':
    unittest.main()
