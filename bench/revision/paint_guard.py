"""A title update cannot substitute evidence, a new tab or a new document."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).parent))
from document import scene, change
from desk_access import Changed, Window
from desk_actions import Action, Order, Result, execute, TabAnnotationChanged, annotation_changed
from desk_session import Proposal, Session


class ActiveLabel(unittest.TestCase):
    def test_only_preflight_can_request_a_second_binding(self):
        start = replace(scene(), title='North - Browser')
        tagged = change(start,1,name='North · additional detail')
        with patch.object(Window,'valid',return_value=True):
            for other, expected in ((tagged,TabAnnotationChanged),
                                    (change(tagged,2,name='Replaced'),Changed),
                                    (change(tagged,3,uid=(555,)),Changed)):
                access = Mock()
                access.snapshot.return_value = other
                sent = Mock()
                with self.assertRaises(Changed) as caught:
                    execute(access,start,Action('tab',start.tabs[1]),lambda:True,lambda:True,
                            issued=sent,attempting=sent)
                self.assertIs(type(caught.exception),expected)
                sent.assert_not_called()
                access.pattern.assert_not_called()

    def test_require_the_same_choice_again_before_sending(self):
        start = replace(scene(), title='North - Browser')
        tagged = change(start,1,name='North · additional detail')
        for answer in ('1', '2'):
            engine = Mock()
            session = Session(start.window, None, lambda: (engine, None))
            session.scene = start
            session._publish('Visit the destination', True, 0)
            session.draft = Proposal(session.speech,(Order('tab'),))
            session.release()
            session.flushed.set()
            def choose(*args, **kw):
                if session.scene is start:
                    session.scene = tagged
                    return '2'
                return answer
            engine.ask.side_effect = choose
            end = change(change(tagged,1,selected=False),2,selected=True)
            def finish(*args):
                # The UIA apartment publishes its postcondition before
                # the decision worker receives the operation result.
                session.scene = end
                return Result(end)
            with patch.object(session,'_apply', side_effect=finish) as send, \
                    patch('desk_session.visit_question', return_value=False) as tail:
                session._decide()
            self.assertEqual(engine.ask.call_count,2)
            if answer == '2':
                send.assert_called_once()
                tail.assert_called_once()
                self.assertIs(send.call_args.args[1],tagged)
                self.assertEqual(session.outcome,'done')
            else:
                send.assert_not_called()
                tail.assert_not_called()
                self.assertEqual(session.outcome,'error')

    def test_only_the_selected_label_can_change(self):
        start = replace(scene(), title='North - Browser')
        tagged = change(start,1,name='North · additional detail')
        self.assertTrue(annotation_changed(start,tagged))
        self.assertTrue(annotation_changed(tagged,start))
        for other in (start, change(tagged,1,uid=(555,)), change(tagged,1,name='New'),
                      change(tagged,2,name='Other'), change(tagged,2,enabled=False),
                      change(tagged,3,uid=(555,)), change(tagged,1,complete_name=False),
                      replace(tagged,title='Other'), replace(tagged,incomplete=True),
                      replace(tagged,private=True)):
            self.assertFalse(annotation_changed(start,other))


class PaintGuard(unittest.TestCase):
    def setUp(self):
        before = replace(scene(), title='North - Browser')
        self.ready = change(before,4,ops=frozenset({'ScrollItem'}))
        self.start = change(self.ready,4,visible=False)
        self.delayed = change(change(self.ready,1,name='Section'),3,name='Section')
        self.settled = replace(self.delayed,title='Section - Browser')
        self.access = Mock()
        self.alive = True

    def send(self, *frames, cancel_at=None):
        def read(window):
            if self.access.snapshot.call_count == cancel_at:
                self.alive = False
            if self.access.snapshot.call_count <= 2:
                return self.start
            return frames[min(len(frames)-1,self.access.snapshot.call_count-3)]
        self.access.snapshot.side_effect = read
        with patch.object(Window,'valid',return_value=True), patch('desk_actions.sleep'):
            return execute(self.access, self.start, Action('reveal',self.start.items[4]),
                           lambda:True,lambda:self.alive)

    def tearDown(self):
        self.access.pattern.return_value.ScrollIntoView.assert_called_once()

    def test_wait_for_new_frame_and_caption(self):
        result = self.send(self.ready,self.delayed,self.settled)
        self.assertEqual(result.scene, self.settled)
        self.assertEqual(result.detail,self.ready.items[4].name)

    def test_tab_annotation_is_not_the_document_title(self):
        tagged = change(self.settled,1,name='Section · current browser state')
        result = self.send(self.delayed,tagged)
        self.assertEqual(result.scene,tagged)

    def test_never_accept_a_new_tab(self):
        moved = change(change(self.delayed,1,selected=False),2,selected=True)
        with self.assertRaises(Changed):
            self.send(self.delayed,moved)

    def test_never_accept_new_document(self):
        with self.assertRaises(Changed):
            self.send(self.delayed,change(self.settled,3,uid=(400,)))

    def test_never_accept_updated_statement(self):
        with self.assertRaises(Changed):
            self.send(self.delayed,change(self.settled,4,name='Altered'))

    def test_stop_during_paint(self):
        with self.assertRaises(InterruptedError):
            self.send(self.delayed,self.settled,cancel_at=4)


class ScrollGuard(unittest.TestCase):
    def setUp(self):
        self.start = change(replace(scene(), title='North - Browser'), 3, scroll=0.,
                            view=15., ops=frozenset({'Scroll'}))
        # A 44% viewport move on a 15% view consumes 44*15/85
        # percentage points of the scrollable range.
        self.lag = change(change(self.start, 1, name='Chapter'), 3, name='Chapter', scroll=7.7647)
        self.live = replace(self.lag, title='Chapter - Browser')
        self.access = Mock()
        self.scroll = self.access.pattern.return_value
        self.scroll.CurrentVerticalScrollPercent = 0.

    def send(self, final):
        self.access.snapshot.side_effect = [self.start, self.start, self.lag, self.lag, final]
        with patch.object(Window,'valid',return_value=True), patch('desk_actions.sleep'):
            return execute(self.access, self.start, Action('down',self.start.scrollable),
                           lambda:True,lambda:True)

    def tearDown(self):
        self.scroll.SetScrollPercent.assert_called_once()

    def test_return_only_updated_caption(self):
        self.assertEqual(self.send(self.live).scene,self.live)

    def test_reject_replaced_document(self):
        with self.assertRaises(Changed):
            self.send(change(self.live,3,uid=(400,)))

    def test_reject_reversal(self):
        with self.assertRaises(Changed):
            self.send(change(self.live,3,scroll=0.))

    def test_reject_undershoot_despite_correct_title(self):
        with self.assertRaises(Changed):
            self.send(change(self.live,3,scroll=7.))


if __name__ == '__main__':
    unittest.main()
