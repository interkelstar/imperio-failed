"""Observe the caption of a controlled document across a verified UIA reveal."""
from pathlib import Path
import sys
import time
import json

from desk_access import Access, Window
from desk_actions import Action, execute
from desk_ui import AnswerScope
from PySide6.QtWidgets import QApplication
import win32api
import win32event

root = Path(sys.executable).resolve().parents[2]
for mod in ('desk_access', 'desk_actions', 'desk_ui'):
    assert Path(sys.modules[mod].__file__).resolve() == root/'src'/(mod+'.py')
sys.path.append(str(Path(__file__).resolve().parents[2]/'src'))
from check_desktop_browser import Browser


def trial(app, dynamic, n):
    fact = 'Отмеченный фрагмент'
    body = ('<header>Просмотр</header><div style="height:3000px"></div><p>'+fact+
            '</p><div style="height:1500px"></div>')
    if not dynamic:
        body += """<script>addEventListener('load',()=>{
        removeEventListener('scroll',log);removeEventListener('load',log)})</script>"""
    with Browser(['Лист '+str(n)],body=[body]) as b:
        assert b.window.pid == b.pid and b.window.valid()
        access = Access()
        original = access.snapshot
        timeline = []
        start = time.monotonic()
        def now():
            return round(1000*(time.monotonic()-start))
        def reading(frame):
            doc = frame.documents[0]
            tab = frame.selected
            row, = [e for e in frame.body if e.name==fact]
            return [now(), frame.title, doc.name, tab.name if tab else None, row.visible]
        def observe(window):
            snap = original(window)
            timeline.append(reading(snap))
            return snap
        # A first automation request can activate a previously absent
        # Chromium accessibility tree. Do not send anything until complete.
        while now() < 4000:
            before = original(b.window)
            rows = [i for i in before.body if i.name==fact]
            if len(rows) == 1 and before.documents and before.selected:
                target, = rows
                break
            time.sleep(.06)
        else:
            raise RuntimeError('No unambiguous source in the controlled window')
        assert not target.visible and 'ScrollItem' in target.ops
        sent = []
        access.snapshot = observe
        result = execute(access, before, Action('reveal', target), b.window.valid, b.window.valid,
                         issued=lambda:sent.append(now()))
        assert len(sent)==1 and result.verified and result.detail == fact
        ready = now()
        at_release = original(b.window)
        shown = now()
        guard = AnswerScope(b.window, result.scene.title)
        samples = []
        try:
            while now() - shown < 650:
                app.processEvents()
                assert b.window.valid()
                sample = b.title(), guard()
                if not samples or sample != samples[-1][1:]:
                    samples.append((now(),*sample))
                time.sleep(.007)
            ok = guard() and result.scene.surface == at_release.surface and (
                result.scene.surface == original(b.window).surface)
        finally:
            guard.close()
        print(json.dumps(dict(dynamic=dynamic, ready=ready, sent=sent[0], frames=timeline,
                              samples=samples, shown=shown, ok=ok), ensure_ascii=False), flush=True)
        return ok


def run():
    print('Runtime',root,flush=True)
    app = QApplication([])
    mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    if win32api.GetLastError()==183:
        raise RuntimeError('Another input owner')
    try:
        cases = [trial(app, flag, i) for i,flag in enumerate([True,False,True,True])]
    finally:
        mutex.Close()
    if not all(cases):
        raise SystemExit(1)


if __name__ == '__main__':
    run()
