"""Actual native confirmation card, synthetic callback events, no registered input or action."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch


def check(ok, why):
    if not ok:
        raise RuntimeError(why)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', required=True, action='store_true')
    parser.add_argument('--installed', action='store_true')
    args = parser.parse_args()
    root = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio' if args.installed else Path(__file__).resolve().parents[2]
    check(root.resolve(strict=True) == root and sys.flags.isolated and sys.flags.dont_write_bytecode
          and sys.flags.utf8_mode and Path(sys.executable).resolve() == root/'.local/py/python.exe'
          and all(Path(d).resolve().is_relative_to(root) for d in sys.path), 'Foreign path')

    sys.path.insert(0, str(Path(__file__).parent))
    try:
        from expand_window import owned, runtime_root
    finally:
        sys.path.pop(0)
    check(runtime_root(args.installed) == root, 'Wrong runtime')
    import desk_surface as surface
    from desk_keys import LEFT_DOWN, LEFT_UP
    from PySide6.QtWidgets import QApplication, QLabel
    import win32api
    import win32event

    path = Path(surface.__file__).resolve()
    check(path == root/'src/desk_surface.py', 'Foreign module')
    print('installed', args.installed, sha256(path.read_bytes()).hexdigest())
    guard = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    source, card = ExitStack(), None
    try:
        check(win32api.GetLastError() != 183, 'Another input owner')
        app = QApplication([])
        token, window, ours, observe = source.enter_context(owned())

        def wait(seconds):
            deadline = time.monotonic() + seconds
            while time.monotonic() < deadline:
                app.processEvents()
                check(ours(), 'Foreground changed')
                time.sleep(.005)
            check(ours(), 'No foreground')

        check(observe() == (False, []), 'Initial selection changed')
        for case in ('early', 'display', 'wrong-monitor', 'hidden-label', 'reverse-events', 'decline'):
            received = []
            check(ours(), 'Source changed')
            label = 'Вернуть обычный размер этого окна'
            card = surface.Confirmation('Test', label, received.append, 4000, True, False)
            check(card.fits(), 'A normal card cannot fit')
            card.show()
            if case != 'early':
                wait(.5)
                check(not received and card.isVisible() and card.windowHandle().isExposed()
                      and card.fits(), 'Incomplete or retired prompt')
            if case == 'hidden-label':
                rows = [w for w in card.findChildren(QLabel) if w.accessibleName() == label]
                check(len(rows) == 1, 'Expected one description')
                rows[0].hide()
                wait(.1)
            if case == 'decline':
                card.no.click()
            else:
                def click():
                    # Call one widget only. No posted input, fake devices or OS hooks.
                    for part in ((LEFT_DOWN, 'clicked', LEFT_UP) if case == 'reverse-events'
                                 else (LEFT_DOWN, LEFT_UP, 'clicked')):
                        if received:
                            break
                        kwargs = {} if part == 'clicked' else dict(device=11, stamp=card.ticks())
                        card.event_part(part, **kwargs)
                if case == 'wrong-monitor':
                    with patch.object(surface.win32api, 'GetMonitorInfo', return_value={'Device':'Invalid'}):
                        click()
                else:
                    click()
            if not received:
                wait(.06)
            check(ours() and received == [case in ('display', 'reverse-events')], 'Wrong result '+case)
            print(case, received[0])
            card = None
            wait(.03)
    finally:
        if card is not None and card.callback is not None:
            card.resolve(False)
        source.close()
        guard.Close()


if __name__ == '__main__':
    main()
