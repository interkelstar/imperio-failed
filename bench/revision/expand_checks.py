"""In-memory checks for the reviewed inline disclosure dispatcher. No live UIA."""
from dataclasses import replace
import importlib.util
from pathlib import Path
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from desk_access import Changed, FocusLost, Item, Refused, Scene, Window, U
from desk_actions import Action, execute
import desk_expand as expand
from desk_review import ReviewWatch


WIN = Window(34, 15, 'inert.exe', 'Fixture')


def row(key, label, y, state):
    return Item((key,), 'TreeItem', label, (20, y, 100, y + 22), True, True,
                frozenset(('SelectionItem', 'ExpandCollapse')), expanded=state)


ROOT = row(10, 'Chapter', 50, 0)
ENTRY = row(11, 'First line', 80, 3)
OTHER = row(12, 'Index', 20, 3)


class Provider:
    CurrentIsPassword = CachedIsPassword = False
    CurrentHasKeyboardFocus = False
    CurrentIsSelected = False
    selectable = True
    CachedProcessId = CurrentProcessId = WIN.pid
    CachedControlType = U.UIA_TreeItemControlTypeId
    CachedNativeWindowHandle = CurrentNativeWindowHandle = 0

    def __init__(self, uid, parent=None):
        self.key, self.parent = uid, parent
        self.nested = []

    def GetCachedPropertyValue(self, prop):
        return self.key

    def GetRuntimeId(self):
        return self.key

    def GetCurrentPropertyValueEx(self, prop, ignore_default):
        assert ignore_default
        return {U.UIA_HasKeyboardFocusPropertyId: self.CurrentHasKeyboardFocus,
                U.UIA_IsSelectionItemPatternAvailablePropertyId: self.selectable,
                U.UIA_SelectionItemIsSelectedPropertyId: self.CurrentIsSelected}[prop]

    def GetCurrentPattern(self, prop):
        assert prop == U.UIA_SelectionItemPatternId
        return SimpleNamespace(QueryInterface=lambda _: self)

    def FindAllBuildCache(self, *args):
        return SimpleNamespace(Length=len(self.nested), GetElement=self.nested.__getitem__)


class Branch:
    """The cached tree, live pattern, ownership and raw parent are independent."""
    def __init__(self, opened=False):
        self.api = Mock()
        self.api.CompareElements.side_effect = lambda a, b: a is b
        self.api.RawViewWalker.GetParentElementBuildCache.side_effect = lambda p, _: p.parent
        self.structure = Mock()
        self._native_key = (1,)
        self._unsafe_ancestors = set()
        self._native_root = Provider((1,))
        self._native_root.CurrentNativeWindowHandle = WIN.hwnd
        self.branch = Provider(ROOT.uid, self._native_root)
        self.api.GetFocusedElement.return_value = self.branch
        self.entry = Provider(ENTRY.uid, self.branch)
        self.other = Provider(OTHER.uid, self._native_root)
        self.value = Mock()
        self.value.Expand.side_effect = lambda: self.change(True)
        self.value.Collapse.side_effect = lambda: self.change(False)
        self.scene = Scene(WIN, 'Fiction', (), 0.)
        self.change(opened)
        self.reads = 0
        self.on_read = lambda: None
        self.snapshot(WIN)

    def change(self, opened):
        self.value.CurrentExpandCollapseState = int(opened)
        self.branch.nested = [self.entry] if opened else []
        rows = (OTHER, replace(ROOT, expanded=int(opened))) + ((ENTRY,) if opened else ())
        self.scene = replace(self.scene, items=rows)

    def snapshot(self, win):
        self.reads += 1
        self.on_read()
        self.refs = {ROOT.uid: self.branch, OTHER.uid: self.other}
        if self.scene.by_id(ENTRY.uid):
            self.refs[ENTRY.uid] = self.entry
        return self.scene

    def pattern(self, item, kind):
        if item.uid != ROOT.uid or kind != 'ExpandCollapse':
            raise AssertionError('Unexpected operation')
        return self.value

    def revalidate(self, item, provider):
        if self.refs.get(item.uid) is not provider or item != self.scene.by_id(item.uid):
            raise Changed()

    def require_document(self, scene, item):
        if scene is not self.scene:
            raise Changed()
        self.revalidate(item, self.refs[item.uid])


