"""Verify the approved click and focus postcondition against a disposable Qt signal."""
from contextlib import contextmanager
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'acceptance'))
import controller
from desk_actions import Action, execute
from desk_access import Access, Window, U, owner, user
import win32gui


def probe():
    with controller.trial_owner(), controller.fixture('q', 1392) as fixture:
        win = Window.active()
        assert win.hwnd == fixture.hwnd and win.pid == fixture.pid
        a = Access()
        for index in (2,1,0):
            before = a.snapshot(win)
            row = [i for i in before.items if i.role == 'ListItem'][index]
            p = a.api.ElementFromPoint(U.tagPOINT(*row.center))
            client = win32gui.ScreenToClient(win.hwnd, row.center)
            screen = win32gui.ClientToScreen(win.hwnd, client)
            print('match',bool(a.api.CompareElements(p,a.refs[row.uid])),
                  'window', win32gui.WindowFromPoint(row.center)==win.hwnd,
                  'roundtrip',tuple(x-y for x,y in zip(screen,row.center)), flush=True)
            assert fixture.focused()
            result = execute(a, before, Action('choose',row), fixture.focused, fixture.focused,
                             approved=True)
            time.sleep(.15)
            signal = fixture.observe()
            assert result.verified and signal['route'] and controller.PATHS[signal['route']] == row.name
            print('Current row confirmed',index,flush=True)


if __name__ == '__main__':
    probe()
