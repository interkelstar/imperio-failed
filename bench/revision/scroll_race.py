"""Only cached, synthetic UIA objects. Never send input or query the desktop."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from desk_access import Access, Changed, FocusLost, Item, PROPS, Refused, Scene, Window
from desk_actions import Action, SCROLLS, execute
from desk_ground import Memory
from rebind import Element


WIN = Window(3, 5, 'chrome.exe', 'Chrome_WidgetWin_1')
TAB = Item((1,), 'TabItem', 'A', (0, 0, 100, 25), True, True,
           frozenset({'SelectionItem'}), selected=True)
RIVAL = replace(TAB, uid=(2,), name='B', box=(100, 0, 200, 25), selected=False)
DOC = Item((3,), 'Document', 'A', (0, 35, 800, 635), True, True, frozenset({'Scroll'}),
           scroll=50., view=20.)
FACT = Item((4,), 'Text', 'Blue', (5, 65, 700, 85), True, True, frozenset())
OTHER = replace(FACT, uid=(5,), name='Red', box=(5, 95, 700, 115))
START = Scene(WIN, 'A', (TAB, RIVAL, DOC, FACT, OTHER), 0.)
NATIVE = Scene(Window(7, 9, 'example.exe', 'Example'), 'List',
               (replace(DOC, role='Pane'),), 0.)
# At 20% viewport size the movable range spans four screens.
EXPECTED = {'up': 39., 'down': 61., 'pageup': 28.75, 'pagedown': 71.25, 'top': 0., 'bottom': 100.}


def change(scene, item, **attrs):
    return replace(scene, items=tuple(replace(i, **attrs) if i.uid == item.uid else i
                                     for i in scene.items))


class ScrollElement(Element):
    CurrentVerticallyScrollable = property(lambda self: self.item.scroll >= 0)
    CurrentVerticalScrollPercent = property(lambda self: self.item.scroll)

    def BuildUpdatedCache(self, request):
        result = super().BuildUpdatedCache(request)
        props = {PROPS['ScrollVerticallyScrollable']: self.CurrentVerticallyScrollable,
                 PROPS['ScrollVerticalScrollPercent']: self.item.scroll,
                 PROPS['ScrollVerticalViewSize']: self.item.view}
        lookup = result.GetCachedPropertyValue
        result.GetCachedPropertyValue = lambda key: props[key] if key in props else lookup(key)
        return result


class Fixture:
    """A retained ScrollPattern can survive a catalog or provider replacement."""
    def __init__(self, before=START):
        self.before = self.live = before
        self.valid = self.same = True
        self.events, self.reads, self.elements = [], [], []
        self.access = Access.__new__(Access)
        self.access.cache = object()
        self.access.api = Mock()
        self.access.api.CompareElements.side_effect = self.compare
        self.access.refs = {}
        self.tab = object()
        self.access.snapshot = self.snapshot
        self.observe = self.lookup = self.reread = self.refresh = lambda: None
        self.effect = lambda target: change(self.live, DOC, scroll=target)

    def compare(self, a, b):
        if a is self.tab and getattr(b, 'source', None) is a:
            return True
        if a is self.tab or b is self.tab:
            return a is b
        if isinstance(b, ScrollElement):
            self.events.append('compare')
            return self.same and a is self.elements[0] and b is self.elements[-1]
        self.events.append('validate-original' if a is self.elements[0] else 'validate-fresh')
        return b.source is a

    def snapshot(self, window, *, navigation=False):
        assert window == self.before.window
        self.reads.append(navigation)
        self.events.append('read')
        self.access.refs.clear()
        if self.live.selected:
            self.access.refs[self.live.selected.uid] = self.tab
        el = ScrollElement(self.live.by_id(DOC.uid))
        el.SetScrollPercent = Mock(side_effect=self.move)
        self.elements.append(el)
        if el.item:
            self.access.refs[DOC.uid] = el
        if len(self.reads) == 1:
            el.resolve = self.lookup
        if len(self.reads) == 2:
            self.reread()
            el.refresh = self.refresh
        if navigation:
            return replace(self.live, items=tuple(i for i in self.live.items if i.role != 'Text'))
        return self.live

    def issued(self):
        self.events.append('issued')
        self.observe()

    def move(self, horizontal, vertical):
        self.events.append('set')
        self.live = self.effect(vertical)

    def run(self, op='down', value=''):
        return execute(self.access, self.before, Action(op, self.before.scrollable, value),
                       lambda: self.valid, lambda: True, issued=self.issued,
                       attempting=lambda: self.events.append('attempt'))


class ScrollRace(unittest.TestCase):
    def setUp(self):
        self.focus = self.enterContext(patch.object(Window, 'valid', return_value=True))
        self.flush = self.enterContext(patch('desk_actions.c')).windll.dwmapi.DwmFlush
        # Simulate provider timeouts without wall time or Windows synchronization.
        timer = self.enterContext(patch('desk_actions.monotonic', return_value=0.))
        def advance(_):
            timer.return_value += 2.
        self.enterContext(patch('desk_actions.sleep', side_effect=advance))

    def reject(self, f, value='', reason=Changed, op='down'):
        with self.assertRaises(reason):
            f.run(op, value)
        self.assertIn('issued', f.events)
        self.assertNotIn('attempt', f.events)
        for el in f.elements:
            el.SetScrollPercent.assert_not_called()

    def sent_once(self, f, op):
        self.assertEqual(f.events.count('attempt'), 1)
        self.assertEqual(f.events.count('set'), 1)
        f.elements[0].SetScrollPercent.assert_called_once_with(-1., EXPECTED[op])
        for el in f.elements[1:]:
            el.SetScrollPercent.assert_not_called()

    def test_all_movements_pin_the_original_provider_and_confirm_the_painted_effect(self):
        self.assertEqual(set(SCROLLS), set(EXPECTED))
        for op, percent in EXPECTED.items():
            for value in ('', 'source-check', 'arrival-check'):
                with self.subTest(op=op, value=value):
                    f = Fixture()
                    result = f.run(op, value)
                    brief = value != 'arrival-check'
                    self.assertEqual(f.reads, [brief, brief, False, False])
                    self.assertLess(f.events.index('issued'), f.events.index('read', 1))
                    for check in ('compare', 'validate-original', 'validate-fresh'):
                        self.assertLess(f.events.index(check), f.events.index('attempt'))
                    self.sent_once(f, op)
                    self.assertTrue(result.verified and result.changed)
                    self.assertEqual(result.scene, change(START, DOC, scroll=percent))

    def test_native_scroll_uses_two_full_preflights(self):
        f = Fixture(NATIVE)
        result = f.run('up')
        self.assertEqual(f.reads, [False, False, False])
        self.assertEqual(result.scene.scrollable.scroll, EXPECTED['up'])
        self.sent_once(f, 'up')
        self.flush.assert_not_called()

    def test_noop_at_boundary_does_not_acquire_or_send_a_pattern(self):
        f = Fixture(change(START, DOC, scroll=100.))
        f.lookup = lambda: self.fail('No pattern needed')
        self.assertFalse(f.run('bottom').changed)
        self.assertEqual(f.events, ['read'])
        self.assertEqual(f.reads, [False])

    def test_selection_can_move_while_the_same_scroll_object_remains_live(self):
        moved = change(change(START, TAB, selected=False), RIVAL, selected=True)
        for stage in ('lookup', 'observe'):
            for op in SCROLLS:
                with self.subTest(stage=stage, op=op):
                    f = Fixture()
                    setattr(f, stage, lambda: setattr(f, 'live', moved))
                    self.reject(f, op=op)

    def test_source_and_arrival_recheck_rivals_after_issued(self):
        for value in ('source-check', 'arrival-check'):
            for rival in (replace(RIVAL, name='New'), replace(RIVAL, complete_name=False),
                          replace(RIVAL, uid=(8,))):
                with self.subTest(value=value, rival=rival):
                    f = Fixture()
                    f.observe = lambda: setattr(f, 'live', replace(START, items=(TAB, rival, DOC, FACT, OTHER)))
                    self.reject(f, value)

    def test_arrival_also_depends_on_the_other_visible_evidence(self):
        for changed in (change(START, OTHER, name='Blue'), change(START, OTHER, uid=(9,)),
                        replace(START, items=(TAB, RIVAL, DOC, FACT))):
            with self.subTest(changed=changed):
                f = Fixture()
                f.observe = lambda: setattr(f, 'live', changed)
                self.reject(f, 'arrival-check')

    def test_positional_visit_may_gain_status_during_either_full_read(self):
        tagged = change(START, TAB, name='A - Resource status')
        for stage in ('before', 'lookup', 'observe'):
            f = Fixture()
            f.tab = Element(TAB)
            def annotate():
                f.live = tagged
                f.tab.item = tagged.selected
            if stage == 'before':
                annotate()
            else:
                setattr(f, stage, annotate)
            self.assertTrue(f.run('bottom', 'position-check').verified)
            self.assertEqual(f.reads, [False]*4)
            self.sent_once(f, 'bottom')
        for mode in ('source-check', 'arrival-check', ''):
            f = Fixture()
            f.observe = lambda: setattr(f, 'live', tagged)
            self.reject(f, mode)

    def test_status_cannot_mask_changed_content_provider_or_catalog(self):
        tagged = change(START, TAB, name='A - Resource status')
        for frame in (change(tagged, TAB, name='Another'), change(tagged, TAB, complete_name=False),
                      change(tagged, RIVAL, name='New'), change(tagged, RIVAL, name='A'),
                      change(tagged, OTHER, name='Green'), change(tagged, FACT, visible=False),
                      replace(tagged,title='Another'), change(tagged, DOC, name='Replaced'),
                      change(tagged, DOC, scroll=4.), replace(tagged, private=True),
                      replace(tagged, items=(*tagged.items,replace(DOC, uid=(8,), visible=False)))):
            f = Fixture()
            f.tab = Element(frame.selected)
            f.observe = lambda: setattr(f, 'live', frame)
            self.reject(f, 'position-check')
        for same in (True, False):
            f = Fixture()
            f.tab = Element(TAB)
            def swap():
                f.live = tagged
                if not same:
                    f.tab = Element(tagged.selected)
            f.observe = swap
            self.reject(f, 'position-check')

    def test_tab_refresh_requires_the_exact_new_row_and_another_full_check(self):
        tagged = change(START, TAB, name='A - Resource status')
        for last in (tagged, START, change(tagged, TAB, name='A - Other'),
                     change(tagged, RIVAL, name='New'), change(tagged, OTHER, visible=False)):
            f = Fixture()
            f.tab = Element(TAB)
            def refresh():
                f.tab.item = tagged.selected
                f.live = last
            f.tab.refresh = refresh
            if last == tagged:
                self.assertTrue(f.run('top','position-check').verified)
                self.assertEqual(f.reads, [False]*5)
                self.sent_once(f, 'top')
            else:
                self.reject(f, 'position-check')

    def test_returning_scroll_provider_does_not_cover_a_replacement(self):
        tagged = change(START,TAB,name='A - Resource status')
        f = Fixture()
        f.tab = Element(TAB)
        def refresh():
            f.tab.item = tagged.selected
            f.live = tagged
        f.tab.refresh = refresh
        def compare(a, b):
            if isinstance(b, ScrollElement) and b is f.elements[1]:
                return False
            return f.compare(a,b)
        f.access.api.CompareElements.side_effect = compare
        self.reject(f, 'position-check')
        self.assertEqual(len(f.reads), 2)

    def test_status_collision_after_case_and_punctuation_normalization(self):
        rival = change(START, RIVAL, name='a resource STATUS')
        tagged = change(rival, TAB, name='A - Resource status')
        for stage in ('before', 'observe', 'refresh'):
            f = Fixture(rival)
            f.tab = Element(TAB)
            def annotate():
                f.tab.item = tagged.selected
                f.live = tagged
            if stage == 'before':
                annotate()
                with self.assertRaises(Changed):
                    f.run('down','position-check')
                self.assertNotIn('attempt', f.events)
            else:
                setattr(f.tab if stage == 'refresh' else f, stage, annotate)
                self.reject(f, 'position-check')

    def test_viewport_and_exact_target_are_still_current(self):
        for changed in (change(START, DOC, name='A new document label'),
                        change(START, DOC, scroll=51.), change(START, DOC, view=15.),
                        change(START, DOC, box=(0, 35, 801, 635)), change(START, DOC, uid=(11,)),
                        replace(START, private=True), replace(START, incomplete=True)):
            with self.subTest(changed=changed):
                f = Fixture()
                f.observe = lambda: setattr(f, 'live', changed)
                self.reject(f, reason=Refused)

    def test_same_uid_cannot_mask_a_missing_or_different_provider(self):
        for missing in (True, False):
            with self.subTest(missing=missing):
                f = Fixture()
                if missing:
                    f.reread = lambda: f.access.refs.pop(DOC.uid)
                else:
                    f.observe = lambda: setattr(f, 'same', False)
                self.reject(f)

    def test_tab_provider_cannot_be_replaced_during_scroll_lookup(self):
        for missing in (True, False):
            f = Fixture()
            f.lookup = lambda: setattr(f, 'tab', None if missing else object())
            self.reject(f)

    def test_scrollable_chrome_or_frame_is_not_the_addressed_page(self):
        browser = change(START, DOC, scroll=-1., view=0., ops=frozenset())
        for role in ('Document', 'Pane', 'List'):
            other = replace(DOC, role=role, uid=(11,), box=(10, 55, 600, 500))
            self.assertIsNone(replace(browser, items=(*browser.items, other)).scrollable)

    def test_a_fresh_gesture_cannot_scroll_a_tree_from_another_visible_tab(self):
        swapped = change(change(START,TAB,selected=False),RIVAL,selected=True)
        for scene in (swapped, replace(swapped, title=RIVAL.name), replace(swapped, title='Browser')):
            f = Fixture(scene)
            with self.assertRaises(Changed):
                f.run()
            self.assertNotIn('attempt',f.events)
            self.assertIsNone(Memory().document(scene))
            for op in ('inspect','reveal'):
                access = Mock()
                access.snapshot.return_value = scene
                with self.assertRaises(Changed):
                    execute(access,scene,Action(op,FACT),lambda:True,lambda:True)
                access.pattern.assert_not_called()

    def test_generic_frame_rival_needs_a_complete_document_name(self):
        generic = replace(START, title='Browser')
        for label in ('A', 'A — status', 'Tab «A»'):
            self.assertIsNone(Memory().document(change(generic, RIVAL, name=label)))
        self.assertEqual(Memory().document(change(generic, RIVAL, name='Archive')), DOC.uid)

    def test_an_unresolved_browser_strip_is_not_a_tabless_window(self):
        for field in (True,False):
            scene = change(change(START,TAB,selected=field),RIVAL,selected=field)
            self.assertIsNone(scene.selected)
            self.assertTrue(scene.unresolved_strip)
            f = Fixture(scene)
            with self.assertRaises(Changed):
                f.run()
            self.assertNotIn('attempt',f.events)
        self.assertFalse(replace(START,items=(DOC,FACT)).unresolved_strip)

    def test_provider_can_rebind_during_either_cache_refresh(self):
        for index in (0, 1):
            with self.subTest(index=index):
                f = Fixture()
                mutate = lambda: setattr(f.elements[index], 'item', replace(DOC, scroll=42.))
                if index:
                    f.refresh = mutate
                else:
                    f.observe = mutate
                self.reject(f)

    def test_revision_and_focus_still_guard_the_last_read(self):
        for stage in ('observe', 'reread', 'refresh'):
            with self.subTest(stage=stage):
                f = Fixture()
                setattr(f, stage, lambda: setattr(f, 'valid', False))
                self.reject(f, reason=InterruptedError)
                f = Fixture()
                setattr(f, stage, lambda: setattr(self.focus, 'return_value', False))
                self.reject(f, reason=FocusLost)
                self.focus.return_value = True

    def test_ignored_partial_or_failed_effect_never_repeats(self):
        for outcome in ('ignored', 'partial', 'exception', 'changed-source'):
            with self.subTest(outcome=outcome):
                f = Fixture()
                def effect(target):
                    if outcome == 'exception':
                        raise Changed()
                    if outcome == 'changed-source':
                        return change(change(START, DOC, scroll=target), TAB, selected=False)
                    return change(START, DOC, scroll=50. if outcome == 'ignored' else 55.)
                f.effect = effect
                with self.assertRaises(Refused):
                    f.run()
                self.sent_once(f, 'down')


if __name__ == '__main__':
    unittest.main()
