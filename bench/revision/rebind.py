"""Inert UIA provider. Never create a window, access the desktop or send input."""
from dataclasses import replace
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from desk_access import Access, Item, PROPS, Refused, Scene, U, Window
from desk_actions import Action, execute


WIN = Window(3, 5, 'fixture.exe', 'Fixture')
BUTTON = Item((1,), 'Button', 'Alpha', (2, 4, 58, 38), True, True, frozenset({'Invoke'}))
CHECK = replace(BUTTON, role='CheckBox', ops=frozenset({'Toggle'}), toggle=0)
ROW = replace(BUTTON, role='ListItem', ops=frozenset({'SelectionItem'}), framework='Fixture')


class Element:
    def __init__(self, item):
        self.item = item
        self.password = False
        self.resolve = self.query = self.refresh = lambda: None
        self.Invoke, self.Select, self.Toggle = Mock(), Mock(), Mock()

    @property
    def CurrentName(self):
        if self.password:
            raise AssertionError('Password label requested')
        return self.item.name

    CurrentIsPassword = property(lambda self: self.password)
    CurrentIsEnabled = property(lambda self: self.item.enabled)
    CurrentIsOffscreen = property(lambda self: not self.item.visible)
    CurrentFrameworkId = property(lambda self: self.item.framework)
    CurrentToggleState = property(lambda self: self.item.toggle)

    def GetCurrentPattern(self, key):
        self.resolve()
        return self

    def QueryInterface(self, interface):
        self.query()
        return self

    def BuildUpdatedCache(self, request):
        self.refresh()
        i = self.item
        props = {PROPS['RuntimeId']: i.uid, PROPS['SelectionItemIsSelected']: i.selected,
                 PROPS['ToggleToggleState']: i.toggle,
                 **{PROPS['Is'+op+'PatternAvailable']: True for op in i.ops}}
        l, t, r, b = i.box
        return SimpleNamespace(
            source=self, CachedIsPassword=self.password, CachedName=i.name,
            CachedControlType=getattr(U, 'UIA_'+i.role+'ControlTypeId'),
            CachedIsOffscreen=not i.visible, CachedIsEnabled=i.enabled,
            CachedFrameworkId=i.framework, CachedBoundingRectangle=SimpleNamespace(
                left=l, top=t, right=r, bottom=b),
            GetCachedPropertyValue=props.get)


class Metadata:
    def AddProperty(self, prop):
        if prop not in (U.UIA_ControlTypePropertyId, U.UIA_LandmarkTypePropertyId,
                        U.UIA_IsPasswordPropertyId, U.UIA_IsValuePatternAvailablePropertyId,
                        U.UIA_ValueIsReadOnlyPropertyId):
            raise AssertionError('Unexpected field property')


class Node:
    def __init__(self, parent, role, landmark=0, readonly=False, available=True,
                 enabled=True, hidden=False, password=False):
        self.parent = parent
        self.children = []
        if parent:
            parent.children.append(self)
        self.CachedIsPassword = password
        self.CachedControlType = role
        self.props = {U.UIA_ControlTypePropertyId: role, U.UIA_LandmarkTypePropertyId: landmark,
                      U.UIA_ValueIsReadOnlyPropertyId: readonly, U.UIA_IsValuePatternAvailablePropertyId: available,
                      U.UIA_IsEnabledPropertyId: enabled, U.UIA_IsOffscreenPropertyId: hidden}

    def GetCachedPropertyValue(self, prop):
        return self.props[prop]

    def descendants(self):
        for node in self.children:
            yield node
            yield from node.descendants()

    def FindAllBuildCache(self, scope, match, request):
        result = [n for n in self.descendants() if match(n)]
        return SimpleNamespace(Length=len(result), GetElement=result.__getitem__)


