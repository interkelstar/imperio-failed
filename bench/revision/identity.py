"""Synthetic provider tests. Explicit --qt runs one disposable native Qt fixture."""
from dataclasses import replace
import sys
import unittest
from unittest.mock import Mock, patch

from desk_access import Changed, Item, Refused, Scene, Window
from desk_actions import Action, Order, execute
from desk_ground import Memory, ground


NATIVE = Window(3, 5, 'test.exe', 'Fixture')
BROWSER = Window(4, 6, 'chrome.exe', 'Chrome_WidgetWin_1')
LIST = Item((1,), 'ListItem', 'Entry', (2, 4, 58, 38), True, True, frozenset({'SelectionItem'}))
CHECK = replace(LIST, role='CheckBox', ops=frozenset({'Toggle'}), toggle=0)
TAB = replace(LIST, role='TabItem', selected=True)
OTHER = replace(TAB, uid=(2,), name='Another', box=(64, 4, 119, 38), selected=False)
DOC = Item((3,), 'Document', 'Page', (0, 40, 1000, 800), True, True,
           frozenset({'Scroll'}), scroll=5., view=25.)
TEXT = Item((4,), 'Text', 'Evidence', (40, 80, 410, 110), False, True, frozenset({'ScrollItem'}))


def scene(*rows):
    return Scene(NATIVE, 'Fixture', rows, 0)


def page(doc=DOC, text=TEXT, swapped=False):
    return Scene(BROWSER, 'Browser', (replace(TAB, selected=not swapped),
                                      replace(OTHER, selected=swapped), doc, text), 0)


