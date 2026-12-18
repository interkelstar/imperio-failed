"""Synthetic Russian speech and an OS mouse click on our own review button only."""
import time,ctypes
from desktop_check import window,gui
from transfer_check import QApplication,Panel,Model,audio
from raw import Input
from residency import pool
from PySide6.QtGui import QCursor

app=QApplication([])
app.setQuitOnLastWindowClosed(False)
panel=Panel(app,True)
panel.model=Model('ru')
next(a for a in panel.modes.actions() if a.data()=='live').setChecked(True)
def key(k,d):
    if not k or k==27:
        panel.key(k,d)
raw=Input(int(panel.winId()),key)
app.installNativeEventFilter(raw)
phrase='Открой новую вкладку'
pcm=audio('ru',phrase)
def run(delay,clip=pcm):
    with window('browser') as (v,_):
        rows=v.snapshot()
        assert sum(r['role']=='TabItem' for r in rows)==2
        panel.begin(clip)
        s=panel.session
        review=None
        clicked=False
        while panel.session and time.perf_counter()-s.started<32:
            app.processEvents()
            if panel.gate and not clicked:
                assert panel.stage in ('Review / create_tab','Review / OPEN') and panel.text.text().casefold() in ('новая вкладка','new tab'),(panel.stage,panel.text.text())
                if review is None:
                    review=time.perf_counter()
                if delay is None:
                    panel.key(27,True)
                    break
                if time.perf_counter()-review>=delay:
                    pos=panel.confirm.mapToGlobal(panel.confirm.rect().center())
                    old=QCursor.pos()
                    QCursor.setPos(pos)
                    try:
                        app.processEvents()
                        assert v.valid() and panel.gate and panel.stage in ('Review / create_tab','Review / OPEN')
                        assert gui.GetAncestor(gui.WindowFromPoint(gui.GetCursorPos()),2)==int(panel.winId())
                        assert panel.confirm.isVisible() and panel.confirm.rect().contains(panel.confirm.mapFromGlobal(QCursor.pos()))
                        click=time.perf_counter()
                        ctypes.windll.user32.mouse_event(2,0,0,0,0)
                        try:
                            for _ in range(10):
                                app.processEvents()
                                time.sleep(.007)
                        finally:
                            ctypes.windll.user32.mouse_event(4,0,0,0,0)
                        clicked=True
                        app.processEvents()
                    finally:
                        QCursor.setPos(old)
            if panel.stage=='Result':
                break
            time.sleep(.005)
        assert review and v.valid(),(panel.stage,panel.message)
        tabs=[r for r in v.snapshot() if r['role']=='TabItem']
        events=[e['event'] for e in s.trace]
        end=next(e['ms'] for e in s.trace if e['event']=='capture_end')
        ms=round((review-s.started)*1000)-end
        if delay is None:
            assert len(tabs)==2 and not panel.session and 'dispatch' not in events
            print('Esc passed',ms,flush=True)
        else:
            assert clicked and len(tabs)==3 and tabs[-1]['selected'],(panel.stage,panel.message,len(tabs))
            assert events.count('dispatch')+events.count('reviewed_dispatch')==events.count('verified')==1 and panel.stage=='Result'
            verified=next(e['ms'] for e in s.trace if e['event']=='verified')
            print('release to review',ms,'click down to verification',verified-round((click-s.started)*1000),flush=True)
        panel.clear()

try:
    import sys
    if '--small' in sys.argv:
        pool.asr='small'
    if '--extended' in sys.argv:
        pool.prime()
        run(.6,audio('ru','Открой новую вкладку в хроме'))
    else:
        run(.4)
        pool.prime()
        for delay in (.25,1.3,2.5,None):
            run(delay)
finally:
    pool.release()
