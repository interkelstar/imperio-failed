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
        self.owner = self.enterContext(patch.object(expand, 'owner', return_value=WIN.pid))
        gui = expand.win32gui
        windows = self.enterContext(patch.object(expand, '_windows'))
        self.popup = windows.GetWindow
        self.popup.return_value = WIN.hwnd
        self.active_popup = windows.GetLastActivePopup
        self.active_popup.return_value = WIN.hwnd
        self.thread_info = windows.GetGUIThreadInfo
        self.enumerate = self.enterContext(patch.object(gui, 'EnumWindows'))
        self.enumerate.side_effect = lambda visit, _: visit(WIN.hwnd, None)
        self.enabled = self.enterContext(patch.object(gui, 'IsWindowEnabled', return_value=True))
        self.visible = self.enterContext(patch.object(gui, 'IsWindowVisible', return_value=True))
        self.parent = self.enterContext(patch.object(gui, 'GetWindow', return_value=0))
        self.style = self.enterContext(patch.object(gui, 'GetWindowLong', return_value=0))
        self.rect = self.enterContext(patch.object(gui, 'GetWindowRect', return_value=(0, 0, 0, 0)))
        self.hit = self.enterContext(patch.object(gui, 'WindowFromPoint', return_value=WIN.hwnd))
        self.client = self.enterContext(patch.object(gui, 'GetClientRect', return_value=(0, 0, 320, 200)))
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

    def helpers(self):
        """One direct and one indirect inert window, in reverse enumeration order."""
        self.popup.return_value = None
        self.links = {42: 41, 41: WIN.hwnd}
        self.states = {}
        self.enumerate.side_effect = lambda visit, _: [
            visit(h, None) for h in (*self.links, 599, WIN.hwnd)]
        self.api.GetAncestor.side_effect = lambda h, mode: WIN.hwnd if mode == 3 and h in self.links else h
        self.api.GetWindowThreadProcessId.side_effect = lambda h, _: 139
        self.enabled.side_effect = self.visible.side_effect = lambda h: h == WIN.hwnd
        self.style.side_effect = lambda h, code: 0x08000000 if code == -16 else 0
        self.parent.side_effect = lambda h, _: self.links[h]
        self.client.side_effect = lambda h: (0, 0, 320, 200) if h == WIN.hwnd else (0, 0, 0, 0)
        self.rect.side_effect = lambda h: (5, 6, 5, 6)

        def thread(tid, data):
            data._obj.active = WIN.hwnd
            for key, value in self.states.items():
                setattr(data._obj, key, value)
            return bool(tid)
        self.thread_info.side_effect = thread

    def test_inert_owned_chain_is_stable_across_both_operations(self):
        for opened in (False, True):
            self.begin(opened)
            self.helpers()
            result = self.run_request()
            self.assertTrue(result.verified and result.changed)
            self.attempted.assert_called_once()
            self.assertGreaterEqual(self.thread_info.call_count, 6)
            # Unrelated top-level windows may be checked for ownership only.
            self.assertNotIn(599, [call.args[0] for call in self.owner.call_args_list])

    def test_owned_windows_must_have_strictly_inert_flags_geometry_and_identity(self):
        variants = (
            (self.enabled, lambda h: h in (WIN.hwnd, 41)),
            (self.visible, lambda h: h in (WIN.hwnd, 42)),
            (self.owner, lambda h: WIN.pid+1 if h == 42 else WIN.pid),
            (self.owner, lambda h: 0 if h == 41 else WIN.pid),
            (self.style, lambda h, code: 0 if h == 42 else 0x08000000),
            (self.style, lambda h, code: 0x18000000),
            (self.style, lambda h, code: 0x48000000),
            (self.rect, lambda h: (0, 0, 1, 1)),
            (self.rect, lambda h: (1, 1, 0, 0)),
            (self.client, lambda h: (0, 0, 20, 20)),
            (self.api.GetWindowThreadProcessId, lambda h, _: 0),
            (self.thread_info, lambda tid, data: False),
        )
        for index, (method, invalid) in enumerate(variants):
            with self.subTest(case=index):
                self.begin()
                self.helpers()
                method.side_effect = invalid
                try:
                    self.no_dispatch()
                    self.issued.assert_not_called()
                finally:
                    method.side_effect = None

    def test_every_ownership_link_must_reach_the_claimed_root(self):
        for links in ({42: 42}, {41: 42, 42: 41}, {41: 0}, {41: 599}):
            with self.subTest(links=links):
                self.begin()
                self.helpers()
                self.links.update(links)
                self.no_dispatch()

    def test_inert_surface_must_not_hold_thread_input_state(self):
        for slot in ('active', 'focus', 'capture', 'menu', 'caret', 'move'):
            with self.subTest(slot=slot):
                self.begin()
                self.helpers()
                self.states[slot] = 42
                self.no_dispatch()

    def test_inert_surface_may_not_change_during_review(self):
        changes = (
            lambda: self.links.update({43: 42}),
            lambda: self.links.pop(42),
            lambda: self.links.update({42: WIN.hwnd}),
            lambda: setattr(self.rect, 'side_effect', lambda h: (5, 7, 5, 7)),
            lambda: setattr(self.api.GetWindowThreadProcessId, 'side_effect', lambda h, _: 138),
            lambda: setattr(self.popup, 'return_value', 41),
        )
        for index, change in enumerate(changes):
            with self.subTest(case=index):
                self.begin()
                self.helpers()
                self.issued.side_effect = change
                self.no_dispatch()
                self.issued.assert_called_once()

    def test_inert_surface_mutation_within_scan_is_not_a_valid_baseline(self):
        self.helpers()
        self.parent.side_effect = [41, WIN.hwnd, WIN.hwnd, 41]
        self.no_dispatch()
        self.issued.assert_not_called()

    def test_new_owned_window_after_send_prevents_success_and_replay(self):
        self.helpers()
        def arrive():
            self.access.change(True)
            self.links[43] = 42
        self.access.value.Expand.side_effect = arrive
        self.failed_proof()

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

    def readiness(self, sample, previous=11, identity=True, valid=True, result='requested'):
        elapsed = [0.]
        calls = []
        def wait(seconds):
            elapsed[0] += seconds
        def request(method):
            calls.append(method)
            return result
        report = self.fixture.ready_foreground(
            previous, 17, lambda: sample(elapsed[0]), lambda: identity, lambda: valid, request,
            clock=lambda: elapsed[0], pause=wait)
        return report, calls

    def test_setup_waits_for_stable_fixture_only(self):
        report, calls = self.readiness(lambda t: 11 if t < .9 else 17)
        self.assertEqual(report['reason'], 'ready')
        self.assertEqual(calls, ['uia', 'native'])
        self.assertGreaterEqual(report['elapsed_ms'], 1050)
        report, calls = self.readiness(lambda t: None if t < .3 else 17, previous=None)
        self.assertEqual(report['reason'], 'ready')
        self.assertFalse(calls)

    def test_setup_never_follows_a_changed_foreground(self):
        for sample, expected in (
                (lambda t: 33 if t < .05 else 11, 'changed'),
                (lambda t: 17 if t < .1 else 11, 'lost'),
                (lambda t: 17 if t < .1 else None, 'lost'),
                (lambda t: None, 'timeout')):
            report, calls = self.readiness(sample)
            self.assertEqual(report['reason'], expected)
            self.assertFalse(calls)
        report, calls = self.readiness(lambda _: 11, result='changed')
        self.assertEqual((report['reason'], calls), ('changed', ['uia']))
        report, calls = self.readiness(lambda _: 11, result='acquired')
        self.assertEqual((report['reason'], calls), ('lost', ['uia']))

    def test_missing_identity_invalid_window_and_denied_activation(self):
        report, calls = self.readiness(lambda _: 11, identity=False)
        self.assertEqual((report['reason'], calls), ('identity', []))
        report, calls = self.readiness(lambda _: 17, valid=False)
        self.assertEqual((report['reason'], calls), ('invalid', []))
        report, calls = self.readiness(lambda _: 11, result='denied')
        self.assertEqual((report['reason'], calls), ('timeout', ['uia', 'native']))
        self.assertNotIn('hwnd', report)

    def test_pipe_fragments_and_coalesced_commands_publish_before_signal(self):
        for packets, expected in (
                ([b'obs', b'erve\nobserve\n', b''], [b'observe', b'observe', b'exit']),
                ([b'obs', b''], [b'invalid']),
                ([b'exit\n'], [b'invalid']),
                ([b''], [b'exit'])):
            commands, counts = self.fixture.Queue(), []
            self.fixture.pipe_commands(Mock(side_effect=packets), commands,
                                       lambda: counts.append(commands.qsize()))
            self.assertEqual(counts, list(range(1, len(expected)+1)))
            self.assertEqual([commands.get_nowait() for _ in expected], expected)
            self.assertTrue(commands.empty())

    def test_message_and_pipe_wakeups_and_coalesced_exit(self):
        gui = Mock()
        gui.IsWindow.return_value = True
        gui.PumpWaitingMessages.return_value = False
        api = Mock(WAIT_TIMEOUT=258, WAIT_OBJECT_0=0, QS_ALLINPUT=1279)
        queue = self.fixture.Queue()
        events, observed = ['setup'], []
        tick = 0.
        def wait(handles, delay, mask, flags):
            nonlocal tick
            self.assertEqual((handles, mask, flags), (('private',), 1279, 4))
            self.assertGreater(delay, 0)
            if tick == 0:
                tick = .25
                return 258
            if tick == .25:
                tick = .26
                return 1
            self.assertEqual(api.MsgWaitForMultipleObjectsEx.call_count, 3)
            for command in (b'observe', b'observe', b'exit'):
                queue.put(command)
            return 0
        api.MsgWaitForMultipleObjectsEx.side_effect = wait
        outcome = self.fixture.pump(1, gui, api, 'private', queue, events,
                                    lambda: observed.append(tuple(events)), lambda: tick)
        self.assertEqual((outcome, observed), (0, [(), (), ()]))
        self.assertEqual(api.MsgWaitForMultipleObjectsEx.call_count, 3)
        self.assertGreater(gui.PumpWaitingMessages.call_count, 3)
        gui.DestroyWindow.assert_called_once_with(1)

    def test_pipe_cannot_sample_early_or_accept_an_unknown_wait_result(self):
        gui = Mock()
        gui.IsWindow.return_value = True
        gui.PumpWaitingMessages.return_value = False
        api = Mock(WAIT_TIMEOUT=258, WAIT_OBJECT_0=0, QS_ALLINPUT=1279)
        api.MsgWaitForMultipleObjectsEx.return_value = 0xffffffff
        queue, observe = self.fixture.Queue(), Mock()
        for command in (b'observe', None):
            if command:
                queue.put(command)
            with self.assertRaises(RuntimeError):
                self.fixture.pump(1, gui, api, 2, queue, [], observe, lambda: 0.)
        observe.assert_not_called()
        gui.DestroyWindow.assert_not_called()

    def test_installed_private_paths_and_import_origins_with_doubles(self):
        trial = self.fixture
        local = trial.BASE/'imaginary-installation'
        root = local/'Programs/Imperio'
        private = root/'.local/py'
        runtime = SimpleNamespace(executable=private/'python.exe', dont_write_bytecode=True,
                                  flags=SimpleNamespace(isolated=True, utf8_mode=True),
                                  path=[private, root/'src'])
        self.enterContext(patch.object(trial, 'os', SimpleNamespace(environ={'LOCALAPPDATA': str(local)})))
        self.enterContext(patch.object(trial, 'sys', runtime))
        self.enterContext(patch.object(trial, 'tv', SimpleNamespace(__file__=private/'win32/lib/commctrl.py')))
        self.enterContext(patch.object(trial.Path, 'is_file', return_value=True))
        self.enterContext(patch.object(trial.Path, 'resolve', lambda p, strict=False: p))
        self.enterContext(patch.object(trial.Path, 'read_bytes', return_value=b'inert'))
        origin = root
        def module(name):
            suffix = 'src/'+name+'.py'
            return SimpleNamespace(__file__=root/suffix, __spec__=SimpleNamespace(origin=origin/suffix))
        self.enterContext(patch.object(trial, 'import_module', side_effect=module))
        self.assertEqual(trial.runtime_root(True), root)
        self.assertIn('desk_expand', trial.module_hashes(root))
        origin = trial.BASE
        with self.assertRaises(RuntimeError):
            trial.module_hashes(root)
        runtime.path.append(trial.BASE/'src')
        with self.assertRaises(RuntimeError):
            trial.runtime_root(True)
        runtime.path.pop()
        runtime.executable = trial.BASE/'.local/py/python.exe'
        with self.assertRaises(RuntimeError):
            trial.runtime_root(True)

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
