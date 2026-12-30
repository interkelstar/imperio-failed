"""Inspect native selection and focus in one disposable Qt provider only."""
from pathlib import Path
import tempfile
import sys
import time

sys.path.insert(0, str(Path(__file__).parent))
from controller import Fixture, trial_owner
from desk_access import Access, Window


def run():
    with trial_owner(), tempfile.TemporaryDirectory() as name:
        f = Fixture('q', 7212, Path(name))
        try:
            a = Access()
            w = Window.active()
            assert w.pid == f.pid and w.hwnd == f.hwnd
            s = a.snapshot(w)
            print([(x.role, x.ops, x.selected, x.toggle, x.name) for x in s.items if x.ops])
            def state():
                assert f.focused()
                s = a.snapshot(w)
                print('state', [(i.selected, a.refs[i.uid].CurrentHasKeyboardFocus,
                                a.refs[i.uid].CurrentIsKeyboardFocusable) for i in s.items
                                if i.role == 'ListItem'], f.observe()['route'], flush=True)
                return s
            s = state()
            row = [x for x in s.items if x.role == 'ListItem'][-1]
            assert f.focused()
            a.pattern(row, 'SelectionItem').Select()
            time.sleep(.15)
            state()
            import win32gui
            from next_uia import U
            assert f.focused()
            x, y = row.center
            h = win32gui.WindowFromPoint((x, y))
            print('input', h == f.hwnd, a.refs[row.uid].CurrentFrameworkId, row.center)
            print('point', a.api.ElementFromPoint(U.tagPOINT(x,y)).CurrentName)
            assert h == f.hwnd
            u, v = win32gui.ScreenToClient(h, (x, y))
            assert f.focused()
            win32gui.PostMessage(h, 513, 1, (v<<16)|u)
            win32gui.PostMessage(h, 514, 0, (v<<16)|u)
            time.sleep(.15)
            state()
            assert f.focused()
            try:
                a.refs[row.uid].SetFocus()
            except Exception as exc:
                print(type(exc).__name__)
            time.sleep(.15)
            state()
            assert f.focused()
            try:
                from next_uia import U
                el = a.refs[row.uid]
                el.GetCurrentPattern(U.UIA_LegacyIAccessiblePatternId).QueryInterface(
                    U.IUIAutomationLegacyIAccessiblePattern).Select(3)
            except Exception as exc:
                print(type(exc).__name__)
            time.sleep(.15)
            state()
            assert f.focused()
            try:
                a.pattern(row, 'Invoke').Invoke()
            except Exception as exc:
                print(type(exc).__name__)
            time.sleep(.15)
            state()
        finally:
            f.close()


if __name__ == '__main__':
    run()
