"""Synthetic provider changes after the dispatch observer, without OS input or UIA.

Baseline d40768b: the unchanged control and 20 refusal cases passed.
Both late annotation directions raised Changed at recheck_departure before
a native attempt. Keep the two positive cases red until the runtime fixes it.
"""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

from desk_access import Access, Changed, Window
from desk_actions import Action, Order, Result, annotation_changed, execute
from desk_ground import Memory, ground

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scroll_race import DOC, RIVAL, START, TAB, ScrollElement, change


THIRD = replace(RIVAL, uid=(8,), name='C', box=(200, 0, 300, 25))
BEFORE = replace(START, items=(TAB, RIVAL, THIRD, DOC))
SCROLLED = change(BEFORE, DOC, scroll=100.)
ANNOTATED = change(SCROLLED, TAB, name='Status «A» (active)')


class Strip:
    """Hold the original SelectionItem through a fresh catalog read."""

    def __init__(self, base=SCROLLED, late=ANNOTATED):
        self.before = self.scene = base
        self.late = late
        self.events = []
        self.valid = True
        self.swap = None
        self.cancel_on_read = False
        self.providers = {}
        self.access = Access.__new__(Access)
        self.access.cache = object()
        self.access.snapshot = self.snapshot
        self.access.api = Mock()
        self.access.api.CompareElements.side_effect = self.compare
        self.memory = Memory()
        self.memory.remember(BEFORE, Order('bottom'), Result(base),
                             Action('bottom', BEFORE.scrollable))

    @staticmethod
    def compare(first, second):
        return first.provider is getattr(second, 'source', second).provider

    def snapshot(self, window, *, navigation=False):
        if window != self.before.window:
            raise AssertionError('Unexpected window')
        self.events.append('strip' if navigation else 'full')
        self.access.refs = {}
        for row in self.scene.items:
            element = ScrollElement(row)
            element.provider = self.providers.setdefault(row.uid, object())
            element.resolve = lambda: self.events.append('resolve')
            element.Select.side_effect = lambda uid=row.uid: self.select(uid)
            self.access.refs[row.uid] = element
        if self.cancel_on_read and 'issued' in self.events:
            self.valid = False
        return self.scene

    def issued(self):
        self.events.append('issued')
        self.scene = self.late
        if self.swap:
            self.providers[self.swap] = object()

    def select(self, uid):
        self.events.append(('select', uid))
        current = change(self.scene, TAB, selected=False)
        current = change(current, RIVAL, selected=True)
        self.scene = replace(change(current, DOC, uid=(42,), name='B', scroll=0.),
                             title='B — Browser')

    def run(self, value=None):
        order = Order('next')
        action = ground(None, None, lambda: self.valid, '', order, self.before, self.memory,
                        commands=(order,))
        if action != Action('tab', RIVAL, 'after-scroll'):
            raise AssertionError('Unexpected positional grounding')
        if value is not None:
            action = replace(action, value=value)
        return execute(self.access, self.before, action, lambda: self.valid, lambda: True,
                       issued=self.issued, attempting=lambda: self.events.append('attempt'))


class LateCaption(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(Window, 'valid', return_value=True))

    def moved(self, strip):
        result = strip.run()
        self.assertTrue(result.verified and result.changed)
        self.assertEqual(result.scene.selected, replace(RIVAL, selected=True))
        self.assertEqual(strip.events, ['strip', 'resolve', 'issued', 'strip',
                                        'attempt', ('select', RIVAL.uid), 'full'])

    def refused(self, strip, *, value=None, reason=Changed):
        with self.assertRaises(reason):
            strip.run(value)
        self.assertEqual(strip.events, ['strip', 'resolve', 'issued', 'strip'])

    def test_unchanged_control(self):
        self.moved(Strip(late=SCROLLED))

    def test_late_active_annotation_both_directions(self):
        for before, late in ((SCROLLED, ANNOTATED), (ANNOTATED, SCROLLED)):
            with self.subTest(adding=before == SCROLLED):
                self.assertTrue(annotation_changed(before, late))
                self.moved(Strip(before, late))

    def test_named_and_history_are_not_positional_after_scroll(self):
        for value in ('', 'history'):
            with self.subTest(value=value):
                self.refused(Strip(), value=value)

    def test_identical_runtime_id_does_not_transfer_provider_authority(self):
        for row in (TAB, RIVAL, DOC):
            with self.subTest(role=row.name):
                strip = Strip()
                strip.swap = row.uid
                self.refused(strip)

    def test_cancellation_inside_last_read(self):
        strip = Strip()
        strip.cancel_on_read = True
        self.refused(strip, reason=InterruptedError)

    def test_any_other_change_still_refuses_before_native_attempt(self):
        a = ANNOTATED
        alternatives = {
            'active identity': change(a, TAB, uid=(91,)),
            'active name': change(a, TAB, name='Another document'),
            'active truncated': change(a, TAB, complete_name=False),
            'active geometry': change(a, TAB, box=(0, 0, 90, 25)),
            'target': change(a, RIVAL, name='Other'),
            'competitor': change(a, THIRD, name='Other'),
            'selection': change(change(a, TAB, selected=False), THIRD, selected=True),
            'document identity': change(a, DOC, uid=(90,)),
            'document name': change(a, DOC, name='New'),
            'document position': change(a, DOC, scroll=90.),
            'extra hidden tree': replace(a, items=(*a.items, replace(DOC, uid=(92,), visible=False))),
            'frame': replace(a, title='A — Different'),
            'ambiguous': replace(a, duplicates=frozenset({TAB.uid})),
            'private': replace(a, private=True),
            'incomplete': replace(a, incomplete=True),
        }
        for kind, late in alternatives.items():
            with self.subTest(kind=kind):
                self.refused(Strip(late=late))


if __name__ == '__main__':
    unittest.main()
