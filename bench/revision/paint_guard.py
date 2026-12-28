"""A title update cannot substitute evidence, a new tab or a new document."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).parent))
from document import scene, change
from desk_access import Changed, Window
from desk_actions import Action, execute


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
            if self.access.snapshot.call_count == 1:
                return self.start
            return frames[min(len(frames)-1,self.access.snapshot.call_count-2)]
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
            self.send(self.delayed,self.settled,cancel_at=3)


if __name__ == '__main__':
    unittest.main()
