"""Inert UIA doubles. No application, UIA client, device or pattern invocation."""
from dataclasses import replace
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from desk_access import Changed, Item, PROPS, Refused, Scene, U, Window
from desk_actions import Action
from desk_review import ReviewWatch
import desk_reveal as reveal


WIN = Window(26, 19, 'inert.exe', 'Inert')
REGION = (0, 0, 280, 300)


def element(i, role, y, *ops, selected=False, toggle=-1):
    box = (10, y, 150, y+18)
    if role == 'Group':
        box = REGION
    elif role == 'List':
        box = (8, y, 155, y+90)
    return Item((i,), role, 'Item '+str(i), box, role not in ('List','ListItem'),
                True, frozenset(ops), selected=selected, toggle=toggle,
                framework='Fixture' if role == 'ListItem' else '')


GROUP = element(1, 'Group', 0)
BUTTON = element(2, 'Button', 40, 'Invoke')
LIST = element(3, 'List', 85)
FIRST = element(4, 'ListItem', 90, 'SelectionItem', selected=True)
SECOND = element(5, 'ListItem', 135, 'SelectionItem')
OTHER = element(6, 'CheckBox', 213, 'Toggle', toggle=0)


def array(*items):
    return SimpleNamespace(Length=len(items), GetElement=items.__getitem__)


class Node:
    CurrentIsPassword = CachedIsPassword = False
    CachedProcessId = CurrentProcessId = WIN.pid
    CachedNativeWindowHandle = CurrentNativeWindowHandle = 0
    CurrentFrameworkId = 'Fixture'
    CurrentAutomationId = CurrentClassName = ''
    CurrentIsEnabled = True
    CurrentHasKeyboardFocus = CurrentIsOffscreen = False
    CurrentCanSelectMultiple = CurrentIsModal = False
    CurrentWindowInteractionState = U.WindowInteractionState_ReadyForUserInteraction
    CurrentIsSelectionRequired = True
    fields = False

    def __init__(self, uid, role, parent=None):
        self.uid, self.parent = uid, parent
        self.CurrentControlType = self.CachedControlType = getattr(U, 'UIA_'+role+'ControlTypeId')

    def GetRuntimeId(self):
        return self.uid

    def GetCachedPropertyValue(self, prop):
        assert prop == PROPS['RuntimeId']
        return self.uid

    def GetCurrentPropertyValueEx(self, prop, ignore):
        assert ignore and prop in (U.UIA_IsValuePatternAvailablePropertyId,
                                   U.UIA_IsRangeValuePatternAvailablePropertyId)
        return self.fields

    def GetCurrentPattern(self, prop):
        assert prop in (U.UIA_WindowPatternId, U.UIA_SelectionPatternId)
        return SimpleNamespace(QueryInterface=lambda _:self)


