"""Exercise answer invalidation with events scoped only to this fixture process."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import sys
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import pywin32_bootstrap
import win32api
import win32con
import win32gui
import win32process

import desk_ui as ui


ROOT = Path(sys.executable).resolve().parents[2]
NAME = 0x800C
CLIENT = -4
LOCATION = 0x800B
LIVE = '--native' in sys.argv
if LIVE:
    sys.argv.remove('--native')


class Source(unittest.TestCase):
    def setUp(self):
        self.assertEqual(Path(ui.__file__).resolve(), ROOT / 'src/desk_ui.py')
        self.assertFalse(ui._sinks)
        self.enterContext(patch.dict(ui._sinks))

    def test_virtual_children(self):
        with patch.object(ui, '_events') as api:
            api.GetAncestor.side_effect = lambda h, mode: {90: 11, 91: 12}[h]
            for event, hwnd, obj, child, handle, expected in (
                (NAME, 11, 0, 0, 3, True),
                (NAME, 11, CLIENT, 0, 3, True),
                (NAME, 11, CLIENT, 14, 3, True),
                (NAME, 90, 0, 0, 3, True),
                (NAME, 90, CLIENT, 14, 3, True),
                (NAME, 91, CLIENT, 14, 3, False),
                (NAME, 11, 0, 0, 4, False),
                (NAME, 0, 0, 0, 3, False),
                (LOCATION, 90, CLIENT, 0, 3, False),
            ):
                with self.subTest(event=event, hwnd=hwnd, obj=obj, child=child, handle=handle):
                    ui._sinks[3] = sink = SimpleNamespace(hwnd=11, stale=False)
                    ui._changed(handle, event, hwnd, obj, child, 0, 0)
                    self.assertIs(sink.stale, expected)

    @unittest.skipUnless(LIVE, 'requires --native')
    def test_local_event_dispatch(self):
        def create(parent=0):
            style = win32con.WS_CHILD if parent else win32con.WS_POPUP
            h = win32gui.CreateWindow('Static', 'Fiction', style,
                                      0, 0, 20, 20, parent, 0, 0, None)
            self.addCleanup(win32gui.DestroyWindow, h)
            self.assertFalse(win32gui.IsWindowVisible(h))
            self.assertEqual(win32process.GetWindowThreadProcessId(h)[1], os.getpid())
            return h

        source, other = create(), create()
        descendant = create(source)
        notify = ctypes.WinDLL('user32').NotifyWinEvent
        notify.argtypes = (wintypes.DWORD, wintypes.HWND, wintypes.LONG, wintypes.LONG)
        notify.restype = None
        seen = []

        @ui._notice
        def listener(handle, event, hwnd, obj, child, thread, tick):
            ui._changed(handle, event, hwnd, obj, child, thread, tick)
            seen.append((event, hwnd, obj, child))

        handle = ui._events.SetWinEventHook(0x8001, NAME, None, listener, os.getpid(),
                                             win32api.GetCurrentThreadId(), 0)
        self.assertTrue(handle)
        try:
            for event, h, obj, child, expected in (
                    (NAME, other, CLIENT, 14, False), (LOCATION, source, CLIENT, 0, False),
                    (NAME, source, 0, 0, True), (NAME, source, CLIENT, 21, True),
                    (NAME, descendant, CLIENT, 0, True), (NAME, descendant, 0, 0, True)):
                with self.subTest(event=event, hwnd=h, obj=obj, child=child):
                    ui._sinks[handle] = sink = SimpleNamespace(hwnd=source, stale=False)
                    seen.clear()
                    notify(event, h, obj, child)
                    deadline = time.monotonic() + 1
                    while not seen and time.monotonic() < deadline:
                        win32gui.PumpWaitingMessages()
                        time.sleep(.002)
                    self.assertEqual(seen, [(event, h, obj, child)])
                    self.assertIs(sink.stale, expected)
        finally:
            ui._sinks.pop(handle)
            self.assertTrue(ui._events.UnhookWinEvent(handle))


if __name__ == '__main__':
    unittest.main()
