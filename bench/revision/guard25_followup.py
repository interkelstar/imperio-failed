"""Verify the document that actually receives Scroll, using inert UIA snapshots."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from threats import WIN, page
from desk_access import Changed, Window
from desk_actions import Order
from desk_session import Proposal, Session


def gesture(origin, words, ops, landings=(), *, memory=None, replace_tab=False, pending=False):
    """Run the actual planner handoff, dispatch guards and postconditions."""
    engine = Mock()
    engine.ask.side_effect = AssertionError('Unexpected inference')
    s = Session(WIN, None, lambda: (engine, None), memory=memory)
    s.scene = origin
    s._begin_scope(origin)
    s._publish(words, True, 0)
    s.draft = Proposal(s.speech, tuple(map(Order, ops)))
    s.release()
    s.flushed.set()
    access = Mock()
    providers = {i.uid: object() for scene in (origin, *landings) for i in scene.items}
    frames = iter(landings)
    calls = []

    def snapshot(*args, **kwargs):
        access.refs = {i.uid: providers[i.uid] for i in s.scene.items if s.scene.unique(i.uid)}
        return s.scene

    def revalidate(item, ref):
        if ref is None or access.refs.get(item.uid) is not ref or s.scene.by_id(item.uid) != item:
            raise Changed()

    def pattern(item, name):
        def select():
            calls.append(('Select', item.uid))
            s.scene = next(frames)
            assert s.scene.selected.uid == item.uid
            if replace_tab:
                providers[item.uid] = object()

        def scroll(_, percent):
            calls.append(('Scroll', item.uid))
            # Do not let a simplified fixture erase a second document after
            # dispatch. Only the addressed provider reports a new percentage.
            rows = tuple(replace(i, scroll=percent) if i.uid == item.uid else i for i in s.scene.items)
            s.scene = replace(s.scene, items=rows)

        p = Mock()
        if name == 'SelectionItem':
            p.Select.side_effect = select
        elif name == 'Scroll':
            p.CurrentVerticallyScrollable = True
            p.CurrentVerticalScrollPercent = item.scroll
            p.SetScrollPercent.side_effect = scroll
        else:
            raise AssertionError(name)
        return p

    access.snapshot.side_effect = snapshot
    access.revalidate.side_effect = revalidate
    access.api.CompareElements.side_effect = lambda a, b: a is b
    access.pattern.side_effect = pattern
    with patch.object(Window, 'valid', return_value=True), patch('desk_actions.c'), \
            patch('desk_actions.user'), \
            patch.object(s, '_submit', side_effect=lambda work, *_: work(access)), \
            patch('desk_session.attribution_conflict', return_value=False), \
            patch('desk_session.withdrawal_conflict', return_value=False), \
            patch('desk_session.scroll_here', return_value=True), \
            patch('desk_session.rival_source', return_value=False), \
            patch('desk_session.visit_question', return_value=pending), \
            patch('desk_session.visit_goal', return_value='partial'):
        s._decide()
    return calls, s


def stale_below_main(a, b):
    doc = replace(b.documents[0], box=(1, 40, 800, 720), scroll=-1., view=0., ops=frozenset())
    return replace(b, items=(*b.tabs, doc, a.documents[0]))


NEXT = 'Перейди на соседнюю вкладку'
DOWN = 'Прокрути ниже'
PLAN = NEXT + ' и прокрути ниже'

CHAIN = 'Перейди на соседнюю справа, ещё на одну вправо и прокрути ниже'


class Followup(unittest.TestCase):
    def test_adjacent_visit_alone_cannot_answer_a_question(self):
        a,b = page(0),page(1)
        calls,s = gesture(a,NEXT+' и выясни время открытия',('next',),(b,),pending=True)
        self.assertEqual(calls,[('Select',(1,))])
        self.assertEqual(s.outcome,'error')

    def assert_no_old_scroll(self, calls, session, uid):
        self.assertNotIn(('Scroll', uid), calls, (session.outcome, session.message))
        self.assertNotEqual(session.outcome, 'done')

    def test_normal_handoff_and_replaced_selected_provider(self):
        a,b = page(0),page(1)
        calls,s = gesture(a, PLAN, ('next','down'), (b,))
        self.assertEqual((calls, s.outcome), ([('Select', (1,)), ('Scroll', (11,))], 'done'))
        calls,s = gesture(a, PLAN, ('next','down'), (b,), replace_tab=True)
        self.assertEqual(calls, [('Select', (1,))])
        self.assertNotEqual(s.outcome, 'done')

    def test_larger_arrival_is_not_the_scroll_recipient(self):
        a,b = page(0),page(1)
        scene = stale_below_main(a,b)
        self.assertEqual(scene.documents[0].uid, b.documents[0].uid)
        calls,s = gesture(a, PLAN, ('next','down'), (scene,))
        self.assert_no_old_scroll(calls, s, a.documents[0].uid)

    def test_second_gesture_cannot_readmit_a_departed_document(self):
        a,b = page(0),page(1)
        calls,first = gesture(a, NEXT, ('next',), (b,))
        self.assertEqual((calls, first.outcome), ([('Select', (1,))], 'done'))
        self.assertEqual(first.memory.page, (b.selected.uid, b.documents[0].uid))
        calls,good = gesture(b, DOWN, ('down',), memory=first.memory)
        self.assertEqual((calls, good.outcome), ([('Scroll', (11,))], 'done'))
        # Same HWND, native title and selected B. Only the tree regresses to A.
        lagging = replace(b, items=(*b.tabs, a.documents[0]))
        calls,bad = gesture(lagging, DOWN, ('down',), memory=first.memory)
        self.assert_no_old_scroll(calls, bad, a.documents[0].uid)

    def test_chain_cannot_scroll_an_earlier_visible_document(self):
        a,b,c = page(0),page(1),page(2)
        calls,s = gesture(a, CHAIN, ('next','next','down'), (b, stale_below_main(a,c)))
        self.assert_no_old_scroll(calls, s, a.documents[0].uid)

    def test_short_title_cannot_move_a_document_between_tabs(self):
        a,b,c = page(0),page(1),page(2)
        labels = ('Состояние: ' + a.title, b.title, a.title + ' — архив')

        def rename(scene):
            tabs = tuple(replace(t, name=name) for t,name in zip(scene.tabs, labels, strict=True))
            return replace(scene, items=(*tabs, *scene.documents))

        a,b,c = map(rename, (a,b,c))
        # The selected item is C, but the original document ID, provider,
        # short name and native caption belong to A. B can have no UIA tree.
        stale = replace(a, items=(*c.tabs, a.documents[0]))
        for middle in (b, replace(b, items=b.tabs)):
            with self.subTest(intermediate=middle.document_ids):
                calls,s = gesture(a, CHAIN, ('next','next','down'), (middle, stale))
                self.assert_no_old_scroll(calls, s, a.documents[0].uid)

    def test_return_to_the_same_tab_can_recover_its_own_document(self):
        a,b = page(0),page(1)
        words = 'Перейди вправо, потом вернись влево и прокрути ниже'
        calls,s = gesture(a, words, ('next','previous','down'), (b,a))
        self.assertEqual(calls, [('Select', (1,)), ('Select', (0,)), ('Scroll', (10,))])
        self.assertEqual(s.outcome, 'done')


if __name__ == '__main__':
    unittest.main()