class Tree:
    def __init__(self):
        self.structure = Mock()
        self.api = Mock()
        self.api.CompareElements.side_effect = lambda a,b: a is b
        self.api.RawViewWalker.GetParentElementBuildCache.side_effect = lambda n,_:n.parent
        self.api.ElementFromPoint.side_effect = self.hit
        self._native_key = (100,)
        self.root = self._native_root = Node(self._native_key, 'Window')
        self.root.CurrentNativeWindowHandle = WIN.hwnd
        self.api.ElementFromHandle.return_value = self.root
        self._unsafe_ancestors = set()
        self.scene = Scene(WIN, 'Fixture', (GROUP, BUTTON, LIST, FIRST, SECOND, OTHER), 0.)
        self.refs = {r.uid:Node(r.uid, r.role) for r in self.scene.items}
        self.raw = list(self.refs.values())
        self.root.FindAllBuildCache = lambda *_:array(*self.raw)
        self.parent, self.button, self.listing, self.one, self.two, self.other = self.raw
        self.parent.parent = self.root
        self.other.parent = self.listing.parent = self.button.parent = self.parent
        for n in (self.one, self.two):
            n.parent = n.CurrentSelectionContainer = self.listing
        self.button.CurrentControllerFor = array(self.listing)
        self.listing.GetCurrentSelection = lambda:array(self.one)
        self.one.CurrentIsSelected = True
        self.two.CurrentIsSelected = False
        self.api.GetFocusedElement.return_value = self.button
        self.button.CurrentHasKeyboardFocus = True
        self.require_document = Mock()
        self.require_invoke = Mock()
        self.before_read = lambda:None
        self.snapshot(WIN)

    def hit(self, p):
        return next(self.refs[r.uid] for r in self.scene.items if r.role in ('Button','ListItem')
                    and r.visible and r.center == (p.x,p.y))

    def change(self, row, **kw):
        self.scene = replace(self.scene, items=tuple(
            replace(r, **kw) if r.uid == row.uid else r for r in self.scene.items))

    def show(self, visible=True):
        for r in (LIST,FIRST,SECOND):
            self.change(r, visible=visible)

    def snapshot(self, win):
        assert win == WIN
        self.before_read()
        self.scene = self._latest = replace(self.scene, captured=self.scene.captured+1.)
        for row in self.scene.items:
            self.refs[row.uid].CurrentIsOffscreen = not row.visible
        return self.scene

    def revalidate(self, row, node):
        if self.scene.by_id(row.uid) != row or self.refs[row.uid] is not node:
            raise Changed()

    def pattern(self, row, name):
        assert name == 'SelectionItem'
        return self.refs[row.uid]


def yes():
    return True


