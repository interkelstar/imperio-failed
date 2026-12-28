"""Follow rapid tab moves with scrolls and verify every page's independent position."""
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).parent))
from strip_live import Trace, Window, execute, Action, controller
from desk_actions import Order
from desk_session import Session


class Inspect(Trace):
    def snapshot(self, *args, **kwargs):
        frame = super().snapshot(*args, **kwargs)
        if len(self.trace) > 1:
            previous = self.trace[-2]
            changes = [(i, [field for field in row.__slots__
                            if getattr(row, field) != getattr(old, field)])
                       for i, (row, old) in enumerate(zip(frame.tabs, previous.tabs)) if row != old]
            print('change', changes, 'same caption', frame.title == previous.title,
                  'same doc', frame.documents == previous.documents, 'aligned',
                  bool(frame.documents and frame.documents[0].name in frame.title),
                  'docs', (len(previous.document_ids), len(frame.document_ids)),
                  'same ids', previous.document_ids == frame.document_ids,
                  'doc updates', [[k for k in doc.__slots__ if getattr(doc,k) != getattr(old,k)]
                                  for doc,old in zip(frame.documents,previous.documents)],
                  'selected length', len(frame.selected.name) if frame.selected else None, flush=True)
        return frame


def test(ready=False):
    with controller.trial_owner(), controller.fixture('b', 91047) as target:
        win = Window.active()
        assert win.browser and target.focused() and (win.pid, win.hwnd) == (target.pid, target.hwnd)
        reader = Inspect()
        reader.trace = []
        session = Session(win, None, None)
        if ready:
            deadline = time.monotonic() + 3
            while True:
                initial = target.observe()
                assert initial['key'] == target.order[0] and initial['y'] == 0
                scene = reader.snapshot(win)
                if scene.documents and initial['percent'] == 0:
                    break
                assert time.monotonic() < deadline
        else:
            scene = reader.snapshot(win)
        session._begin_scope(scene)
        positions = dict.fromkeys(target.order, 0)
        assert len(scene.tabs) == len(positions) == 5
        for i in range(15):
            key = target.order[(i+1) % 5]
            assert target.focused() and scene.window == win
            op = Action('tab', scene.tabs[target.order.index(key)])
            assert not op.item.selected
            result = execute(reader, scene, op, target.focused, target.focused)
            session._remember(scene, Order('next'), result, op)
            scene = result.scene
            session._scope(scene)
            # Do not let the oracle or a retry hide a transiently inconsistent receipt.
            session._document(scene, target.focused, wait=False)
            first = target.observe()
            assert first['key'] == key and first['y'] == positions[key], (i, first, positions)
            if i < 10:
                direction = 'bottom' if i < 5 else 'top'
                command = Action(direction, scene.scrollable)
                result = execute(reader, scene, command, target.focused, target.focused)
                session._remember(scene, Order(direction), result, command)
                scene = result.scene
                session._scope(scene)
                positions[key] = first['max_y'] if i < 5 else 0
                end = target.observe()
                assert end['key'] == key and end['y'] == positions[key], (i, end, positions)
                assert end['percent'] == (100 if i < 5 else 0)
            print(i, 'visited', key, 'verified', positions[key], flush=True)
            reader.trace.clear()
        assert not any(positions.values())


if __name__ == '__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    assert sys.argv[1:] in ([], ['--ready'])
    test(bool(sys.argv[1:]))