class Disclosure(unittest.TestCase):
    def setUp(self):
        self.focus = self.enterContext(patch.object(Window, 'valid', return_value=True))
        self.api = api = self.enterContext(patch.object(expand, 'user'))
        api.GetAncestor.side_effect = lambda h, _: h
        self.enterContext(patch.object(expand, 'owner', return_value=WIN.pid))
        gui = expand.win32gui
        windows = self.enterContext(patch.object(expand, '_windows'))
        self.popup = windows.GetWindow
        self.popup.return_value = WIN.hwnd
        self.active_popup = windows.GetLastActivePopup
        self.active_popup.return_value = WIN.hwnd
        self.enumerate = self.enterContext(patch.object(gui, 'EnumWindows'))
        self.enabled = self.enterContext(patch.object(gui, 'IsWindowEnabled', return_value=True))
        self.visible = self.enterContext(patch.object(gui, 'IsWindowVisible', return_value=True))
        self.hit = self.enterContext(patch.object(gui, 'WindowFromPoint', return_value=WIN.hwnd))
        self.enterContext(patch.object(gui, 'GetClientRect', return_value=(0, 0, 320, 200)))
        self.enterContext(patch.object(gui, 'ClientToScreen', side_effect=lambda h, xy: xy))
        self.enterContext(patch.object(expand, 'sleep'))
        self.enterContext(patch.object(expand, 'monotonic', side_effect=(i / 10 for i in range(120))))
        self.begin()

    def begin(self, opened=False):
        self.access = Branch(opened)
        self.before = self.access.scene
        self.action = Action('collapse' if opened else 'expand', self.before.by_id(ROOT.uid))
        self.watch = ReviewWatch(self.access, self.before, self.before, self.action, Event())
        self.issued, self.attempted = Mock(), Mock()
        self.params = dict(approved=self.action, review_watch=self.watch, issued=self.issued,
                           attempting=self.attempted)

    def run_request(self, **kw):
        return execute(self.access, self.before, self.action, lambda: True, lambda: True,
                       **(self.params | kw))

    def no_dispatch(self, error=Refused, **kw):
        with self.assertRaises(error):
            self.run_request(**kw)
        self.access.value.Expand.assert_not_called()
        self.access.value.Collapse.assert_not_called()
        self.attempted.assert_not_called()

    def failed_proof(self):
        with self.assertRaises(Refused):
            self.run_request()
        self.access.value.Expand.assert_called_once_with()
        self.access.value.Collapse.assert_not_called()
        self.attempted.assert_called_once_with()

    def test_exact_consent_both_directions_and_no_replay(self):
        for opened in (False, True):
            self.begin(opened)
            result = self.run_request()
            self.assertTrue(result.verified and result.changed)
            self.assertEqual(result.scene.by_id(ROOT.uid).expanded, int(not opened))
            self.assertEqual(result.scene.by_id(ENTRY.uid), None if opened else ENTRY)
            self.assertEqual(result.disclosed, () if opened else (ENTRY.uid,))
            self.issued.assert_called_once_with()
            self.attempted.assert_called_once_with()
            self.access.change(opened)
            with self.assertRaises(Refused):
                self.run_request()
            self.assertEqual(self.access.value.Expand.call_count, int(not opened))
            self.assertEqual(self.access.value.Collapse.call_count, int(opened))

    def test_only_visible_descendants_in_uid_order(self):
        extra, hidden = row(9, 'Next line', 110, 3), row(28, 'Hidden', 145, 3)
        hidden = replace(hidden, visible=False)
        refs = {i.uid: Provider(i.uid, self.access.branch) for i in (extra, hidden)}
        snapshot = self.access.snapshot

        def capture(win):
            scene = snapshot(win)
            if scene.by_id(extra.uid):
                self.access.refs.update(refs)
            return scene

        def change():
            self.access.change(True)
            self.access.branch.nested.extend(refs.values())
            view = self.access.scene
            self.access.scene = replace(view, items=view.items+(extra, hidden))

        self.access.snapshot = capture
        self.access.value.Expand.side_effect = change
        self.assertEqual(self.run_request().disclosed, (extra.uid, ENTRY.uid))

    def test_no_boolean_or_reused_review(self):
        self.no_dispatch(approved=True)
        self.no_dispatch(approved=replace(self.action))
        self.no_dispatch(review_watch=None)
        self.no_dispatch(review_watch=ReviewWatch(self.access, self.before, self.before,
                                                  replace(self.action), Event()))
        self.watch.revoked.set()
        self.no_dispatch()

    def test_ineligible_targets(self):
        for item in (replace(ROOT, expanded=1), replace(ROOT, expanded=2), ENTRY,
                     replace(ROOT, role='ComboBox'), replace(ROOT, role='MenuItem'),
                     replace(ROOT, visible=False), replace(ROOT, ops=ROOT.ops | {'Toggle'}),
                     replace(ROOT, complete_name=False), replace(ROOT, uid=())):
            self.assertFalse(expand.expandable(item, 'expand'))
        self.assertTrue(expand.expandable(replace(ROOT, role='Group'), 'expand'))

    def test_null_popup_requires_complete_owner_proof(self):
        self.popup.return_value = None
        self.enumerate.side_effect = lambda visit, _: [visit(h, None) for h in (123, WIN.hwnd, 456)]
        self.assertTrue(self.run_request().verified)
        self.assertGreaterEqual(self.enumerate.call_count, 4)

    def test_api_failure_cannot_be_interpreted_as_empty_popup_set(self):
        def error(*_):
            expand.c.set_last_error(1400)
            return None
        self.popup.side_effect = error
        self.no_dispatch()
        self.enumerate.assert_not_called()

    def test_no_popup_proof_when_owner_or_top_level_scope_changes(self):
        self.popup.return_value = None
        self.enumerate.side_effect = lambda visit, _: visit(123, None)
        self.no_dispatch()
        self.begin()
        self.enumerate.side_effect = lambda visit, _: [visit(h, None) for h in (WIN.hwnd, 234)]
        self.api.GetAncestor.side_effect = lambda h, mode: WIN.hwnd if mode == 3 else h
        self.no_dispatch()
        self.begin()
        self.active_popup.return_value = 456
        self.no_dispatch()
        self.begin()
        self.active_popup.return_value = WIN.hwnd
        self.popup.return_value = 398
        self.visible.side_effect = lambda h: h == WIN.hwnd
        self.no_dispatch()
        self.begin()
        self.popup.return_value = WIN.hwnd
        self.enabled.return_value = False
        self.no_dispatch()

    def test_dispatch_notification_cannot_transfer_consent(self):
        changes = (
            lambda: setattr(self.access, 'branch', Provider(ROOT.uid, self.access._native_root)),
            lambda: setattr(self.access, '_native_root', Provider((1,))),
            lambda: setattr(self.access.value, 'CurrentExpandCollapseState', 1),
            lambda: setattr(self.access.value, 'CurrentExpandCollapseState', 2),
            lambda: setattr(self.access.branch, 'CurrentProcessId', 900),
            lambda: setattr(self.access, 'scene', replace(self.before, incomplete=True)),
            lambda: setattr(self.access, 'scene', replace(self.before, private=True)),
            lambda: setattr(self.access, 'scene', replace(self.before, items=(
                OTHER, replace(ROOT, box=(20, 52, 100, 74))))),
            lambda: setattr(self.access, 'scene', replace(self.before, items=(
                replace(OTHER, name=ROOT.name), ROOT))),
            lambda: setattr(self.popup, 'return_value', 387),
            lambda: setattr(self.hit, 'return_value', 456),
        )
        for change in changes:
            with self.subTest(change=change):
                self.begin()
                self.popup.return_value = self.hit.return_value = WIN.hwnd
                self.issued.side_effect = change
                self.no_dispatch()
                self.issued.assert_called_once()

    def test_cancelled_and_lost_focus_stay_distinct(self):
        self.issued.side_effect = self.watch.revoked.set
        self.no_dispatch(InterruptedError)
        self.begin()
        self.issued.side_effect = lambda: setattr(self.focus, 'return_value', False)
        self.no_dispatch(FocusLost)

    def test_state_bit_alone_does_not_verify(self):
        def partial():
            self.access.value.CurrentExpandCollapseState = 1
            self.access.scene = replace(self.before, items=(OTHER, replace(ROOT, expanded=1)))
        self.access.value.Expand.side_effect = partial
        self.failed_proof()

    def test_children_must_be_verified_before_collapse(self):
        self.begin(True)
        self.access.entry.parent = self.access.other
        self.no_dispatch()
        self.begin(True)
        self.access.entry.CurrentHasKeyboardFocus = True
        self.no_dispatch()

    def test_selected_or_focused_descendant_missing_from_scene_blocks_collapse(self):
        for field in ('CurrentIsSelected', 'CurrentHasKeyboardFocus', 'unsupported', 'focus_ambiguity'):
            with self.subTest(field=field):
                self.begin(True)
                hidden = Provider((14,), self.access.branch)
                self.access.branch.nested.append(hidden)
                if field == 'unsupported':
                    hidden.selectable = None
                elif field == 'focus_ambiguity':
                    self.access.api.GetFocusedElement.return_value = hidden
                else:
                    setattr(hidden, field, True)
                self.no_dispatch()

    def test_hidden_selection_or_provider_changes_after_notice(self):
        for change in ('selected', 'replacement', 'focus'):
            with self.subTest(change=change):
                self.begin(True)
                hidden = Provider((14,), self.access.branch)
                self.access.branch.nested.append(hidden)
                def alter():
                    if change == 'replacement':
                        self.access.branch.nested[1] = Provider((14,), self.access.branch)
                    elif change == 'focus':
                        hidden.CurrentHasKeyboardFocus = True
                    else:
                        hidden.CurrentIsSelected = True
                self.issued.side_effect = alter
                self.no_dispatch()
                self.issued.assert_called_once()

    def test_published_offscreen_state_disagrees_with_live_selection(self):
        self.begin(True)
        row_hidden = replace(row(14, 'Hidden', 110, 3), visible=False, selected=True)
        provider = Provider(row_hidden.uid, self.access.branch)
        self.access.branch.nested.append(provider)
        self.before = self.access.scene = replace(self.before, items=self.before.items+(row_hidden,))
        capture = self.access.snapshot

        def snapshot(win):
            scene = capture(win)
            self.access.refs[row_hidden.uid] = provider
            return scene

        self.access.snapshot = snapshot
        self.watch = ReviewWatch(self.access, self.before, snapshot(WIN), self.action, Event())
        self.params.update(review_watch=self.watch)
        self.no_dispatch()

    def test_offscreen_provider_with_positive_proof_of_no_selection(self):
        self.begin(True)
        self.access.branch.nested.append(Provider((14,), self.access.branch))
        result = self.run_request()
        self.assertTrue(result.verified and result.changed)
        self.assertEqual(result.disclosed, ())
        self.access.value.Collapse.assert_called_once_with()

    def test_focus_changes_on_last_review_check(self):
        self.begin(True)
        hidden = Provider((14,), self.access.branch)
        self.access.branch.nested.append(hidden)
        verify = self.watch.verify
        self.watch.verify = Mock(wraps=verify)
        def watch(access, scene):
            verify(access, scene)
            if self.watch.verify.call_count == 3:
                hidden.CurrentHasKeyboardFocus = True
        self.watch.verify.side_effect = watch
        self.no_dispatch()

    def test_nested_request_may_not_move_to_another_parent(self):
        outer = replace(OTHER, expanded=1)
        self.access.branch.parent = self.access.other
        self.before = self.access.scene = replace(self.before, items=(outer, ROOT))
        self.action = replace(self.action, parent=outer)
        self.watch = ReviewWatch(self.access, self.before, self.before, self.action, Event())
        self.params.update(approved=self.action, review_watch=self.watch)

        def reparent():
            self.access.change(True)
            self.access.scene = replace(self.access.scene, items=(outer, replace(ROOT, expanded=1), ENTRY))
            self.access.branch.parent = self.access._native_root

        self.access.value.Expand.side_effect = reparent
        self.failed_proof()

    def test_postcondition_rejects_foreign_or_unstable_descendants(self):
        changes = (
            lambda: setattr(self.access.entry, 'parent', self.access.other),
            lambda: setattr(self.access.entry, 'CachedIsPassword', True),
            lambda: setattr(self.access.entry, 'CachedNativeWindowHandle', 444),
            lambda: setattr(self.access.entry, 'CachedProcessId', 445),
            lambda: setattr(self.access.entry, 'CachedControlType', U.UIA_WindowControlTypeId),
            lambda: setattr(self.access.branch, 'nested', []),
            lambda: setattr(self.access.branch, 'nested', [self.access.entry] * 2),
            lambda: setattr(self.access, 'branch', Provider(ROOT.uid)),
            lambda: setattr(self.access, 'scene', replace(self.access.scene, duplicates={ENTRY.uid})),
            lambda: setattr(self.access, 'scene', replace(self.access.scene, items=(
                replace(OTHER, selected=True), replace(ROOT, expanded=1), ENTRY))),
            lambda: setattr(self.popup, 'return_value', 777),
            lambda: setattr(self.access.value, 'CurrentExpandCollapseState', 0),
        )
        for change in changes:
            with self.subTest(change=change):
                self.begin()
                self.popup.return_value = WIN.hwnd
                def issue():
                    self.access.change(True)
                    change()
                self.access.value.Expand.side_effect = issue
                self.failed_proof()

    def test_same_id_child_replaced_between_post_reads(self):
        def change():
            if self.access.reads == 5:
                self.access.entry = Provider(ENTRY.uid, self.access.branch)
                self.access.branch.nested = [self.access.entry]
        self.access.on_read = change
        self.failed_proof()