class Proof(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(Window, 'valid', return_value=True))
        # No DWM wait, external UIA clients, input devices or windows.
        self.dwm = self.enterContext(patch('desk_actions.c')).windll.dwmapi
        self.access = Mock()
        self.el = Mock(CurrentFrameworkId='Qt', CurrentHasKeyboardFocus=False,
                       CurrentIsKeyboardFocusable=True)
        self.access.api.GetFocusedElement.return_value = self.el
        self.access.api.CompareElements.side_effect = lambda a, b: a is b
        self.access.refs = {LIST.uid: self.el}
        self.pattern = self.access.pattern.return_value
        self.pattern.CurrentIsSelected = True
        self.pattern.CurrentToggleState = 0
        self.pattern.CurrentVerticallyScrollable = True
        self.pattern.CurrentVerticalScrollPercent = DOC.scroll

    def dispatch(self, action, before, *following, valid=lambda: True, approved=True):
        self.access.snapshot.side_effect = [before, *following]
        return execute(self.access, before, action, valid, lambda: True, approved=approved)

    def test_select_through_uia_and_prove_focus(self):
        selected = scene(replace(LIST, selected=True))
        self.el.SetFocus.side_effect = lambda: setattr(self.el, 'CurrentHasKeyboardFocus', True)
        result = self.dispatch(Action('choose', LIST), scene(LIST), selected, selected)
        self.assertTrue(result.verified)
        self.pattern.Select.assert_called_once_with()
        self.el.SetFocus.assert_called_once_with()
        self.access.api.GetFocusedElement.assert_called()
        self.pattern.Invoke.assert_not_called()
        self.access.api.ElementFromPoint.assert_not_called()

    def test_verified_selection_without_current_focus_stops_chain(self):
        selected = scene(replace(LIST, selected=True))
        self.el.SetFocus.side_effect = lambda: setattr(self.el, 'CurrentHasKeyboardFocus', True)
        self.access.api.GetFocusedElement.return_value = Mock()
        with patch('desk_actions.monotonic', side_effect=(0, 2)):
            result = self.dispatch(Action('choose', LIST), scene(LIST), selected, selected)
        self.assertFalse(result.verified)
        self.assertIn('фокус', result.detail)
        self.pattern.Select.assert_called_once()

    def test_selection_rechecks_revocation_and_identity_before_focus(self):
        selected = scene(replace(LIST, selected=True))
        with self.assertRaises(InterruptedError):
            self.dispatch(Action('choose', LIST), scene(LIST), selected,
                          valid=lambda: not self.pattern.Select.called)
        with self.assertRaises(Changed):
            self.dispatch(Action('choose', LIST), scene(LIST), replace(selected, title='New file'))
        self.el.SetFocus.assert_not_called()

    def test_no_selection_or_focus_without_consent(self):
        with self.assertRaises(Refused):
            self.dispatch(Action('choose', LIST), scene(LIST), approved=False)
        self.pattern.Select.assert_not_called()
        self.el.SetFocus.assert_not_called()

    def test_select_never_toggles_a_dual_pattern_row(self):
        entry = replace(LIST, ops=frozenset({'Toggle', 'SelectionItem'}), toggle=0)
        with patch('desk_ground.resolve', return_value=entry):
            action = ground(None, None, lambda: True, 'select', Order('select'), scene(entry), Memory())
        self.assertEqual(action.op, 'choose')

    def test_positions_and_prior_target_do_not_disambiguate_prompt(self):
        other = replace(CHECK, uid=(2,), box=(120, 10, 180, 34))
        both = scene(CHECK, other)
        memory = Memory(target=(CHECK.uid, hash((both.surface, CHECK.role, CHECK.name))))
        with patch('desk_ground.resolve', return_value=other), self.assertRaises(Refused):
            ground(None, None, lambda: True, 'second', Order('check'), both, memory,
                   commands=(Order('check'), Order('check')), index=1)
        with self.assertRaises(Refused):
            self.dispatch(Action('toggle', CHECK, '1'), both)
        self.pattern.Toggle.assert_not_called()

    def test_changed_native_scope_or_provider_refuses_success(self):
        after = scene(replace(CHECK, toggle=1))
        for altered in (replace(after, title='Other'), replace(after, window=BROWSER),
                        replace(after, incomplete=True), replace(after, private=True)):
            with self.assertRaises(Changed):
                self.dispatch(Action('toggle', CHECK, '1'), scene(CHECK), altered)
        self.access.api.CompareElements.side_effect = lambda a, b: False
        with self.assertRaises(Changed):
            self.dispatch(Action('toggle', CHECK, '1'), scene(CHECK), after)

    def test_ordinary_native_selection_and_toggle(self):
        self.el.CurrentFrameworkId = 'Windows'
        chosen = scene(replace(LIST, selected=True))
        self.assertTrue(self.dispatch(Action('choose', LIST), scene(LIST), chosen).verified)
        self.el.SetFocus.assert_not_called()
        checked = scene(replace(CHECK, toggle=1))
        self.assertTrue(self.dispatch(Action('toggle', CHECK, '1'), scene(CHECK), checked).verified)

    def test_every_scroll_observation_stays_in_original_document(self):
        bottom = replace(DOC, scroll=100., name='Dynamic heading')
        good = page(bottom)
        self.assertTrue(self.dispatch(Action('bottom', DOC), page(), good, good).verified)
        self.dwm.DwmFlush.assert_called_once()
        for bad in (page(bottom, swapped=True), page(replace(bottom, uid=(7,)))):
            for samples in ((bad, bad), (good, bad)):
                with self.assertRaises(Changed):
                    self.dispatch(Action('bottom', DOC), page(), *samples)

    def test_reveal_and_read_reject_reused_identity_on_new_page(self):
        visible = replace(TEXT, visible=True)
        for op in ('reveal', 'inspect'):
            good = self.dispatch(Action(op, TEXT), page(), page(text=visible))
            self.assertEqual(good.detail, TEXT.name)
            for changed in (page(text=visible, swapped=True), page(replace(DOC, uid=(9,)), visible)):
                with self.assertRaises(Changed):
                    self.dispatch(Action(op, TEXT), page(), changed)
            for hidden in (replace(visible, complete_name=False), replace(visible, box=(3, 0, 10, 5))):
                with self.assertRaises(Refused):
                    self.dispatch(Action(op, hidden), page(text=hidden))


def isolated_qt():
    from pathlib import Path
    from time import sleep
    from desk_access import Access
    from desk_actions import qt_focused
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'acceptance'))
    from controller import fixture, trial_owner
    from trail import PATHS

    with trial_owner(), fixture('q', 7212) as app:
        window = Window.identify(app.hwnd)
        if window.pid != app.pid or not app.focused():
            raise RuntimeError('Fixture lost focus')
        access = Access()
        before = access.snapshot(window)
        initial = app.observe()['route']
        expected = next(key for key in PATHS if key != initial)
        rows = [item for item in before.items if item.role == 'ListItem' and
                item.name == PATHS[expected] and item.visible and item.enabled and not item.selected]
        if len(rows) != 1 or access.refs[rows[0].uid].CurrentFrameworkId != 'Qt':
            raise RuntimeError('Unexpected fixture list')
        row = rows[0]
        # Scripted approval is limited to this one disposable row.
        result = execute(access, before, Action('choose', row), app.focused, app.focused, approved=True)
        sleep(.1)
        after = access.snapshot(window)
        selected = bool(after.by_id(row.uid) and after.by_id(row.uid).selected)
        focus = qt_focused(access, access.refs[row.uid])
        current = app.observe()['route'] == expected
        print(dict(selected=selected, focused=focus, current_index=current, verified=result.verified))
        return 0 if all((selected, focus, current, result.verified)) else 1


if __name__ == '__main__':
    if sys.argv[1:] == ['--qt']:
        raise SystemExit(isolated_qt())
    unittest.main()
