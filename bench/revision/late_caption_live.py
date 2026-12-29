"""Opt-in positional grounding diagnostic for an owned offline Chrome fixture.

Run with either embedded python.exe -I -B -X utf8 and --run [--ready].
No speech, planner, keyboard, mouse, external pages, input retries or live profile.
This exercises the selected source tree, not the tray application.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', required=True)
    parser.add_argument('--ready', action='store_true', help='Verify the initial document before the first move')
    args = parser.parse_args()
    app = Path(sys.executable).resolve().parents[2]
    installed = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode
            and app in (ROOT, installed) and Path(sys.executable).resolve() == app/'.local/py/python.exe'
            and all(Path(p).resolve().is_relative_to(app) for p in sys.path),
            'Use an embedded interpreter with -I -B -X utf8')
    sys.path.insert(0, str(HERE.parent/'acceptance'))
    import controller
    from desk_access import Access, Window
    from desk_actions import Order, annotation_changed, execute
    from desk_ground import ground
    from desk_session import Session

    names = ('desk_session', 'desk_actions', 'desk_ground', 'desk_access')
    paths = {name: Path(sys.modules[name].__file__).resolve() for name in names}
    require(all(p == app/'src'/(n+'.py') for n, p in paths.items()), 'Unexpected product source')
    source = {n: sha256(p.read_bytes()).hexdigest() for n, p in paths.items()}
    print(json.dumps(dict(installed=app == installed, source=source, ready=args.ready)), flush=True)

    class Reader(Access):
        def snapshot(self, *args, **kwargs):
            result = super().snapshot(*args, **kwargs)
            self.frames.append(result)
            return result

    records = []

    def step(before, op):
        require(target.focused() and before.window == win, 'Fixture lost focus')
        session._scope(before)
        order = Order(op)
        action = ground(None, None, target.focused, '', order, before, session.memory,
                        commands=(order,))
        if op in ('first', 'next'):
            require(action.op == 'tab' and action.item and not action.item.selected,
                    'No positional move')
            require((action.value == 'after-scroll') == (session.memory.scrolled is not None),
                    'Unexpected positional binding')
        else:
            require(action.op == op and op in ('top', 'bottom') and action.item == before.scrollable,
                    'Unexpected movement')
        row = dict(op=op, binding=action.value, issued=0, attempts=0)
        records.append(row)
        reader.frames.clear()

        def issued():
            row['issued'] += 1

        def attempting():
            require(not row['attempts'] and target.focused(), 'Repeated attempt or lost focus')
            row['attempts'] += 1

        try:
            result = execute(reader, before, action, target.focused, target.focused,
                             issued=issued, attempting=attempting)
        finally:
            # Distinguish the first read from the one after the dispatch observer.
            frames = reader.frames
            row.update(reads=len(frames),
                       early=bool(frames and annotation_changed(before, frames[0])),
                       late=bool(len(frames) >= 2 and annotation_changed(frames[0], frames[1])))
        require(result.changed and result.verified and row['issued'] == row['attempts'] == 1,
                'Unexpected dispatch receipt')
        session._remember(before, order, result, action)
        session._scope(result.scene)
        session._document(result.scene, target.focused, wait=False)
        return result.scene

    try:
        with controller.trial_owner(), controller.fixture('b', 91047) as target:
            require(target.focused(), 'No fixture focus')
            win = Window.identify(target.hwnd)
            require(win.browser and win.pid == target.pid and win.valid(), 'Unexpected window')
            reader = Reader()
            reader.frames = []
            session = Session(win, None, None)
            if args.ready:
                deadline = time.monotonic()+3
                while True:
                    initial = target.observe()
                    require(initial['key'] == target.order[0] and initial['y'] == 0, 'Wrong start')
                    scene = reader.snapshot(win)
                    if scene.documents and initial['percent'] == 0:
                        break
                    require(time.monotonic() < deadline, 'Initial document not ready')
            else:
                scene = reader.snapshot(win)
            session._begin_scope(scene)
            positions = dict.fromkeys(target.order, 0)
            require(len(scene.tabs) == len(positions) == 5, 'Wrong tab count')
            for i in range(15):
                # "next" has no wrap semantics. Request "first" at the end of each lap.
                scene = step(scene, 'first' if (i+1) % 5 == 0 else 'next')
                key = target.order[(i+1) % 5]
                first = target.observe()
                require(first['key'] == key and first['y'] == positions[key], 'Wrong tab or position')
                records[-1].update(index=i, y=first['y'])
                if i < 10:
                    scene = step(scene, 'bottom' if i < 5 else 'top')
                    positions[key] = first['max_y'] if i < 5 else 0
                    end = target.observe()
                    require(end['key'] == key and end['y'] == positions[key]
                            and end['percent'] == (100 if i < 5 else 0), 'Wrong scroll endpoint')
                    records[-1].update(index=i, y=end['y'])
            require(not any(positions.values()), 'Final positions disagree')
            require(sum(r['binding'] == 'after-scroll' for r in records) == 10,
                    'Not all post-scroll movements used grounding')
    finally:
        for record in records:
            print(json.dumps(record))
    print('Verified 15 selections and 10 scrolls on the isolated fixture')


if __name__ == '__main__':
    main()
