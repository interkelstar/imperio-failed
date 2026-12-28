"""Inert tab provider. Exercise the real pattern lookup and reference checks."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from desk_access import Access, Changed, FocusLost, Item, Scene, Window
from desk_actions import Action, TabAnnotationChanged, annotation_changed, caption_frame, execute
from rebind import Element


WIN = Window(3, 5, 'chrome.exe', 'Chrome_WidgetWin_1')
SOURCE = Item((1,), 'TabItem', 'Alpha', (0, 0, 100, 25), True, True,
              frozenset({'SelectionItem'}), selected=True)
TARGET = replace(SOURCE, uid=(2,), name='Bravo', box=(100, 0, 200, 25), selected=False)
RIVAL = replace(TARGET, uid=(3,), name='Charlie', box=(200, 0, 300, 25))
DOC = Item((4,), 'Document', 'Alpha', (0, 30, 600, 500), True, True, frozenset())
START = Scene(WIN, 'Alpha', (SOURCE, TARGET, RIVAL, DOC), 0.)
END = replace(START, items=(replace(SOURCE, selected=False), replace(TARGET, selected=True),
                            RIVAL, replace(DOC, uid=(5,), name='Bravo')), title='Bravo')
TAGGED = replace(END, items=(END.tabs[0], replace(END.selected, name='Bravo · additional detail'),
                             RIVAL, END.documents[0]))


class Fixture:
    def __init__(self, before=START, target=TARGET, destination=END):
        self.before = self.live = before
        self.target, self.destination = target, destination
        self.valid = self.same = self.active = True
        self.arrivals = ()
        self.reads, self.events = [], []
        self.access = Access.__new__(Access)
        self.access.cache = object()
        self.access.api = Mock()
        self.access.api.CompareElements.side_effect = self.compare
        self.access.refs = {}
        self.access.snapshot = self.snapshot
        self.lookup = self.observe = self.refresh = self.reread = lambda: None

    def compare(self, a, b):
        if isinstance(b, Element):
            if len(self.reads) >= 3:
                # Post-selection identity is checked again on the final
                # full observation, independently of preflight.
                return self.same and a is self.reads[0] and b is self.reads[-1]
            self.events.append('compare')
            return self.same and a is self.reads[0] and b is self.reads[1]
        return b.source is a

    def snapshot(self, window, *, navigation=False):
        assert window == WIN and navigation == (len(self.reads) < 2)
        if self.arrivals and len(self.reads) >= 2:
            self.live = self.arrivals[len(self.reads) - 2]
        self.access.refs.clear()
        self.access.refs.update((t.uid, Element(t)) for t in self.live.tabs)
        el = self.access.refs.get(self.target.uid)
        self.reads.append(el)
        if len(self.reads) == 1:
            el.resolve = self.lookup
            el.Select.side_effect = self.select
        if len(self.reads) == 2:
            self.reread()
            el.refresh = self.refresh
        return self.live

    def issued(self):
        self.events.append('issued')
        self.observe()

    def select(self):
        self.events.append('select')
        self.live = self.destination

    def run(self, value=''):
        return execute(self.access, self.before, Action('tab', self.target, value), lambda: self.valid,
                       lambda: self.active, issued=self.issued, attempting=lambda: self.events.append('attempt'))


class StripRace(unittest.TestCase):
    def setUp(self):
        self.focus = self.enterContext(patch.object(Window, 'valid', return_value=True))

    def test_hidden_departure_cannot_change_across_the_final_read(self):
        hidden = replace(DOC, visible=False)
        start = replace(START, items=(*START.tabs, hidden))
        for final in (replace(start, items=start.tabs),
                      replace(start, items=(*start.tabs, replace(hidden, uid=(6,)))),
                      replace(start, duplicates=frozenset({hidden.uid}))):
            f = Fixture(start)
            f.observe = lambda: setattr(f, 'live', final)
            self.reject(f)

    def test_same_id_from_another_provider_is_not_a_selection_receipt(self):
        f = Fixture()
        def rebind():
            f.select()
            f.same = False
        f.observe = lambda: setattr(f.reads[0].Select, 'side_effect', rebind)
        with self.assertRaises(Changed):
            f.run()
        self.assertEqual(f.events.count('select'), 1)

    def test_a_filtered_duplicate_on_arrival_invalidates_the_receipt(self):
        f = Fixture(destination=replace(END, duplicates=frozenset({TARGET.uid})))
        with self.assertRaises(Changed):
            f.run()
        self.assertEqual(f.events.count('select'), 1)

    def test_departing_document_identity_is_fixed_from_grounding_through_final_read(self):
        swapped = replace(START,items=(*START.tabs,replace(DOC,uid=(99,))))
        child = replace(DOC,uid=(9,),box=(10,60,30,80))
        nested = replace(START,items=(*START.items,child))
        for value in ('','history','after-scroll'):
            for change in (swapped,nested):
                with self.subTest(value=value,change=change.documents):
                    f = Fixture()
                    f.live = change
                    with self.assertRaises(Changed):
                        f.run(value)
                    self.assertFalse(f.events)
                    f = Fixture()
                    f.observe = lambda: setattr(f,'live',change)
                    self.reject(f,value=value)

    def test_creation_rechecks_departing_catalog_after_observer_without_real_input(self):
        swapped = replace(START,items=(*START.tabs,replace(DOC,uid=(99,))))
        with patch('desk_actions.new_tab') as send:
            for final in (swapped,replace(START,private=True),
                          replace(START,items=(SOURCE,TARGET,DOC))):
                access = Mock()
                access.snapshot.side_effect = (START,final)
                with self.assertRaises(Changed):
                    execute(access,START,Action('new'),lambda:True,lambda:True)
                send.assert_not_called()
                self.assertEqual(access.snapshot.call_count,2)

    def reject(self, fixture, reason=Changed, value=''):
        with self.assertRaises(reason) as error:
            fixture.run(value)
        self.assertNotIsInstance(error.exception, TabAnnotationChanged)
        self.assertIn('issued', fixture.events)
        self.assertNotIn('attempt', fixture.events)
        for el in fixture.reads:
            el.Select.assert_not_called()

    def test_unchanged_strip_rebinds_proxies_but_calls_the_original_pattern_once(self):
        f = Fixture()
        result = f.run()
        self.assertTrue(result.verified)
        self.assertEqual(result.scene, END)
        self.assertEqual(f.events, ['issued', 'compare', 'attempt', 'select'])
        self.assertEqual(len(f.reads), 3)
        f.reads[0].Select.assert_called_once_with()
        f.reads[1].Select.assert_not_called()

    def test_other_tab_can_take_focus_during_pattern_lookup(self):
        f = Fixture()
        moved = replace(START, items=(replace(SOURCE, selected=False), TARGET,
                                      replace(RIVAL, selected=True), DOC))
        f.lookup = lambda: setattr(f, 'live', moved)
        self.reject(f)

    def test_selected_document_can_precede_the_window_title(self):
        for final in (END, START, replace(END,private=True), replace(END,items=(
                *END.tabs,replace(END.documents[0],uid=(99,))))):
            with self.subTest(state=final):
                f = Fixture()
                def lag(window, *, navigation=False):
                    observed = f.snapshot(window,navigation=navigation)
                    if len(f.reads)==3:
                        f.live = final
                        return replace(observed,title='Loading')
                    return observed
                f.access.snapshot = lag
                if final == END:
                    self.assertEqual(f.run().scene,END)
                else:
                    with self.assertRaises(Changed):
                        f.run()
                self.assertEqual(f.events.count('attempt'),1)
                self.assertEqual(f.events.count('select'),1)
                self.assertEqual(len(f.reads), 5 if final == END else 4)

    def test_only_a_lagging_caption_needs_a_settled_catalog_for_the_next_step(self):
        for first, last in ((END, TAGGED), (TAGGED, END), (END, END)):
            with self.subTest(first=first.selected.name, last=last.selected.name):
                f = Fixture()
                fresh = replace(last, captured=2.)
                f.arrivals = (replace(first, title='Loading'), first, fresh)
                with patch('desk_actions.sleep') as wait:
                    result = f.run()
                wait.assert_not_called()
                self.assertIs(result.scene, fresh)
                self.assertEqual(f.events, ['issued', 'compare', 'attempt', 'select'])
                self.assertEqual(len(f.reads), 5)
                f.reads[0].Select.assert_called_once_with()

    def test_selected_annotation_and_native_caption_can_land_together(self):
        for first, last in ((END, TAGGED), (TAGGED, END)):
            pending = replace(first, title='Loading')
            self.assertFalse(annotation_changed(pending, last))
            f = Fixture()
            f.arrivals = (pending, last, last)
            self.assertIs(f.run().scene, last)
            self.assertEqual(f.events.count('select'), 1)

    def test_caption_settlement_cannot_hide_ambiguity_or_another_change(self):
        pending = replace(END, title='Loading')
        for changed in (
                replace(TAGGED, duplicates=frozenset({TARGET.uid})),
                replace(TAGGED, duplicates=frozenset({END.documents[0].uid})),
                replace(TAGGED, items=(*TAGGED.tabs, replace(END.documents[0], uid=(8,)))),
                replace(TAGGED, items=(*TAGGED.tabs[:2], replace(RIVAL, name='Changed'), TAGGED.documents[0])),
                replace(TAGGED, items=(*TAGGED.tabs[:1], replace(TAGGED.selected, name='Bravocado'),
                                       RIVAL, TAGGED.documents[0]))):
            f = Fixture()
            f.arrivals = (pending, changed, TAGGED)
            with self.assertRaises(Changed):
                f.run()
            self.assertEqual(f.events.count('select'), 1)

    def test_browser_can_frame_the_exact_caption_without_renaming_a_competitor(self):
        for label in ('Status "Bravo" (31%)','«Bravo» · background task','Title 「Bravo」'):
            wrapped = replace(END, items=tuple(
                replace(i, name=label) if i is END.selected else i for i in END.items))
            self.assertTrue(annotation_changed(END, wrapped))
            self.assertTrue(annotation_changed(wrapped, END))
            f = Fixture()
            f.arrivals = (replace(wrapped, title='Loading'), wrapped, END)
            self.assertIs(f.run().scene, END)
            self.assertEqual(len(f.reads),5)
            f = Fixture(wrapped,wrapped.tabs[0],START)
            f.live = END
            with self.assertRaises(TabAnnotationChanged):
                f.run()
            self.assertEqual(f.events,[])
        for label in ('Other Bravo','Other "Bravo II"','Other «Bravo"','"Bravo" or "Bravo"','xBravo'):
            self.assertIsNone(caption_frame(label,'Bravo'))
            mismatch = replace(END,items=tuple(
                replace(i,name=label) if i is END.selected else i for i in END.items))
            self.assertFalse(annotation_changed(END,mismatch))

    def test_immediate_return_uses_the_new_snapshot_without_bypassing_preflight(self):
        previous = Fixture()
        previous.arrivals = (replace(END, title='Loading'), END, TAGGED)
        arrived = previous.run().scene
        for before in (END, arrived):
            f = Fixture(before, before.tabs[0], START)
            f.live = TAGGED
            if before is END:
                # The stale scene from the previous behavior still refuses.
                with self.assertRaises(TabAnnotationChanged):
                    f.run()
                self.assertEqual(f.events, [])
                continue
            self.assertIs(f.run().scene, START)
            self.assertEqual(f.events, ['issued', 'compare', 'attempt', 'select'])
            self.assertEqual(len(f.reads), 3)
        self.assertIs(arrived, TAGGED)

    def test_settling_does_not_restart_the_caption_deadline(self):
        f = Fixture()
        f.arrivals = (replace(END, title='Loading'), END)
        with patch('desk_actions.monotonic', side_effect=(0., 0., .66)):
            with self.assertRaises(Changed):
                f.run()
        self.assertEqual(f.events, ['issued', 'compare', 'attempt', 'select'])
        self.assertEqual(len(f.reads), 4)

    def test_a_late_annotation_cannot_hide_a_different_choice_or_document(self):
        old, selected, rival, doc = TAGGED.items
        for changed in (
                replace(TAGGED, items=(old, replace(selected, uid=(7,)), rival, doc)),
                replace(TAGGED, items=(old, replace(selected, name='Different'), rival, doc)),
                replace(TAGGED, items=(old, replace(selected, complete_name=False), rival, doc)),
                replace(TAGGED, items=(old, selected, replace(rival, name=selected.name), doc)),
                replace(TAGGED, items=(old, selected, doc)),
                replace(TAGGED, items=(old, selected, rival, replace(doc, uid=(8,)))),
                replace(END, items=(*END.tabs, replace(doc, name='Renamed'))),
                replace(END, title='Loading'), replace(END, window=replace(WIN, pid=6)),
                replace(END, private=True), replace(END, incomplete=True), START):
            with self.subTest(changed=changed):
                f = Fixture()
                f.arrivals = (replace(END, title='Loading'), END, changed)
                with self.assertRaises(Changed) as error:
                    f.run()
                self.assertNotIsInstance(error.exception, TabAnnotationChanged)
                self.assertEqual(f.events, ['issued', 'compare', 'attempt', 'select'])
                self.assertEqual(len(f.reads), 5)

    def test_focus_and_cancellation_during_the_settling_read(self):
        for failure in (FocusLost, InterruptedError):
            with self.subTest(failure=failure):
                f = Fixture()
                f.arrivals = (replace(END, title='Loading'), END, TAGGED)
                def interrupt(*args, **kwargs):
                    frame = f.snapshot(*args, **kwargs)
                    if len(f.reads) == 5:
                        if failure is FocusLost:
                            self.focus.return_value = False
                        else:
                            f.active = False
                    return frame
                f.access.snapshot = interrupt
                with self.assertRaises(failure):
                    f.run()
                self.focus.return_value = True
                self.assertEqual(f.events, ['issued', 'compare', 'attempt', 'select'])

    def test_truncated_rival_at_first_read_cannot_inherit_a_complete_label(self):
        rival = replace(RIVAL, name='C' * 150)
        before = replace(START, items=(SOURCE, TARGET, rival, DOC))
        f = Fixture()
        f.live = replace(before, items=(SOURCE, TARGET, replace(rival, complete_name=False), DOC))
        with self.assertRaises(Changed):
            execute(f.access, before, Action('tab', TARGET), lambda: True, lambda: True, issued=f.issued)
        self.assertEqual(f.events, [])
        self.assertEqual(len(f.reads), 1)
        f.reads[0].Select.assert_not_called()

    def test_already_selected_still_uses_one_full_snapshot_and_no_pattern(self):
        access = Mock()
        access.snapshot.return_value = START
        result = execute(access, START, Action('tab', SOURCE), lambda: True, lambda: True)
        self.assertFalse(result.changed)
        access.snapshot.assert_called_once_with(WIN)
        access.pattern.assert_not_called()

    def test_other_candidates_and_source_are_pinned_after_the_observer(self):
        for changed in (
                replace(START, items=(SOURCE, TARGET, replace(RIVAL, name=TARGET.name), DOC)),
                replace(START, items=(SOURCE, TARGET, replace(RIVAL, complete_name=False), DOC)),
                replace(START, items=(SOURCE, TARGET, DOC)),
                replace(START, items=(SOURCE, TARGET, RIVAL, replace(DOC, uid=(8,)))),
                replace(START, items=(replace(SOURCE, name='Alpha updated'), TARGET, RIVAL, DOC)),
                replace(START, private=True), replace(START, incomplete=True)):
            for value in ('', 'history', 'after-scroll'):
                with self.subTest(scene=changed, value=value):
                    f = Fixture()
                    f.observe = lambda: setattr(f, 'live', changed)
                    self.reject(f, value=value)

    def test_replacement_or_missing_reference_cannot_inherit_the_pattern(self):
        for missing in (True, False):
            with self.subTest(missing=missing):
                f = Fixture()
                if missing:
                    f.reread = lambda: f.access.refs.pop(TARGET.uid)
                else:
                    f.same = False
                self.reject(f)

    def test_revalidate_both_the_original_and_refreshed_element(self):
        for stage in ('observe', 'refresh'):
            with self.subTest(stage=stage):
                f = Fixture()
                setattr(f, stage, lambda: setattr(f.reads[-1], 'item', replace(TARGET, enabled=False)))
                self.reject(f)

    def test_focus_loss_and_speech_revocation_at_last_read(self):
        for stage in ('reread', 'refresh'):
            with self.subTest(stage=stage):
                f = Fixture()
                setattr(f, stage, lambda: setattr(f, 'valid', False))
                self.reject(f, InterruptedError)
                f = Fixture()
                setattr(f, stage, lambda: setattr(self.focus, 'return_value', False))
                self.reject(f, FocusLost)
                self.focus.return_value = True

    def test_failure_after_an_attempt_is_never_replayed(self):
        f = Fixture()
        f.observe = lambda: setattr(f.reads[0].Select, 'side_effect', Changed())
        with self.assertRaises(Changed):
            f.run()
        self.assertEqual(f.events, ['issued', 'compare', 'attempt'])
        f.reads[0].Select.assert_called_once_with()
        self.assertEqual(len(f.reads), 2)


if __name__ == '__main__':
    unittest.main()
