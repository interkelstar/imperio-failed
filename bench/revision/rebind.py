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


class Rebinding(unittest.TestCase):
    def setUp(self):
        self.valid = self.enterContext(patch.object(Window, 'valid', return_value=True))
        self.access = Access.__new__(Access)
        self.access.cache = object()
        self.access.api = Mock()
        self.access.api.CompareElements.side_effect = lambda a, b: a is b or b.source is a

    def prepare(self, item):
        self.el = Element(item)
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

    def test_unchanged_control_dispatched_once(self):
        for target, after, method in ((BUTTON, replace(BUTTON, enabled=False), 'Invoke'),
                                      (CHECK, replace(CHECK, toggle=1), 'Toggle'),
                                      (ROW, replace(ROW, selected=True), 'Select')):
            with self.subTest(role=target.role):
                self.prepare(target)
                self.access.snapshot.side_effect = [self.before, replace(self.before, items=(after,))]
                result = self.dispatch()
                self.assertEqual(result.verified, method != 'Invoke')
                getattr(self.el, method).assert_called_once_with()


if __name__ == '__main__':
    unittest.main()
