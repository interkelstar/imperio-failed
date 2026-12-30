"""Installed windowed subject and disposable Chrome. Synthetic PCM and tap gesture."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
from threading import Event
from time import monotonic as clock, sleep
from unittest.mock import patch


HERE = Path(__file__).resolve()
INSTALL = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
LABELS = ('Главная', 'Правила посещения', 'Зимняя оранжерея', 'Обновление экспозиции')
FACT = 'Минимальная температура ночью составляет семнадцать градусов.'
QUESTION = 'На вкладке про оранжерею найди какая там температура по ночам'


def subject(root, folder, pid, hwnd, switches):
    import imperio_desktop as desktop
    import desk_ui
    import desk_session
    import desk_access
    import sounddevice
    import win32gui
    from desk_preferences import Choices
    from desk_keys import F8
    for module in (desktop, desk_access, desk_session, desk_ui):
        assert Path(module.__file__).resolve() == root/'src'/Path(module.__file__).name
    assert Path(sys.executable).resolve() == (
        root/'.local/py/python.exe' if '--source' in switches else root/'bin/Imperio.exe')
    assert sys.flags.isolated and sys.dont_write_bytecode
    target = desk_access.Window.active()
    assert target.browser and (target.pid, target.hwnd) == (pid, hwnd)
    audio = (folder/'input.raw').read_bytes()
    assert len(audio)%1280 == 0 and 32000 < len(audio) < 30*32000
    events, ages = [], []
    complete = Event()

    def feed(s):
        assert s.window == target and not complete.is_set()
        start = clock()
        for i in range(0,len(audio),1280):
            if s.released.is_set():
                return
            s.feed(audio[i:i+1280])
            sleep(max(0,start+(i+1280)/32000-clock()))
        complete.set()

    def report(event, data):
        if event == 'sent':
            events.append(data)
        if event == 'audio':
            ages.append(data['age_ms'])

    execute = desk_session.execute
    def limit(access, before, action, *rest, **kwargs):
        assert target.valid() and before.window == target
        assert action.op in ('tab', 'inspect', 'reveal')
        return execute(access, before, action, *rest, **kwargs)

    def verify():
        assert target.valid() and win32gui.GetWindowText(hwnd).startswith(LABELS[2])
        # Fresh external read without any access to the agent's scene or answer.
        from next_uia import View, U
        view = View(hwnd)
        page = view.api.ElementFromHandle(hwnd)
        cond = view.api.CreatePropertyCondition(U.UIA_ControlTypePropertyId,U.UIA_TextControlTypeId)
        rows = page.FindAllBuildCache(U.TreeScope_Descendants, cond, view.cache)
        assert any(not rows.GetElement(i).CachedIsOffscreen and rows.GetElement(i).CurrentName == FACT
                   for i in range(rows.Length)) and target.valid()

    app = desktop.QApplication([])
    marks = []
    start = clock()
    def mark(*args):
        marks.append((round(1000*(clock()-start)), *args))

    original_notice = desk_ui._changed

    @desk_ui._notice
    def notify(handle, event, source, obj, child, thread, tick):
        # Restrict diagnostics to the owned fixture. Never emit real screen text.
        original_notice(handle, event, source, obj, child, thread, tick)
        if source and (source == hwnd or desk_ui._events.GetAncestor(source, 2) == hwnd):
            sink = desk_ui._sinks.get(handle)
            if sink and sink.stale:
                mark('invalidation', hex(event), source == hwnd, obj, child == 0)

    def sample(panel):
        mark('view', panel.isVisible(), panel.top, panel.phase, round(panel.alpha, 2),
             ' '.join(panel.words.split()) == FACT, len(desk_ui._sinks))

    snapshot = desk_access.Access.snapshot
    change = desk_access.Changed.__init__

    def observe(access, win, **kw):
        frame = snapshot(access, win, **kw)
        if win == target and events and frame.documents and frame.selected:
            doc = frame.documents[0]
            row = next((i for i in frame.body if i.name == FACT), None)
            if row:
                # Only dimensions, object identity, and fixture life cycle.
                mark('post', doc.uid, frame.selected.uid, row.uid, row.visible,
                     frame.title.startswith(doc.name), frame.title.startswith(frame.selected.name),
                     len(frame.title), len(doc.name), len(frame.selected.name))
        return frame

    def trace_change(obj,*args):
        import traceback
        mark('changed',[(Path(fr.filename).name, fr.lineno) for fr in traceback.extract_stack()[-5:-1]])
        change(obj,*args)

    def spin(condition, seconds):
        end = clock()+seconds
        while not condition():
            assert target.valid(), 'Fixture lost focus'
            if clock() >= end:
                raise TimeoutError('No verified response')
            app.processEvents()
            sleep(.008)

    lock = desktop.win32event.CreateMutex(None, False, desktop.MUTEX)
    if desktop.win32api.GetLastError() == 183:
        lock.Close()
        raise RuntimeError('Another input owner')
    try:
        with patch.object(sounddevice, 'RawInputStream', side_effect=AssertionError) as mic, \
                patch.object(desk_session, 'execute', limit), patch('desk_ground.inventory', return_value=[]):
            # Real native overlay and WTS events. No physical input delivered.
            if '--trace' in switches:
                desk_ui._changed = notify
            if '--frames' in switches:
                desk_access.Access.snapshot = observe
                desk_access.Changed.__init__ = trace_change
            host = desktop.Host(app, source=feed, prefs=Choices(position='top'), native=True,
                                welcome=False, report=report)
            panel = host.panel
            try:
                spin(lambda: panel.state in ('ready','error'), 75)
                assert panel.state == 'ready' and panel.enabled and target.valid()
                started = clock()
                panel.key(F8, True, 1000)
                panel.key(F8, False, 1070)
                assert host.session and not host.session.released.is_set()
                spin(complete.is_set, 12)
                panel.key(F8, True, 1100+len(audio)//32)
                panel.key(F8, False, 1170+len(audio)//32)
                spin(lambda: host.session is None, 34)
                shown = clock()
                assert events == ['tab', 'reveal'] or events == ['tab','inspect']
                assert len(ages)*1280 == len(audio) and max(ages) <= 850
                spin(lambda: panel.isVisible() and panel.alpha >= .95 and panel.phase == 'done', 3)
                sample(panel)
                if '--late-read' not in switches:
                    verify()
                spin(lambda: clock()-shown >= .9, 2)
                sample(panel)
                assert panel.isVisible() and panel.top and ' '.join(panel.words.split()) == FACT
                assert len(desk_ui._sinks) == 1
                if '--late-read' in switches:
                    verify()
                access = desk_access.Access()
                scene = access.snapshot(target)
                first, = [t for t in scene.tabs if t.name.startswith(LABELS[0]) and not t.selected]
                select = access.pattern(first,'SelectionItem').Select
                assert target.valid() and target.pid == pid
                # A fixture transition in the same foreground window, after retirement.
                changed = clock()
                select()
                spin(lambda: win32gui.GetWindowText(hwnd).startswith(LABELS[0]) and
                     not panel.isVisible() and not panel.words and not desk_ui._sinks, 3)
                assert target.valid() and not mic.called
                data = dict(visible=True, cleared=True, pcm_ms=len(audio)/32, effects=events,
                            ready_to_display_ms=round(1000*(shown-started)),
                            clear_ms=round(1000*(clock()-changed)), age_ms=round(max(ages),1))
            finally:
                host.close()
    finally:
        lock.Close()
        (folder/'marks.json').write_text(json.dumps(marks))
    (folder/'result.json').write_text(json.dumps(data))


def run():
    from check_desktop_browser import Browser
    from check_desktop_flow import sound
    pcm = sound(QUESTION)
    pcm += bytes(-len(pcm)%1280)
    body = ['<h1>'+name+'</h1><p>Общие сведения</p><div style="height:3200px"></div>'
            '<h2>Климат</h2><p>'+(FACT if n == 2 else 'Пальмы и фикусы.')+'</p>'
            '<div style="height:1500px"></div>' for n,name in enumerate(LABELS)]
    with tempfile.TemporaryDirectory(prefix='ImperioAnswer-') as name, Browser(LABELS,body=body) as b:
        folder = Path(name)
        (folder/'input.raw').write_bytes(pcm)
        assert b.window.valid() and b.title().startswith(LABELS[0])
        exe = Path(sys.executable) if '--source' in sys.argv else INSTALL/'bin/Imperio.exe'
        proc = subprocess.Popen([exe,'-I','-B','-X','utf8',HERE,
                                 '--subject',folder,str(b.pid),str(b.hwnd),*sys.argv[1:]],cwd=folder)
        start = clock()
        last = ''
        while proc.poll() is None:
            current = b.title()
            if current != last:
                last = current
                print(round(1000*(clock()-start)),current,flush=True)
            if clock()-start > 150:
                proc.terminate()
                proc.wait(10)
                raise TimeoutError
            sleep(.02)
        if (folder/'marks.json').is_file():
            print((folder/'marks.json').read_text())
        if proc.returncode:
            if (folder/'error.json').is_file():
                print((folder/'error.json').read_text())
            raise RuntimeError('Windowed subject exit '+str(proc.returncode))
        print((folder/'result.json').read_text())


if __name__ == '__main__':
    if sys.argv[1:2] == ['--subject']:
        try:
            root = HERE.parents[2] if '--source' in sys.argv else INSTALL
            subject(root,Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5:])
        except Exception as exc:
            import traceback
            lines = [frame.lineno for frame in traceback.extract_tb(exc.__traceback__)
                     if Path(frame.filename).resolve() == HERE]
            (Path(sys.argv[2])/'error.json').write_text(json.dumps([type(exc).__name__, lines]))
            raise SystemExit(1)
    else:
        run()
