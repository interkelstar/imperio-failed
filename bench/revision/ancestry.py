"""Verify evidence against an inert provider. No UI, model, input or desktop access."""
from dataclasses import replace
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).parent))
from navigation import row
from desk_access import Access, Changed, PROPS, Refused, Window


def element(key, role, parent=None, **layout):
    node = row(key, role, **layout)
    node.parent = parent
    node.CurrentIsPassword = False
    node.BuildUpdatedCache = Mock(return_value=node)
    return node


class Ancestry(unittest.TestCase):
    def setUp(self):
        self.window = Window(3, 5, 'chrome.exe', 'Chrome_WidgetWin_1')
        self.valid = self.enterContext(patch.object(Window, 'valid', return_value=True))
        self.enterContext(patch('desk_access.win32gui.GetWindowText', return_value='Page'))
        self.access = Access.__new__(Access)
        self.access.cache = self.access.filter = self.access.password = object()
        self.access.edit = self.access.edit_structure = self.access.browser_edits = object()
        self.access.refs = {}
        api = self.access.api = Mock()
        self.walk = api.RawViewWalker.GetParentElementBuildCache
        self.walk.side_effect = lambda node, meta: node.parent
        api.CompareElements.side_effect = lambda x, y: x is y
        api.CreateCacheRequest.return_value.AddProperty.side_effect = self.meta
        self.root = api.ElementFromHandle.return_value
        self.root.CurrentIsPassword = False
        self.root.FindFirst.return_value = None
        self.page = element(3, 'Document', self.root, top=40, width=900, height=800)
        self.section = element(4, 'Group', self.page, top=45)
        self.text = element(5, 'Text', self.section, top=60)
        self.rows = [self.page, self.section, self.text]

    def meta(self, prop):
        self.assertIn(prop, [PROPS[key] for key in ('ControlType', 'IsPassword', 'RuntimeId')])

    def snapshot(self):
        self.root.FindAllBuildCache.side_effect = lambda scope, condition, request: (
            SimpleNamespace(Length=0) if condition is self.access.edit else
            SimpleNamespace(Length=len(self.rows), GetElement=self.rows.__getitem__))
        self.scene = self.access.snapshot(self.window)
        self.item = next(i for i in self.scene.body if i.uid == (5,) and i.box[1] == 60)

    def verify(self):
        self.access.require_document(self.scene, self.item)

    def test_no_pattern_still_verifies(self):
        for offscreen in (True, False):
            self.text.CachedIsOffscreen = offscreen
            self.snapshot()
            self.assertFalse(self.item.ops)
            self.verify()
        self.assertEqual(self.walk.call_count, 4)
        self.assertEqual(self.text.BuildUpdatedCache.call_count, 2)
        self.assertEqual(self.page.BuildUpdatedCache.call_count, 2)

    def test_offscreen_sibling_and_nested_document(self):
        self.text.CachedIsOffscreen = True
        for role in ('Window', 'Edit', 'Document'):
            with self.subTest(role=role):
                self.text.parent = element(9, role, self.section)
                self.snapshot()
                with self.assertRaises(Changed):
                    self.verify()
        self.text.BuildUpdatedCache.assert_not_called()

    def test_password_ancestor_checked_without_requesting_names(self):
        self.snapshot()
        self.section.CachedIsPassword = True
        with self.assertRaisesRegex(Refused, 'Защищённое'):
            self.verify()
        self.text.BuildUpdatedCache.assert_not_called()

    def test_same_id_other_object_or_other_id_same_claim(self):
        self.snapshot()
        self.section.parent = element(3, 'Document')
        with self.assertRaises(Changed):
            self.verify()
        self.access.api.CompareElements.side_effect = lambda x, y: True
        self.section.parent = element(99, 'Document')
        with self.assertRaises(Changed):
            self.verify()

    def test_duplicate_ids_including_skipped_rows(self):
        for key in (3, 5):
            for role in ('Text', 'Separator'):
                for first in (True, False):
                    with self.subTest(key=key, role=role, first=first):
                        clone = element(key, role, self.section, top=100)
                        self.rows = [self.page, self.section, self.text]
                        self.rows.insert(0 if first else 3, clone)
                        self.snapshot()
                        self.assertNotIn((key,), self.access.refs)
                        with self.assertRaises(Changed):
                            self.verify()

    def test_lost_focus_changed_passage_or_document(self):
        self.snapshot()
        for node in (self.page, self.text):
            old = node.CachedName
            node.CachedName = 'Updated'
            with self.assertRaises(Changed):
                self.verify()
            node.CachedName = old
        self.valid.side_effect = [True, False]
        with self.assertRaises(Changed):
            self.verify()

    def test_missing_or_unbounded_chain_and_fault(self):
        self.snapshot()
        for parent in (None, self.text):
            self.text.parent = parent
            with self.assertRaises(Changed):
                self.verify()
        self.assertLessEqual(self.walk.call_count, 49)
        self.walk.side_effect = OSError('provider details')
        with self.assertRaisesRegex(Refused, 'источник'):
            self.verify()

    def test_cancel_during_walk(self):
        self.snapshot()
        self.access.cancelled = lambda: self.walk.called
        with self.assertRaises(InterruptedError):
            self.verify()
        self.assertEqual(self.walk.call_count, 1)

    def test_incomplete_or_private_scene(self):
        self.snapshot()
        for flag in ('incomplete', 'private'):
            self.access._latest = replace(self.scene, **{flag: True})
            with self.assertRaises(Changed):
                self.access.require_document(self.access._latest, self.item)
        self.walk.assert_not_called()

    def test_only_latest_full_snapshot_can_bind_a_reference(self):
        self.snapshot()
        for navigation in (True, False):
            self.access.snapshot(self.window, navigation=navigation)
            with self.assertRaises(Changed):
                self.verify()
        self.walk.assert_not_called()

    def test_native_scope_cannot_reuse_a_browser_snapshot(self):
        self.snapshot()
        scene = replace(self.scene, window=replace(self.window, app='unfamiliar.exe'))
        with self.assertRaises(Changed):
            self.access.require_document(scene, self.item)
        self.walk.assert_not_called()


if __name__ == '__main__':
    unittest.main()
