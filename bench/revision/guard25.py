"""Synthetic tab handoff tests. No UI, speech device or inference."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from threats import WIN, page
from desk_access import Window
from desk_actions import Order
from desk_session import Proposal, Session


def handoff(origin, landing):
    engine = Mock()
    engine.ask.side_effect = AssertionError("Unexpected inference")
    s = Session(WIN, None, lambda: (engine, None))
    s.scene = origin
    s._begin_scope(origin)
    s._publish("Перейди на соседнюю вкладку и прокрути ниже", True, 0)
    s.draft = Proposal(s.speech, (Order("next"), Order("down")))
    s.release()
    s.flushed.set()
    access = Mock()
    refs = {i.uid: object() for i in (*origin.items, *landing.items)}

    def snapshot(*args, **kwargs):
        # Access discards every ambiguous reference, even if a duplicate
        # row is offscreen. The cached items remain in the returned scene.
        ids = [row.uid for row in s.scene.items]
        access.refs = {uid: refs[uid] for uid in ids if uid and ids.count(uid) == 1}
        return s.scene

    access.snapshot.side_effect = snapshot
    access.api.CompareElements.side_effect = lambda a, b: a is b
    calls = []
    # All observations are synthetic. Session still binds a real proposal,
    # dispatches UIA patterns to this stub and verifies each postcondition.

    def pattern(item, name):
        def select():
            calls.append(("Select", item.uid))
            s.scene = landing

        def scroll(_, percent):
            calls.append(("Scroll", item.uid))
            s.scene = replace(s.scene, items=(*s.scene.tabs, replace(item, scroll=percent)))

        if name == "SelectionItem":
            p = Mock()
            p.Select.side_effect = select
            return p
        if name == "Scroll":
            p = Mock(CurrentVerticallyScrollable=True, CurrentVerticalScrollPercent=item.scroll)
            p.SetScrollPercent.side_effect = scroll
            return p
        raise AssertionError(name)

    access.pattern.side_effect = pattern
    with patch.object(Window, "valid", return_value=True), patch("desk_actions.c"), \
            patch("desk_actions.user"), \
            patch.object(s, "_submit", side_effect=lambda work, *_: work(access)), \
            patch("desk_session.attribution_conflict", return_value=False), \
            patch("desk_session.withdrawal_conflict", return_value=False), \
            patch("desk_session.visit_goal", return_value="partial"):
        s._decide()
    return calls, s.outcome, s.message


class TabHandoff(unittest.TestCase):
    def test_arrival(self):
        calls, status, message = handoff(page(0), page(1))
        self.assertEqual(calls, [("Select", (1,)), ("Scroll", (11,))], message)
        self.assertEqual(status, "done", message)

    def test_rebound_departing_document_has_new_id(self):
        a, b = page(0), page(1)
        # Both the caption and document still identify A. The provider
        # reissued its RuntimeId, but B has become selected in the strip.
        old = replace(a.documents[0], uid=(110,))
        lagging = replace(a, items=(*b.tabs, old))
        calls, status, message = handoff(a, lagging)
        self.assertNotIn(("Scroll", old.uid), calls, (status, message))
        self.assertNotEqual(status, "done")

    def test_ambiguous_selected_id_cannot_be_a_receipt(self):
        b = page(1)
        duplicate = replace(b.selected, visible=False, name=page(2).title)
        ambiguous = replace(b, items=(duplicate, *b.items))
        calls, status, message = handoff(page(0), ambiguous)
        self.assertNotIn(("Scroll", b.documents[0].uid), calls, (status, message))
        self.assertNotEqual(status, "done")

    def test_invisible_departing_document_reappears(self):
        a, b = page(0), page(1)
        old = a.documents[0]
        origin = replace(a, items=(*a.tabs, replace(old, visible=False)))
        lagging = replace(a, items=(*b.tabs, old))
        calls, status, message = handoff(origin, lagging)
        self.assertNotIn(("Scroll", old.uid), calls, (status, message))
        self.assertNotEqual(status, "done")


if __name__ == "__main__":
    unittest.main()
