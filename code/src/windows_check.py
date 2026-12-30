"""Operate only on a temporary folder and our own test window."""
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import pywin32_bootstrap
import win32com.client
from imperio import QApplication, QWidget, user
import actions

def wait(test):
    deadline=time.perf_counter()+5
    while not test():
        if time.perf_counter()>deadline:
            raise TimeoutError()
        app.processEvents()
        time.sleep(.01)

app=QApplication([])
with tempfile.TemporaryDirectory() as name:
    path=Path(name)
    with patch.object(actions,'downloads',return_value=path):
        start=time.perf_counter()
        assert actions.dispatch('downloads')==path
        wait(lambda:actions.folder_visible(path))
        print('Explorer verified ms',round(1000*(time.perf_counter()-start)))
        for window in win32com.client.Dispatch('Shell.Application').Windows():
            if Path(window.Document.Folder.Self.Path)==path:
                window.Quit()
                break
        wait(lambda:not actions.folder_visible(path))
w=QWidget()
w.setWindowTitle('Imperio window test')
w.show()
w.activateWindow()
hwnd=int(w.winId())
wait(lambda:user.GetForegroundWindow()==hwnd)
for action in ('maximize','restore','minimize'):
    start=time.perf_counter()
    actions.change_window(hwnd,action)
    wait(lambda:actions.window_matches(hwnd,action))
    print(action,round(1000*(time.perf_counter()-start)))
w.close()