class NativeOracle(unittest.TestCase):
    """Exercise the child-side state oracle with inert handles and bit fields."""
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).with_name('expand_window.py')
        spec = importlib.util.spec_from_file_location('expand_window', path)
        cls.fixture = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.fixture)

    def sample(self, flags, visible, *, direct=None, caret=2, parent=2):
        tv = self.fixture.tv
        relations = {
            (tv.TVGN_ROOT, 0): 1, (tv.TVGN_NEXT, 1): 2, (tv.TVGN_CHILD, 2): 3,
            (tv.TVGN_NEXT, 3): 4, (tv.TVGN_PARENT, 3): 2, (tv.TVGN_PARENT, 4): parent,
            (tv.TVGN_CARET, 0): caret, (tv.TVGN_FIRSTVISIBLE, 0): visible[0],
        }
        relations.update({(tv.TVGN_NEXTVISIBLE, a): b for a, b in zip(visible, visible[1:])})
        return self.fixture.native_report(1, 2, [3, 4], lambda k, i: relations.get((k, i), 0),
                                          (flags, flags if direct is None else direct), 4)

    def test_selected_or_previously_expanded_is_not_open(self):
        tv = self.fixture.tv
        for state in (tv.TVIS_SELECTED, tv.TVIS_SELECTED | tv.TVIS_EXPANDEDONCE):
            report = self.sample(state, [1, 2])
            self.assertTrue(report['stable'])
            self.assertFalse(report['opened'])
        report = self.sample(tv.TVIS_SELECTED | tv.TVIS_EXPANDED, [1, 2, 3, 4])
        self.assertTrue(report['stable'] and report['opened'])

    def test_mismatch_reasons_and_no_relaxed_viewport(self):
        selected = self.fixture.tv.TVIS_SELECTED
        bad = [
            ('viewport', self.sample(selected, [2])),
            ('viewport', self.sample(selected, [1, 2, 3, 4])),
            ('selected', self.sample(selected, [1, 2], caret=1)),
            ('children', self.sample(selected, [1, 2], parent=1)),
            ('state', self.sample(selected, [1, 2], direct=0)),
            ('state', self.sample(selected | self.fixture.tv.TVIS_EXPANDPARTIAL, [1, 2])),
        ]
        for reason, report in bad:
            self.assertFalse(report['stable'])
            self.assertEqual([k for k, v in report['checks'].items() if not v], [reason])


if __name__ == '__main__':
    unittest.main()