class Checks(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch('desk_actions.require_focus'))
        self.enterContext(patch.object(reveal, '_geometry', return_value=(REGION, ())))
        self.enterContext(patch.object(reveal, '_inside'))
        self.enterContext(patch.object(reveal, 'sleep'))
        self.start()

    def start(self):
        t = self.t = Tree()
        self.action = Action('invoke', BUTTON)
        self.review = ReviewWatch(t, t.scene, t.snapshot(WIN), self.action, Event())

    def watch(self):
        return reveal.RevealWatch(self.t, self.review, yes)

    def bound(self):
        ticket = self.watch()
        ticket.verify(self.t, self.t.snapshot(WIN), yes)
        ticket.bind(self.t, self.t.snapshot(WIN), self.action, self.action, yes)
        self.t.show()
        return ticket

    def disclosed(self):
        ticket = self.bound()
        result = ticket.confirm(self.t, yes, yes)
        self.assertTrue(result.verified)
        self.assertEqual(result.disclosed, (FIRST.uid, SECOND.uid))
        self.review.revoked.set()  # first review has ended
        ticket.observe(self.t, self.t.snapshot(WIN), yes)
        choice = Action('choose', result.scene.by_id(SECOND.uid))
        second = ReviewWatch(self.t, result.scene, self.t.snapshot(WIN), choice, Event())
        return ticket, second

    def consumed(self):
        ticket, second = self.disclosed()
        ticket.verify_choice(self.t, self.t.scene, second, yes)
        ticket.bind_choice(self.t, self.t.snapshot(WIN), second.action, second.action, yes)
        return ticket, second

    def selected(self):
        t = self.t
        t.change(FIRST, selected=False)
        t.change(SECOND, selected=True)
        t.one.CurrentIsSelected, t.two.CurrentIsSelected = False, True
        t.listing.GetCurrentSelection = lambda:array(t.two)

    def focus(self, node):
        self.t.button.CurrentHasKeyboardFocus = False
        node.CurrentHasKeyboardFocus = True
        self.t.api.GetFocusedElement.return_value = node

    def test_independent_reviews(self):
        ticket, second = self.disclosed()
        ticket.verify_choice(self.t, self.t.scene, second, yes)
        ticket.observe(self.t, self.t.snapshot(WIN), yes)
        ticket.bind_choice(self.t, self.t.snapshot(WIN), second.action, second.action, yes)
        self.assertTrue(self.review._used and second._used)
        self.assertGreater(self.t.require_invoke.call_count, 3)
        with self.assertRaises(Changed):
            ticket.bind_choice(self.t, self.t.snapshot(WIN), second.action, second.action, yes)

    def test_unrelated_or_missing_list(self):
        for which in ('none','two','unrelated','parent','visible','extra','missing','hidden-edit',
                      'titlebar','unknown'):
            with self.subTest(which=which), self.assertRaises(Changed):
                self.start()
                t = self.t
                if which == 'none': t.button.CurrentControllerFor = array()
                if which == 'two': t.button.CurrentControllerFor = array(t.listing, t.other)
                if which == 'unrelated': t.button.CurrentControllerFor = array(t.other)
                if which == 'parent': t.listing.parent = t.root
                if which == 'visible': t.show()
                if which == 'extra': t.raw.append(Node((19,), 'List'))
                if which == 'missing': t.raw.remove(t.listing)
                if which == 'hidden-edit': t.raw.append(Node((20,), 'Edit'))
                if which == 'titlebar': t.raw.append(Node((21,), 'TitleBar', t.root))
                if which == 'unknown': t.raw.append(Node((22,), 'Custom', t.root))
                t.snapshot(WIN)
                self.watch()

    def test_no_approval_by_value(self):
        for approval in (True, None, replace(self.action)):
            self.start()
            ticket = self.watch()
            with self.assertRaises(Changed):
                ticket.bind(self.t, self.t.snapshot(WIN), self.action, approval, yes)
            self.assertTrue(self.review.revoked.is_set())
            with self.assertRaises(Changed):
                ticket.bind(self.t, self.t.snapshot(WIN), self.action, self.action, yes)

    def test_cannot_duplicate_ticket(self):
        self.watch()
        with self.assertRaises(Changed):
            self.watch()
        self.assertTrue(self.review.revoked.is_set())

    def test_review_aba_is_terminal(self):
        ticket = self.watch()
        self.t.listing.parent = self.t.root
        with self.assertRaises(Changed):
            ticket.observe(self.t, self.t.snapshot(WIN), yes)
        self.t.listing.parent = self.t.parent
        with self.assertRaises(Changed):
            ticket.bind(self.t, self.t.snapshot(WIN), self.action, self.action, yes)

    def test_fields_on_last_read(self):
        ticket = self.watch()
        self.t.require_invoke.side_effect = Refused()
        with self.assertRaises(Refused):
            ticket.bind(self.t, self.t.snapshot(WIN), self.action, self.action, yes)

    def test_duplicate_row_label(self):
        ticket = self.bound()
        self.t.change(SECOND, name=FIRST.name)
        with self.assertRaisesRegex(Refused, 'Несколько'):
            ticket.confirm(self.t, yes, yes)

    def test_stale_review_scene_and_other_owner(self):
        ticket = self.watch()
        with self.assertRaises(Changed):
            ticket.bind(self.t, self.t.scene, self.action, self.action, yes)
        self.start()
        ticket = self.watch()
        other = Tree()
        with self.assertRaises(Changed):
            ticket.verify(other, other.scene, yes)
        self.assertTrue(self.review.revoked.is_set())

    def test_button_swap_and_popup(self):
        ticket = self.bound()
        replacement = Node(BUTTON.uid, 'Button', self.t.parent)
        replacement.CurrentControllerFor = array(self.t.listing)
        replacement.CurrentHasKeyboardFocus = True
        self.t.refs[BUTTON.uid] = self.t.raw[1] = replacement
        self.t.api.GetFocusedElement.return_value = replacement
        with self.assertRaises(Changed):
            ticket.confirm(self.t, yes, yes)
        self.start()
        ticket = self.bound()
        with patch.object(reveal, '_geometry', side_effect=Changed()), self.assertRaises(Changed):
            ticket.confirm(self.t, yes, yes)

    def test_uncertain_transition(self):
        def reselect(t):
            t.change(FIRST, selected=False)
            t.change(SECOND, selected=True)
            t.one.CurrentIsSelected, t.two.CurrentIsSelected = False, True
            t.listing.GetCurrentSelection = lambda:array(t.two)

        def substitute(t):
            new = Node(OTHER.uid, OTHER.role, t.parent)
            t.raw[-1] = t.refs[OTHER.uid] = new

        for fault in (reselect, substitute, lambda t:t.change(OTHER, toggle=1),
                      lambda t:t.change(BUTTON, name='Changed'), lambda t:t.change(SECOND, visible=False),
                      lambda t:setattr(t.button,'CurrentAutomationId','altered'), lambda t:t.raw.append(t.other),
                      lambda t:setattr(t, 'scene', replace(t.scene, private=True)),
                      lambda t:setattr(t.root,'CurrentIsModal',True),
                      lambda t:setattr(t.other,'fields',True), lambda t:setattr(t.one,'CurrentProcessId',11),
                      lambda t:setattr(t.two,'CurrentSelectionContainer',t.parent),
                      lambda t:setattr(t.listing,'GetCurrentSelection',lambda:array(t.two)),
                      lambda t:setattr(t.two,'parent',t.other),
                      lambda t:setattr(t.button,'CurrentControllerFor',array()),
                      lambda t:setattr(t.api.GetFocusedElement,'return_value',t.other),
                      lambda t:setattr(t.api.ElementFromHandle,'return_value',Node(t._native_key,'Window')),
                      lambda t:setattr(t.api.ElementFromPoint,'side_effect',lambda _:t.button)):
            self.start()
            ticket = self.bound()
            fault(self.t)
            with self.subTest(fault=fault), self.assertRaises(Changed):
                ticket.confirm(self.t, yes, yes)
            self.assertTrue(self.review.revoked.is_set())

    def test_second_proof_required(self):
        ticket = self.bound()
        changes = iter((True,False))
        self.t.before_read = lambda:self.t.show(next(changes))
        with self.assertRaises(Changed):
            ticket.confirm(self.t, yes, yes)

    def test_timeout_and_cancel(self):
        ticket = self.bound()
        self.t.show(False)
        with patch.object(reveal, 'monotonic', side_effect=(1.,1.1,3.)), self.assertRaises(Refused):
            ticket.confirm(self.t, yes, yes)
        with self.assertRaises(Changed):
            ticket.confirm(self.t, yes, yes)
        self.start()
        ticket = self.bound()
        with self.assertRaises(InterruptedError):
            ticket.confirm(self.t, yes, lambda:False)

    def test_gap_between_reviews(self):
        ticket, second = self.disclosed()
        ticket.invalidate()
        with self.assertRaises(Changed):
            ticket.verify_choice(self.t, self.t.scene, second, yes)
        self.assertFalse(getattr(second, '_used', False))

    def test_choice_confirmed_once(self):
        for move in (False, True):
            self.start()
            ticket, second = self.consumed()
            self.selected()
            if move:
                self.focus(self.t.two)
            scene = self.t.snapshot(WIN)
            result = ticket.confirm_choice(self.t, scene, yes)
            self.assertTrue(result.verified and result.changed)
            self.assertIs(result.scene, scene)
            self.assertFalse(result.disclosed or second.revoked.is_set())
            with self.assertRaises(Changed):
                ticket.confirm_choice(self.t, self.t.snapshot(WIN), yes)

    def test_confirmation_requires_sent_and_fresh(self):
        ticket, second = self.disclosed()
        ticket.verify_choice(self.t, self.t.scene, second, yes)
        self.selected()
        with self.assertRaises(Changed):
            ticket.confirm_choice(self.t, self.t.snapshot(WIN), yes)
        self.start()
        ticket, _ = self.consumed()
        with self.assertRaises(Changed):
            ticket.confirm_choice(self.t, self.t.scene, yes)
        self.start()
        ticket, _ = self.consumed()
        with self.assertRaises(Changed):
            ticket.confirm_choice(self.t, self.t.snapshot(WIN), yes)  # same old selection
        self.selected()
        with self.assertRaises(Changed):
            ticket.confirm_choice(self.t, self.t.snapshot(WIN), yes)

    def test_selection_rejects_drift(self):
        def rebind(t):
            replacement = Node(SECOND.uid, 'ListItem', t.listing)
            replacement.CurrentIsSelected = True
            replacement.CurrentSelectionContainer = t.listing
            t.refs[SECOND.uid] = t.raw[4] = t.two = replacement

        def both(t):
            t.change(FIRST, selected=True)
            t.one.CurrentIsSelected = True
            t.listing.GetCurrentSelection = lambda:array(t.one,t.two)

        for fault in (both, rebind, lambda t:t.change(OTHER,toggle=1),
                      lambda t:t.change(SECOND,box=(11,135,150,153)),
                      lambda t:t.change(FIRST,name='Another row'),
                      lambda t:setattr(t.one,'CurrentIsSelected',True),
                      lambda t:setattr(t.two,'CurrentSelectionContainer',t.parent),
                      lambda t:setattr(t.listing,'GetCurrentSelection',lambda:array(t.one)),
                      lambda t:setattr(t.two,'CurrentHasKeyboardFocus',True),
                      lambda t:setattr(t.api.GetFocusedElement,'return_value',t.two),
                      lambda t:self.focus(t.other), lambda t:self.focus(t.one),
                      lambda t:setattr(t.api.GetFocusedElement,'side_effect',[t.button,t.two]),
                      lambda t:setattr(t.button,'CurrentControllerFor',array(t.other))):
            self.start()
            ticket, review = self.consumed()
            self.selected()
            fault(self.t)
            with self.subTest(fault=fault), self.assertRaises(Changed):
                ticket.confirm_choice(self.t, self.t.snapshot(WIN), yes)
            self.assertTrue(review.revoked.is_set())

    def test_revocation_during_choice_confirmation(self):
        ticket, second = self.consumed()
        self.selected()
        def cancel_on_target(scene, item):
            if item.uid == SECOND.uid:
                second.revoked.set()
        self.t.require_document.side_effect = cancel_on_target
        with self.assertRaises(InterruptedError):
            ticket.confirm_choice(self.t, self.t.snapshot(WIN), yes)
        with self.assertRaises(Changed):
            ticket.confirm_choice(self.t, self.t.snapshot(WIN), yes)

    def test_selection_changes_during_ancestry_read(self):
        ticket, second = self.consumed()
        self.selected()
        def rebind_on_target(scene, item):
            if item.uid == SECOND.uid:
                self.t.two.CurrentSelectionContainer = self.t.parent
        self.t.require_document.side_effect = rebind_on_target
        with self.assertRaises(Changed):
            ticket.confirm_choice(self.t, self.t.snapshot(WIN), yes)
        self.assertTrue(second.revoked.is_set())

    def test_review_after_disclosure(self):
        for fault in ('old-approval','new-parent','before','selected','item','substitute','late-revoke',
                      'same-event','stale'):
            self.start()
            ticket, second = self.disclosed()
            if fault == 'before': second.before = replace(second.before)
            if fault == 'item': second.action = Action('choose', OTHER)
            if fault == 'selected': second.action = Action('choose', self.t.scene.by_id(FIRST.uid))
            if fault == 'same-event':
                self.review.revoked.clear()
                second.revoked = self.review.revoked
            with self.subTest(fault=fault), self.assertRaises(Changed):
                ticket.verify_choice(self.t, self.t.scene, second, yes)
                if fault == 'late-revoke': second.revoked.set()
                if fault == 'new-parent': self.t.listing.parent = self.t.root
                if fault == 'substitute': self.t.button.CurrentControllerFor = array(self.t.other)
                approval = self.action if fault == 'old-approval' else second.action
                now = self.t.scene if fault=='stale' else self.t.snapshot(WIN)
                ticket.bind_choice(self.t, now, second.action, approval, yes)
            self.assertTrue(second.revoked.is_set())


if __name__ == '__main__':
    unittest.main()