class Rebinding(unittest.TestCase):
    def setUp(self):
        self.valid = self.enterContext(patch.object(Window, 'valid', return_value=True))
        self.access = Access.__new__(Access)
        self.access.cache = object()
        self.access.api = Mock()
        api = self.access.api
        api.CompareElements.side_effect = lambda a, b: a is b or getattr(b, 'source', None) is a
        api.CreateCacheRequest.side_effect = Metadata
        api.CreatePropertyCondition.side_effect = lambda k, v: lambda node: node.props[k] == v
        api.CreateAndCondition.side_effect = lambda x, y: lambda node: x(node) and y(node)
        api.RawViewWalker.GetParentElementBuildCache.side_effect = lambda node, meta: node.parent

    def prepare(self, item):
        self.el = Element(item)
        self.el.parent = self.root = Node(None, U.UIA_WindowControlTypeId)
        self.access.api.ElementFromHandle.return_value = self.root
        self.access.refs = {item.uid: self.el}
        self.before = Scene(WIN, 'Fixture', (item,), 0.)
        self.access.snapshot = Mock(return_value=self.before)
        self.action = {BUTTON: Action('invoke', BUTTON), ROW: Action('choose', ROW),
                       CHECK: Action('toggle', CHECK, '1')}[item]

    def dispatch(self, issued=None):
        return execute(self.access, self.before, self.action, lambda: True, lambda: True,
                       approved=self.action, issued=issued)

    def rejected(self, issued=None):
        with self.assertRaises(Refused):
            self.dispatch(issued)
        for method in (self.el.Invoke, self.el.Select, self.el.Toggle):
            method.assert_not_called()

    def test_change_during_pattern_resolution_or_interface_query(self):
        for target in (BUTTON, CHECK, ROW):
            for step in ('resolve', 'query'):
                with self.subTest(role=target.role, step=step):
                    self.prepare(target)
                    setattr(self.el, step, lambda: setattr(self.el, 'item', replace(target, name='Beta')))
                    issued = Mock()
                    self.rejected(issued)
                    issued.assert_not_called()

    def test_late_rebinding_keeps_same_window_and_provider(self):
        for target, change in (
                (BUTTON, dict(name='Beta')), (BUTTON, dict(role='Hyperlink')),
                (BUTTON, dict(uid=(2,))), (BUTTON, dict(ops=frozenset({'Toggle'}))),
                (BUTTON, dict(enabled=False)), (BUTTON, dict(visible=False)),
                (BUTTON, dict(box=(3, 4, 58, 38))), (ROW, dict(framework='Qt')),
                (ROW, dict(selected=True)), (CHECK, dict(toggle=1))):
            with self.subTest(change=change):
                self.prepare(target)
                self.rejected(lambda: setattr(self.el, 'item', replace(target, **change)))

    def test_private_replaced_or_unrelated_element(self):
        self.prepare(BUTTON)
        self.el.resolve = lambda: setattr(self.el, 'password', True)
        self.rejected()
        self.prepare(BUTTON)
        self.rejected(lambda: self.access.refs.update({BUTTON.uid: Element(BUTTON)}))
        self.prepare(BUTTON)
        self.access.api.CompareElements.side_effect = lambda a, b: False
        self.rejected()

    def test_lost_focus_during_last_provider_call(self):
        self.prepare(BUTTON)
        def issued():
            self.el.refresh = lambda: setattr(self.valid, 'return_value', False)
        self.rejected(issued)

    def test_new_competitor_after_approval_cannot_preserve_a_live_pattern(self):
        for target in (BUTTON, ROW, CHECK):
            with self.subTest(role=target.role):
                self.prepare(target)
                rival = replace(target, uid=(8,), box=(2, 60, 58, 90))
                def appear():
                    self.access.snapshot.return_value = replace(self.before, items=(target,rival))
                self.rejected(appear)

    def preflight(self):
        self.access.require_invoke(WIN, BUTTON)

    def test_explicit_form_covers_separate_button_group(self):
        self.prepare(BUTTON)
        doc = Node(self.root, U.UIA_DocumentControlTypeId)
        form = Node(doc, U.UIA_GroupControlTypeId, U.UIA_FormLandmarkTypeId)
        self.el.parent = Node(form, U.UIA_GroupControlTypeId)
        Node(Node(form, U.UIA_GroupControlTypeId), U.UIA_EditControlTypeId)
        with self.assertRaisesRegex(Refused, 'вручную'):
            self.preflight()
        self.rejected()

    def test_edit_appearing_after_approval_or_pattern_resolution(self):
        for phase in ('resolve', 'issued'):
            with self.subTest(phase=phase):
                self.prepare(BUTTON)
                self.preflight()
                def add_field():
                    Node(self.root, U.UIA_EditControlTypeId)
                if phase == 'resolve':
                    self.el.resolve = add_field
                    self.rejected()
                else:
                    self.rejected(add_field)

    def test_only_disabled_or_provably_readonly_fields_can_be_ignored(self):
        self.prepare(BUTTON)
        for flags in ({'enabled': False}, {'hidden': True, 'readonly': True}, {'readonly': True}):
            Node(self.root, U.UIA_EditControlTypeId, **flags)
        self.preflight()
        Node(self.root, U.UIA_EditControlTypeId, readonly=True, available=False)
        with self.assertRaisesRegex(Refused, 'вручную'):
            self.preflight()

    def test_scrolled_or_hidden_enabled_field_still_belongs_to_the_form(self):
        for landmark in (0, U.UIA_FormLandmarkTypeId):
            with self.subTest(landmark=landmark):
                self.prepare(BUTTON)
                scope = Node(self.root, U.UIA_GroupControlTypeId, landmark)
                self.el.parent = scope
                Node(scope, U.UIA_EditControlTypeId, hidden=True)
                with self.assertRaisesRegex(Refused, 'вручную'):
                    self.preflight()
                self.rejected()

    def test_group_does_not_exclude_a_sibling_field_before_or_after_review(self):
        for document in (False, True):
            with self.subTest(document=document):
                self.prepare(BUTTON)
                scope = Node(self.root, U.UIA_DocumentControlTypeId) if document else self.root
                self.el.parent = Node(scope, U.UIA_GroupControlTypeId)
                sibling = Node(scope, U.UIA_GroupControlTypeId)
                self.preflight()
                self.rejected(lambda: Node(sibling, U.UIA_EditControlTypeId))
                with self.assertRaisesRegex(Refused, 'вручную'):
                    self.preflight()

    def test_unrelated_chrome_and_navigation_do_not_block(self):
        self.prepare(BUTTON)
        Node(Node(self.root, U.UIA_ToolBarControlTypeId), U.UIA_EditControlTypeId)
        self.preflight()
        doc = Node(self.root, U.UIA_DocumentControlTypeId)
        self.el.parent = doc
        Node(self.root, U.UIA_EditControlTypeId)
        Node(Node(doc, U.UIA_GroupControlTypeId, U.UIA_NavigationLandmarkTypeId), U.UIA_EditControlTypeId)
        self.preflight()
        self.el.parent = Node(doc, U.UIA_GroupControlTypeId)
        self.preflight()

    def test_toolbar_cannot_exclude_its_own_sibling_field(self):
        self.prepare(BUTTON)
        toolbar = Node(self.root, U.UIA_ToolBarControlTypeId)
        Node(Node(toolbar, U.UIA_GroupControlTypeId), U.UIA_EditControlTypeId)
        self.el.parent = Node(toolbar, U.UIA_GroupControlTypeId)
        with self.assertRaisesRegex(Refused, 'вручную'):
            self.preflight()
        self.rejected()

    def test_form_landmark_preserves_the_scope_of_a_separate_form(self):
        self.prepare(BUTTON)
        doc = Node(self.root, U.UIA_DocumentControlTypeId)
        first = Node(doc, U.UIA_GroupControlTypeId, U.UIA_FormLandmarkTypeId)
        second = Node(doc, U.UIA_GroupControlTypeId, U.UIA_FormLandmarkTypeId)
        self.el.parent = Node(first, U.UIA_GroupControlTypeId)
        Node(second, U.UIA_EditControlTypeId)
        self.preflight()

    def test_incomplete_or_private_context_refused(self):
        self.prepare(BUTTON)
        self.el.parent = None
        with self.assertRaisesRegex(Refused, 'границы'):
            self.preflight()
        self.prepare(BUTTON)
        Node(self.root, U.UIA_EditControlTypeId, password=True)
        with self.assertRaisesRegex(Refused, 'Защищённое'):
            self.preflight()
        self.prepare(BUTTON)
        self.root.FindAllBuildCache = Mock(side_effect=OSError('provider failed'))
        with self.assertRaisesRegex(Refused, 'проверить поля'):
            self.preflight()

    def test_unchanged_control_dispatched_once(self):
        for target, after, method in ((BUTTON, replace(BUTTON, enabled=False), 'Invoke'),
                                      (CHECK, replace(CHECK, toggle=1), 'Toggle'),
                                      (ROW, replace(ROW, selected=True), 'Select')):
            with self.subTest(role=target.role):
                self.prepare(target)
                self.access.snapshot.side_effect = [self.before, self.before, replace(self.before, items=(after,))]
                if method == 'Toggle':
                    self.el.Toggle.side_effect = lambda: setattr(self.el, 'item', after)
                result = self.dispatch()
                self.assertEqual(result.verified, method != 'Invoke')
                getattr(self.el, method).assert_called_once_with()


if __name__ == '__main__':
    unittest.main()
